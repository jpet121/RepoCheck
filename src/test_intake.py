import os
import stat
import tempfile
import tracemalloc
import unittest
import zipfile
from pathlib import Path

import test_workflow
from checks import inventory
from intake import snapshot
from review_flow import STEPS, TESTS, current, load, ready


class Intake(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.src = self.base / 'src'
        self.src.mkdir()

    def extract(self, entries, index=0):
        archive = self.base / 'input.zip'
        with zipfile.ZipFile(archive, 'w') as z:
            for name, kind in entries:
                info = zipfile.ZipInfo(name)
                info.create_system = 3
                info.external_attr = (kind | 0o755) << 16
                z.writestr(info, b'' if name.endswith('/') else b'example')
        dest = self.base / str(index)
        snapshot(str(archive), dest)
        return dest

    def test_conflicting_components(self):
        for i, names in enumerate([('A/b', 'a/c'), ('a/B/c', 'a/b/d'),
                                   ('a', 'a/b'), ('a/b', 'a'), ('a/', 'a'),
                                   ('a', 'A/b'), ('A/', 'a/b')]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                self.extract([(name, 0) for name in names], i)

    def test_special_entries(self):
        for i, kind in enumerate((stat.S_IFIFO, stat.S_IFCHR, stat.S_IFBLK,
                                  stat.S_IFSOCK, stat.S_IFLNK, stat.S_IFDIR)):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                self.extract([('special', kind)], i)
        with self.assertRaises(ValueError):
            self.extract([('link/', stat.S_IFLNK)], 'link')

    def test_shared_directory_and_unspecified_type(self):
        dest = self.extract([('a/', stat.S_IFDIR), ('a/b', 0), ('a/c', stat.S_IFREG)])
        self.assertEqual(set(inventory(dest)), {'a/b', 'a/c'})

    def test_local_case_collisions(self):
        (self.src / 'A').mkdir()
        if (self.src / 'a').exists():
            self.skipTest('Case-insensitive filesystem')
        (self.src / 'a').mkdir()
        for name in ('A/b', 'a/c'):
            (self.src / name).write_bytes(b'x')
        self.assertRaises(ValueError, inventory, self.src)
        self.assertRaises(ValueError, snapshot, str(self.src), self.base / 'dest')

    def test_line_counts(self):
        path = self.src / 'data'
        for tail in ('\r\n', '\r\nx', '\u2028a\u2029', '€\n', '\x85',
                     '\n\v\f\r\x1c\x1d\x1e\x85\u2028\u2029end'):
            data = 'a' * (1024 * 1024 - 1) + tail
            path.write_bytes(data.encode())
            self.assertEqual(inventory(self.src)['data']['lines'], len(data.splitlines()))
        for data in (b'', b'line\n\0', b'line\n\xff', b'line\n\xe2\x80'):
            path.write_bytes(data)
            self.assertEqual(inventory(self.src)['data']['lines'], 0)

    def test_newline_memory(self):
        count = 4 * 1024 * 1024
        (self.src / 'data').write_bytes(b'\n' * count)
        tracing = tracemalloc.is_tracing()
        if not tracing:
            tracemalloc.start()
        try:
            start = tracemalloc.get_traced_memory()[0]
            tracemalloc.reset_peak()
            self.assertEqual(inventory(self.src)['data']['lines'], count)
            self.assertLess(tracemalloc.get_traced_memory()[1] - start, 16 * 1024 * 1024)
        finally:
            if not tracing:
                tracemalloc.stop()

    def test_execute_inventory(self):
        path = self.src / 'script.txt'
        path.write_bytes(b'content')
        for mode in (0o644, 0o744):
            path.chmod(mode)
            expected = None if os.name == 'nt' else bool(mode & stat.S_IXUSR)
            self.assertIs(inventory(self.src)[path.name]['owner_execute'], expected)


@unittest.skipIf(os.name == 'nt', 'POSIX owner execute bit')
class PermissionChanges(unittest.TestCase):
    def setUp(self):
        self.flow = test_workflow.Flow()
        self.addCleanup(self.flow.doCleanups)
        self.flow.setUp()
        self.flow.p.chmod(0o744)
        self.flow.through_repair()

    def test_permission_edit_then_candidate_tamper(self):
        flow = self.flow
        self.assertTrue(flow.candidate.stat().st_mode & stat.S_IXUSR)
        flow.candidate.chmod(0o644)
        ready(flow.root)
        self.assertEqual(load(flow.root / TESTS / 'changes.json'), {flow.p.name: 'modified'})
        flow.candidate.chmod(0o744)
        self.assertRaises(ValueError, current, flow.root)

    def test_source_tamper_before_ready(self):
        flow = self.flow
        flow.candidate.write_bytes(b'edit')
        original = flow.root / STEPS[0] / 'source' / flow.p.name
        original.chmod(0o644)
        self.assertRaises(ValueError, ready, flow.root)
        self.assertFalse((flow.root / TESTS).exists())


class DirectoryLimit(unittest.TestCase):
    def test_preflight_before_member_allocation(self):
        import io
        from unittest.mock import patch
        import intake
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as z:
            for i in range(3):
                z.writestr(str(i), b'')
        with patch.object(intake, 'COUNT', 1), patch.object(zipfile, 'ZipFile') as reader:
            self.assertRaises(ValueError, intake.archive_reader, buf)
            reader.assert_not_called()
