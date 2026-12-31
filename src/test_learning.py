import tempfile
import unittest
from pathlib import Path

from example import demo
from learning import worksheet
from review_flow import current, digest, load


class Learning(unittest.TestCase):
    def test_decisions_and_results(self):
        for state, before, after, cue in [
            ('rejected', None, None, 'rejected'),
            ('deferred', None, None, 'deferred'),
            ('open', None, None, 'missing'),
            ('open', 'not-run', 'pass', 'missing'),
            ('open', 'not-run', 'not-run', 'neither'),
            ('open', 'not-run', 'fail', 'candidate failed'),
            ('open', 'pass', 'not-run', 'candidate result missing'),
            ('open', 'fail', 'not-run', 'missing'),
            ('open', 'pass', 'fail', 'regression'),
            ('open', 'pass', 'pass', 'original'),
            ('open', 'fail', 'fail', 'failing'),
            ('open', 'fail', 'pass', 'open'),
            ('reported fixed', 'fail', 'pass', 'fixed'),
        ]:
            with self.subTest(state=state, before=before, after=after):
                entry = dict(state=state, challenge=dict(decision='accept'))
                if before:
                    entry['test'] = dict(before=before, after=after)
                notes = worksheet({'1.1': entry}, [])
                line = next(s for s in notes.splitlines() if s.startswith('- 1.1'))
                self.assertIn(cue, line.lower())

    def test_grouping_and_privacy(self):
        privacy_marker = 'private-marker-123'
        entries = {
            '1.1': dict(state='open', challenge=dict(decision='accept', reason=privacy_marker)),
            '2.1': dict(state='open', challenge=dict(decision='merge', into='1.1'),
                        test=dict(shared_with='1.1', before='fail', after='pass',
                                  check=privacy_marker, before_evidence=privacy_marker, after_evidence=privacy_marker)),
        }
        notes = worksheet(entries, ['N1'])
        self.assertNotIn(privacy_marker, notes)
        self.assertEqual(notes.count('## 1.1'), 1)
        self.assertNotIn('## 2.1', notes)
        self.assertRegex(notes, r'- 2\.1.*shared.*1\.1')
        self.assertIn('N1', notes)
        self.assertIn('No findings', worksheet({}, []))
        self.assertNotIn('No findings', worksheet({}, ['N1']))

    def test_demo_seals_notes_only_in_final_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'demo'
            demo(root)
            final = current(root)[0]
            notes = final / 'debug-and-learn.md'
            self.assertEqual(list(root.rglob(notes.name)), [notes])
            record = load(final / 'receipt.json')['files'][notes.name]
            self.assertEqual(record['sha256'], digest(notes.read_bytes()))
            self.assertIn('1.1', notes.read_text(encoding='utf-8'))
            notes.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'changed'):
                current(root)
