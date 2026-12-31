"""Copy bounded regular files into an isolated review snapshot."""
from contextlib import nullcontext
import os
import tempfile
import re
import stat
import urllib.request
import zipfile
from pathlib import Path

MAX = 100 * 1024 * 1024
COUNT = 10000
CHUNK = 64 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def safe(name):
    for part in name.split('/'):
        if (not part or part.endswith((' ', '.')) or
                re.search(r'[<>:"\\|?*\x00-\x1f]', part) or
                re.fullmatch(r'CON|CONIN\$|CONOUT\$|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³]', part.split('.')[0].rstrip(), re.I)):
            raise ValueError(f'Nonportable path {name!r}')
    return name


def regular(p):
    st = p.lstat()
    if getattr(st, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT or p.is_symlink():
        raise ValueError(f'Link refused {p}')
    if not (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode)):
        raise ValueError(f'Special file refused {p}')


def walk(root, skip_git=False, excluded=None):
    regular(root)
    if root.is_file():
        yield root
        return
    siblings = set()
    for p in sorted(root.iterdir()):
        if skip_git and p.name.casefold() == '.git':
            excluded.append(p)
            continue
        key = safe(p.name).casefold()
        if key in siblings:
            raise ValueError(f'Ambiguous path component {p}')
        siblings.add(key)
        yield from walk(p, skip_git, excluded)


def _reuse_directory(entry, part, name, is_dir, leaf):
    spelling, children, explicit = entry
    if spelling != part or children is None or not is_dir or (leaf and explicit):
        raise ValueError(f'Duplicate or conflicting archive path {name}')
    return children, explicit


def register(tree, name, directory):
    """Track spelling and type for explicit and implicit archive directories."""
    parts = safe(name).split('/')
    for index, part in enumerate(parts):
        leaf = index == len(parts) - 1
        is_dir = directory or not leaf
        key = part.casefold()
        if key in tree:
            children, explicit = _reuse_directory(tree[key], part, name, is_dir, leaf)
        else:
            children, explicit = {} if is_dir else None, False
        tree[key] = part, children, explicit or leaf
        tree = children


def transfer(stream, output, remaining, message):
    while block := stream.read(min(CHUNK, remaining + 1)):
        remaining -= len(block)
        require(remaining >= 0, message)
        if output.write(block) != len(block):
            raise OSError('Incomplete snapshot write. Check free space and retry.')
    return remaining


def _local_source(target):
    path = Path(target)
    for source in (path.absolute(), path.resolve(strict=True)):
        if any(part.casefold() == ".git" for part in source.parts):
            raise ValueError("Choose source files outside .git metadata.")
    return path


def snapshot(target, dest):
    excluded, remaining, count = [], MAX, 0

    def copy(name, stream, mode):
        nonlocal remaining, count
        count += 1
        require(count <= COUNT, 'Excessive file count')
        path = dest / safe(name)
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open('xb') as f:
            remaining = transfer(stream, f, remaining, 'Snapshot exceeds 100 MiB')
        if os.name == 'posix' and mode & stat.S_IXUSR:
            path.chmod(stat.S_IMODE(path.stat().st_mode) | stat.S_IXUSR)

    match = re.fullmatch(r'https://github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?/?', target)
    if match:
        repo = safe('/'.join(match.groups()))
        url = f'https://codeload.github.com/{repo}/zip/HEAD'
        with tempfile.TemporaryFile() as archive:
            with urllib.request.urlopen(url, timeout=30) as response:
                transfer(response, archive, MAX, 'Download exceeds 100 MiB')
            archive.seek(0)
            extract(archive, copy, excluded, github=True)
        return excluded

    path = _local_source(target)
    regular(path)
    is_dir = path.is_dir()
    if is_dir or path.suffix.lower() != '.zip':
        root = path if is_dir else path.parent
        for p in walk(path, True, excluded):
            with p.open('rb') as stream:
                copy(p.relative_to(root).as_posix(), stream, p.stat().st_mode)
        return [item.relative_to(root).as_posix() for item in excluded]
    require(path.stat().st_size <= MAX, 'Archive exceeds 100 MiB')
    extract(path, copy, excluded)
    return excluded


def archive_reader(archive):
    # ZipFile allocates a ZipInfo per entry before infolist() returns. Use the
    # same ZIP64-aware end record reader as the bundled CPython runtime.
    end = zipfile._EndRecData(archive)
    require(end, 'Missing ZIP directory')
    require(end[zipfile._ECD_ENTRIES_TOTAL] <= COUNT * 2, 'Too many archive entries including directories')
    require(end[zipfile._ECD_SIZE] <= 12 * 1024 * 1024, 'ZIP directory exceeds 12 MiB')
    return zipfile.ZipFile(archive)


def _entry(item):
    mode = item.external_attr >> 16
    directory = item.is_dir()
    require(directory or not item.external_attr & 0x10, 'Archive file carries a directory attribute')
    expected = stat.S_IFDIR if directory else stat.S_IFREG
    require(stat.S_IFMT(mode) in (0, expected), 'Special or inconsistent archive entry refused')
    name = item.orig_filename
    require(name == item.filename, 'Nonportable archive path')
    return name, directory, mode if item.create_system == 3 else 0


def _strip_root(prefix, name):
    top, sep, name = name.partition('/')
    require(sep and prefix in (None, top), 'Invalid GitHub archive root')
    return safe(top), name


def _archive_files(z, excluded, github):
    items = z.infolist()
    require(len(items) <= COUNT * 2, 'Too many archive entries including directories')
    tree, prefix = {}, None
    for item in items:
        name, directory, mode = _entry(item)
        if github:
            prefix, name = _strip_root(prefix, name)
            if not name:
                continue
        if directory:
            register(tree, name[:-1], True)
            continue
        register(tree, name, False)
        if '.git' in name.casefold().split('/'):
            excluded.append(name)
            continue
        yield item, name, mode


def extract(archive, copy, excluded, github=False):
    source = archive.open('rb') if isinstance(archive, Path) else nullcontext(archive)
    with source as stream, archive_reader(stream) as z:
        for item, name, mode in _archive_files(z, excluded, github):
            with z.open(item) as member:
                copy(name, member, mode)
