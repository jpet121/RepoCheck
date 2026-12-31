import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import checks


class InventoryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def check_data(self, data, lines):
        (self.root / 'sample').write_bytes(data)
        entry = checks.inventory(self.root)['sample']
        self.assertEqual(entry['lines'], lines)
        self.assertEqual(entry['sha256'], hashlib.sha256(data).hexdigest())

    def test_unicode_boundaries(self):
        breaks = '\r\n\r\r\n\n\v\f\x1c\x1d\x1e\x85\u2028\u2029'
        for size in (1, 2, 3, 7):
            with patch.object(checks, 'CHUNK', size):
                for text in ('', breaks, '😀' + breaks + 'é\x1f尾', '\r😀\n'):
                    with self.subTest(size=size, text=text):
                        self.check_data(text.encode(), len(text.splitlines()))

    def test_dense_lines(self):
        text = 'ab\n\ncd\r\n' * 65536 + 'end'
        self.check_data(text.encode(), len(text.splitlines()))

    @patch.object(checks, 'CHUNK', 4)
    def test_binary_after_text(self):
        for tail in (b'\0more\ntext', b'\xffmore\ntext', b'\xe2\x80'):
            with self.subTest(tail=tail):
                self.check_data(b'a\nb\n' + tail, 0)

    @patch.object(checks, 'MAX', 6)
    def test_total_byte_limit(self):
        (self.root / 'first').write_bytes('尾'.encode())
        second = self.root / 'second'
        second.write_bytes(b'\0ab')
        self.assertEqual(set(checks.inventory(self.root)), {'first', 'second'})
        second.write_bytes(b'\0abc')
        with self.assertRaises(ValueError):
            checks.inventory(self.root)
