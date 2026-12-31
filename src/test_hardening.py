"""Failure and recovery checks using disposable review folders."""
import errno
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import review_flow as flow
from checks import parse
from example import demo


class Recovery(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.source = self.base / 'sample.txt'
        self.source.write_bytes(b'original')
        self.root = self.base / 'review'
        flow.prepare(str(self.source), self.root)
        self.first = self.root / flow.STEPS[0]
        self.reply = flow.pretty(dict(snapshot=flow.file_digest(self.first / 'repository.json'),
            cases=[dict(id=1, findings=[])], limits='static', verdict='clear')).encode()

    def test_receipt_read_once_for_validation_and_link(self):
        target = self.first / 'receipt.json'
        original = Path.read_bytes
        reads = []
        def tracked(path):
            if path == target:
                reads.append(path)
            return original(path)
        with patch.object(Path, 'read_bytes', tracked):
            flow.state(self.root)
        self.assertEqual(reads, [target])

    def test_invalid_receipt_metadata(self):
        receipt = self.first / 'receipt.json'
        saved = flow.load(receipt)
        for change in ({'execution':'verified'}, {'utc':'yesterday'}, {'extra':True}):
            with self.subTest(change=change):
                flow.save(receipt, saved | change)
                with self.assertRaises(ValueError):
                    flow.current(self.root)
        flow.save(receipt, saved)
        flow.current(self.root)

    def test_missing_candidate_before_capture(self):
        root = self.base / 'repair'
        with patch('example.ready', side_effect=InterruptedError):
            with self.assertRaises(InterruptedError):
                demo(root)
        folder = root / flow.STEPS[2] / 'candidate'
        folder.rename(self.base / 'moved')
        with self.assertRaisesRegex(ValueError, 'candidate'):
            flow.current(root)

    def test_disk_full_at_receipt_then_retry(self):
        save = flow.save
        def short_write(path, value):
            if path.name == 'receipt.json':
                path.write_bytes(b'{')
                raise OSError(errno.ENOSPC, 'disk full')
            save(path, value)
        with patch.object(flow, 'save', short_write):
            with self.assertRaises(OSError):
                flow.advance(self.root, self.reply)
        self.assertEqual(list(self.root.iterdir()), [self.first])
        self.assertEqual(flow.current(self.root), (self.first, False))
        flow.advance(self.root, self.reply)
        self.assertTrue(flow.current(self.root)[1])
        self.assertEqual(self.source.read_bytes(), b'original')

    def test_competing_commit_preserves_winner(self):
        review = flow.review
        def compete(stage, root, data):
            review(stage, root, data)
            with patch.object(flow, 'review', review):
                flow.advance(root, self.reply.replace(b'clear', b'winner'))
        with patch.object(flow, 'review', compete):
            with self.assertRaisesRegex(ValueError, 'Workspace changed'):
                flow.advance(self.root, self.reply)
        folder, done = flow.current(self.root)
        self.assertTrue(done)
        self.assertEqual(flow.load(folder / 'input.json')['verdict'], 'winner')

    def test_nonstandard_json(self):
        for raw in (b'NaN', b'Infinity', b'-Infinity', b'{"a":1,"a":2}', b'['*2000):
            with self.subTest(raw=raw[:12]), self.assertRaises(ValueError):
                parse(raw)

    def test_wrong_document_type_and_retry(self):
        for raw in (b'null', b'[]', b'{}', b'\xff', b'x'*(flow.LIMIT+1)):
            with self.assertRaises(ValueError):
                flow.advance(self.root, raw)
            self.assertEqual(flow.current(self.root), (self.first, False))
        flow.advance(self.root, self.reply)
        self.assertTrue(flow.current(self.root)[1])
