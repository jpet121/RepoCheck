"""Structural checks only. No claims of engineering correctness."""
import codecs
import hashlib
import os
import stat
import json
from intake import require, walk, CHUNK, MAX, COUNT


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    d = dict(pairs)
    require(len(d) == len(pairs), 'Duplicate JSON property')
    return d


def _invalid_number(value):
    raise ValueError(f'Invalid JSON number: {value}')


def parse(data):
    try:
        return json.loads(data.decode('utf-8-sig'), object_pairs_hook=unique,
                          parse_constant=_invalid_number)
    except RecursionError as exc:
        raise ValueError('JSON nesting is too deep. Check the response template.') from exc


def file_digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def owner_execute(path):
    return bool(path.stat().st_mode & stat.S_IXUSR) if os.name == 'posix' else None


LINE_ENDS = '\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029'


def _endings(chunk, last):
    # Count CRLF once, even when the pair spans two blocks.
    count = sum(chunk.count(c) for c in LINE_ENDS if c in chunk)
    if '\r' in chunk:
        count -= chunk.count('\r\n')
    return count - (last == '\r' and chunk.startswith('\n'))


def _decode(decoder, block):
    if decoder is None or b'\0' in block:
        return None, ''
    try:
        return decoder, decoder.decode(block, final=not block)
    except UnicodeError:
        return None, ''


def inspect_file(path, remaining):
    h = hashlib.sha256()
    decoder = codecs.getincrementaldecoder('utf-8')()
    lines = 0
    last = ''
    with path.open('rb') as stream:
        while True:
            block = stream.read(min(CHUNK, remaining + 1))
            remaining -= len(block)
            require(remaining >= 0, 'Source exceeds 100 MiB')
            h.update(block)
            decoder, chunk = _decode(decoder, block)
            if chunk:
                lines += _endings(chunk, last)
                last = chunk[-1]
            del chunk
            if not block:
                break
    if decoder is None:
        lines = 0
    elif last and last not in LINE_ENDS:
        lines += 1
    return {'sha256': h.hexdigest(), 'lines': lines, 'owner_execute': owner_execute(path)}, remaining


def inventory(root, *, allow_empty=False):
    require(root.is_dir(), "Missing snapshot folder")
    files, remaining = {}, MAX
    for p in walk(root):
        require(len(files) < COUNT, "Too many files")
        files[p.relative_to(root).as_posix()], remaining = inspect_file(p, remaining)
    require(files or allow_empty, 'Empty snapshot')
    return files


def fields(obj, names):
    require(type(obj) is dict and set(obj) == set(names.split()), 'Expected fields ' + names)


def text(value):
    require(type(value) is str and value.strip(), 'Missing nonempty text')
    value.encode('utf-8')


def validate(d, files, count):
    fields(d, 'cases limits verdict')
    text(d['limits'])
    text(d['verdict'])
    require(type(d['cases']) is list, 'cases must be an array')
    ids, found = [], []
    for case in d['cases']:
        fields(case, 'id findings')
        k = case['id']
        require(type(k) is int and 1 <= k <= count, 'Invalid case ID')
        ids.append(k)
        require(type(case['findings']) is list, 'Expected findings array')
        for i, item in enumerate(case['findings'], 1):
            fields(item, 'file line cause impact fix retest')
            for name in ('file','cause','impact','fix','retest'):
                text(item[name])
            p = item['file']
            require(p in files and (count == 1 or p.startswith(str(k) + '/')), 'Unknown or wrong-case path ' + p)
            line = item['line']
            require(type(line) is int and 1 <= line <= files[p]['lines'], 'Invalid text line in ' + p)
            found.append((f'{k}.{i}', item))
    require(sorted(ids) == list(range(1,count+1)), 'Missing or duplicate case')
    return d, found


