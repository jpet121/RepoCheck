import re
import tempfile
import unittest
from pathlib import Path

from review_flow import advance, current, load, prepare, pretty, ready


def finding(cause):
    return dict(file='sample.py', line=1, cause=cause, impact='wrong output',
                fix='correct output', retest='compare output')


def choice(action, **extra):
    return dict(decision=action, reason='reason for ' + action, **extra)


class ExtendedReview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name) / 'src'
        self.src.mkdir()
        (self.src / 'sample.py').write_bytes(b'print(1)\n')
        self.root = self.src.parent / 'run'

    @property
    def folder(self):
        return current(self.root)[0]

    def template(self):
        return load(self.folder / 'template.json')

    def send(self, doc):
        advance(self.root, pretty(doc).encode())

    def invalid(self, doc):
        before = current(self.root)
        self.assertRaises(ValueError, self.send, doc)
        self.assertEqual(current(self.root), before)

    def review(self, causes):
        prompt = (self.folder / 'prompt.txt').read_text(encoding='utf-8')
        key = re.search(r'(?i)snapshot ID:\s*([0-9a-f]{64})', prompt).group(1)
        return dict(snapshot=key, cases=[dict(id=1, findings=list(map(finding, causes)))],
                    limits='static', verdict='reviewed')

    def pair(self, first, second):
        prepare(str(self.src), self.root, extended=True)
        primary = self.review(first)
        self.send(primary)
        self.assertEqual(self.folder.name, '01-independent')
        independent = self.review(second)
        self.assertNotEqual(primary['snapshot'], independent['snapshot'])
        self.invalid(primary)
        self.send(independent)

    def test_blind_scope(self):
        scope = 'Export only — CSV\nExclude input'
        prepare(str(self.src), self.root, scope, extended=True)
        self.send(self.review(['private finding']))
        blind = (self.folder/'prompt.txt').read_text(encoding='utf8')
        self.assertIn(scope, blind)
        self.assertNotIn('private finding', blind)
        self.send(self.review([]))
        self.assertIn(scope, (self.folder/'prompt.txt').read_text(encoding='utf8'))

    def test_clean_standard(self):
        prepare(str(self.src), self.root)
        self.send(self.review([]))
        self.assertTrue(current(self.root)[1])

    def test_independent_only_no_repairs(self):
        self.pair([], ['second only', 'deferred issue'])
        doc = self.template()
        self.assertEqual(set(doc['decisions']), {'2.1', '2.2'})
        doc['decisions'] = {'2.1': choice('reject'), '2.2': choice('defer')}
        self.send(doc)
        self.assertTrue(current(self.root)[1])
        self.assertFalse(any(self.root.rglob('candidate')))
        report = (self.folder / 'report.txt').read_text(encoding='utf-8')
        for label in ('second only', 'deferred issue', '2.1', '2.2', 'open'):
            self.assertIn(label, report.lower())

    def test_invalid_updates_leave_challenge_retryable(self):
        self.pair(['first'], ['second', 'third'])
        doc = self.template()
        rows = {'1.1': choice('accept'), '2.1': choice('reject'), '2.2': choice('defer')}
        doc.update(decisions=rows)
        self.invalid(doc | dict(reference='stale'))
        self.invalid(doc | dict(decisions={'1.1': rows['1.1']}))
        self.invalid(doc | dict(decisions=rows | {'9.9': choice('accept')}))
        for row in [choice('replace'), choice('replace', replacement={'cause': 'partial'}),
                    choice('replace', replacement=finding('bad') | dict(line=2)),
                    choice('merge'), choice('merge', into='1.1'), choice('merge', into='9.9'),
                    choice('merge', into='2.1'), choice('accept', replacement=finding('hidden')),
                    dict(decision='reject', reason=' ')]:
            with self.subTest(row=row):
                self.invalid(doc | dict(decisions=rows | {'1.1': row}))
        for target in ('1.1', '2.2'):
            self.invalid(doc | dict(decisions=rows | {'1.1': choice('merge', into='2.1'),
                                                      '2.1': choice('merge', into=target)}))
        for additions in ({}, [finding('bad') | dict(file='missing')], [dict(line=1)]):
            self.invalid(doc | dict(additions=additions))
        self.send(doc)
        self.edit_and_freeze()
        self.assertEqual(set(self.template()['tests']), {'1.1'})

    def test_challenge_bound_to_both_reviews(self):
        references = []
        for index, (first, second) in enumerate([('a', 'b'), ('c', 'b'), ('a', 'd')]):
            self.root = self.src.parent / str(index)
            self.pair([first], [second])
            doc = self.template()
            for previous in references:
                self.invalid(doc | dict(reference=previous,
                                        decisions={'1.1': choice('accept'), '2.1': choice('accept')}))
            references.append(doc['reference'])
        self.assertEqual(len(set(references)), 3)

    def edit_and_freeze(self):
        self.candidate = self.folder / 'candidate' / 'sample.py'
        self.candidate.write_bytes(b'print(2)\n')
        ready(self.root)
        self.assertEqual(self.folder.name, '03-tests')

    def passing_tests(self):
        self.edit_and_freeze()
        tests = self.template()
        for row in tests['tests'].values():
            row.update(platform='fixture', check='compare', before='fail', after='pass',
                       before_evidence='one', after_evidence='two')
        return tests

    def test_stale_candidate_before_evidence_import(self):
        self.pair(['first'], [])
        self.send(self.template() | dict(decisions={'1.1': choice('accept')}))
        tests = self.passing_tests()
        self.candidate.write_bytes(b'print(3)\n')
        self.assertRaises(ValueError, self.send, tests)
        self.candidate.write_bytes(b'print(2)\n')
        self.send(tests)
        self.assertIn('outcomes', self.template())

    def test_unchanged_candidate_leave_open(self):
        self.pair(['unrepaired cause'], ['duplicate cause'])
        self.send(self.template() | dict(decisions={'1.1': choice('accept'),
                                                   '2.1': choice('merge', into='1.1')}))
        self.assertRaises(ValueError, ready, self.root)
        ready(self.root, leave_open=True)
        self.assertTrue(current(self.root)[1])
        ledger = load(self.folder / 'ledger.json')['findings']
        self.assertEqual(set(ledger), {'1.1', '2.1'})
        report = (self.folder / 'report.txt').read_text(encoding='utf-8')
        self.assertIn('Open work remains', report)
        for key, item in ledger.items():
            self.assertEqual(item['state'], 'open')
            self.assertIn(key, report)

    def test_failed_merged_retest_keeps_primary_open(self):
        self.pair(['primary'], ['merged'])
        self.send(self.template() | dict(decisions={'1.1': choice('accept'),
                                                   '2.1': choice('merge', into='1.1')}))
        tests = self.passing_tests()
        tests['tests']['2.1'].update(after='fail', after_evidence='still one')
        self.invalid(tests | dict(tests={'1.1': tests['tests']['1.1']}))
        self.send(tests)
        final = self.template()
        final.update(limits='fixture', verdict='reviewed')
        for row in final['outcomes'].values():
            row.update(status='resolved', reason='claimed fixed')
        self.invalid(final | dict(outcomes={'1.1': final['outcomes']['1.1']}))
        self.send(final)
        ledger = load(self.folder / 'ledger.json')['findings']
        for key in ('1.1', '2.1'):
            self.assertEqual(ledger[key]['state'], 'open')

    def test_open_despite_passing_retest(self):
        self.pair(['still broken'], [])
        self.send(self.template() | dict(decisions={'1.1': choice('accept')}))
        self.send(self.passing_tests())
        doc = self.template()
        doc.update(limits='fixture', verdict='reviewed')
        doc['outcomes']['1.1'].update(status='open', reason='missing edge case')
        self.send(doc)
        self.assertEqual(load(self.folder / 'ledger.json')['findings']['1.1']['state'], 'open')
        self.assertIn('Open work remains', (self.folder / 'report.txt').read_text(encoding='utf-8'))

    def test_all_decisions_and_addition_survive_reassessment(self):
        self.pair(['original cause', 'duplicate cause', 'rejected cause'],
                  ['confirmed cause', 'deferred cause'])
        doc = self.template()
        rows = {'1.1': choice('replace', replacement=finding('corrected cause')),
                '1.2': choice('merge', into='2.1'), '1.3': choice('reject'),
                '2.1': choice('accept'), '2.2': choice('defer')}
        self.assertEqual(set(doc['decisions']), set(rows))
        self.send(doc | dict(decisions=rows, additions=[finding('added cause')]))
        approved = {'1.1', '1.2', '2.1', '3.1'}
        handoff = (self.folder / 'handoff.txt').read_text(encoding='utf-8')
        for cause in ('corrected cause', 'confirmed cause', 'added cause'):
            self.assertIn(cause, handoff)
        tests = self.passing_tests()
        self.assertEqual(set(tests['tests']), approved)
        self.invalid(tests | dict(reference=doc['reference']))
        self.invalid(tests | dict(tests={'1.1': tests['tests']['1.1']}))
        self.send(tests)
        final = self.template()
        self.assertEqual(set(final['outcomes']), approved)
        final.update(limits='fixture', verdict='reviewed')
        for row in final['outcomes'].values():
            row.update(status='resolved', reason='checked')
        self.invalid(final | dict(reference=tests['reference']))
        self.invalid(final | dict(outcomes={}))
        self.send(final)
        self.assertTrue(current(self.root)[1])
        ledger = load(self.folder / 'ledger.json')['findings']
        self.assertEqual(set(ledger), set(rows) | {'3.1'})
        for cause in ('original cause', 'corrected cause'):
            self.assertIn(cause, pretty(ledger['1.1']))
        for key in approved:
            self.assertEqual(ledger[key]['state'], 'reported fixed')
        report = (self.folder / 'report.txt').read_text(encoding='utf-8')
        self.assertIn('Open work remains', report)
        for key in ledger:
            self.assertIn(key, report)
        self.assertEqual((self.src / 'sample.py').read_bytes(), b'print(1)\n')

    def test_explicit_shared_check(self):
        self.pair(['primary','unrelated'],['duplicate'])
        self.send(self.template() | dict(decisions={'1.1':choice('accept'),'1.2':choice('accept'),
                                                     '2.1':choice('merge',into='1.1')}))
        tests=self.passing_tests()
        shared=dict(shared_with='1.1',coverage='same assertion verifies output',before='fail',after='pass')
        for bad in [dict(shared_with='1.2'),dict(shared_with='2.1'),dict(coverage=''),dict(after='fail')]:
            tests['tests']['2.1']=shared | bad
            self.invalid(tests)
        tests['tests']['2.1']=shared
        self.send(tests)
        final=self.template()
        final.update(limits='fixture',verdict='check duplicate')
        for k,row in final['outcomes'].items():
            row.update(status='open' if k=='2.1' else 'resolved',reason='observed')
        self.send(final)
        items=load(self.folder/'ledger.json')['findings']
        self.assertEqual(items['2.1']['test'],shared)
        self.assertEqual(items['1.1']['state'],'open')
        self.assertEqual(items['1.2']['state'],'reported fixed')

    def test_late_save_aborts_publication_and_allows_retry(self):
        from unittest.mock import patch
        import review_flow as flow
        self.pair(['example'], [])
        self.send(self.template() | dict(decisions={'1.1': choice('accept')}))
        self.send(self.passing_tests())
        final = self.template()
        final.update(limits='fixture', verdict='reviewed')
        final['outcomes']['1.1'].update(status='resolved', reason='observed')
        frozen = self.candidate.read_bytes()
        render = flow.finish
        def edit_during_render(*args):
            render(*args)
            self.candidate.write_bytes(b'late save')
        with patch.object(flow, 'finish', edit_during_render):
            self.assertRaises(ValueError, self.send, final)
        self.assertFalse((self.root/'05-report').exists())
        self.candidate.write_bytes(frozen)
        self.send(final)
        self.assertTrue(current(self.root)[1])

    def test_form_capacity_before_repair(self):
        from review_flow import ensure_capacity
        self.assertRaises(ValueError, ensure_capacity,
                          dict.fromkeys(map(str, range(50000)), choice('accept')))
