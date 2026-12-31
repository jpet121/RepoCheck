"""Fault injection in private disposable workspaces only."""
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import intake
import review_flow as f


class Faults(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.source = self.base / 'sample'
        self.source.write_bytes(b'abc')
        self.root = self.base / 'review'

    def prepare(self):
        f.prepare(str(self.source), self.root)

    def test_short_copy(self):
        class Short(io.BytesIO):
            def write(self, data):
                return super().write(data[:-1])
        with self.assertRaises(OSError):
            intake.transfer(io.BytesIO(b'abc'), Short(), 10, 'limit')

    def test_short_record(self):
        with patch.object(Path, 'write_bytes', return_value=1):
            with self.assertRaises(OSError):
                f.save(self.base / 'record', b'raw')

    def test_short_text(self):
        with patch.object(Path, 'write_text', return_value=1):
            with self.assertRaises(OSError):
                f.save(self.base / 'record', 'text')

    def test_staging_damage(self):
        original = f.inventory
        def damage(folder):
            result = original(folder)
            (folder / 'sample').write_bytes(b'xyz')
            return result
        with patch.object(f, 'inventory', damage):
            with self.assertRaisesRegex(ValueError, 'snapshot'):
                self.prepare()
        self.assertFalse(self.root.exists())
        self.prepare()
        self.assertEqual(self.source.read_bytes(), b'abc')

    def test_receipt_partial_write(self):
        write = Path.write_text
        def partial(path, data, **kwargs):
            if path.name == 'receipt.json':
                data = data[:5]
            return write(path, data, **kwargs)
        with patch.object(Path, 'write_text', partial):
            with self.assertRaises(OSError):
                self.prepare()
        self.assertFalse(self.root.exists())
        self.prepare()
        self.assertFalse(f.current(self.root)[1])

    def test_rename_failure_and_retry(self):
        with patch.object(Path, 'rename', side_effect=PermissionError('busy')):
            with self.assertRaises(PermissionError):
                self.prepare()
        self.assertFalse(self.root.exists())
        self.prepare()
        self.assertFalse(f.current(self.root)[1])

    def test_metadata_type_corruption(self):
        self.prepare()
        path = self.root / f.STEPS[0] / 'repository.json'
        before = path.read_bytes()
        for raw in (b'[]', b'null', b'{', b'\xff'):
            path.write_bytes(raw)
            with self.assertRaises(ValueError):
                f.current(self.root)
            path.write_bytes(before)
            self.assertFalse(f.current(self.root)[1])
