import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from review_flow import CAT, CAT_HASH, STEPS, prepare, advance, current, digest, load, pretty, ready
from example import demo


class Flow(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.src=self.base/'input folder'
        self.src.mkdir()
        self.p=self.src/'café.py'
        self.p.write_bytes(b'print(1)\n')
        self.root=self.base/'trial'
        self.item=dict(file=self.p.name,line=1,cause='a',impact='b',fix='c',retest='d')

    def start(self):
        prepare(str(self.src),self.root)
        meta=self.root/STEPS[0]/'repository.json'
        self.data=dict(snapshot=digest(meta.read_bytes()),cases=[dict(id=1,findings=[self.item])],
                       limits='static',verdict='check')
        self.assertEqual(digest((meta.parent/CAT).read_bytes()),CAT_HASH)

    def send(self,d):
        advance(self.root,pretty(d).encode())

    def template(self):
        return load(current(self.root)[0]/'template.json')

    def decide(self,decision='accept'):
        doc=self.template()
        doc['decisions']['1.1']=dict(decision=decision,reason='confirmed')
        self.send(doc)

    def through_repair(self):
        self.start()
        self.send(self.data)
        self.decide()
        self.candidate=self.root/STEPS[2]/'candidate'/self.p.name

    def evidence(self,after='pass'):
        doc=self.template()
        doc['tests']['1.1']=dict(platform='sample',check='synthetic',before='fail',after=after,
                                   before_evidence='observed 1',after_evidence='example')
        return doc

    def finish(self):
        doc=self.template()
        doc.update(limits='example',verdict='reviewed')
        doc['outcomes']['1.1']=dict(status='resolved',reason='test fixture')
        self.send(doc)
        return (current(self.root)[0]/'report.txt').read_text(encoding='utf-8')

    def test_candidate_receipt_scope(self):
        self.through_repair()
        for stage in STEPS[:2]:
            with self.subTest(stage=stage):
                extra = self.root/stage/'candidate'/'extra.txt'
                extra.parent.mkdir()
                extra.write_bytes(b'extra')
                with self.assertRaisesRegex(ValueError, stage + ' changed'):
                    current(self.root)
                extra.unlink()
                current(self.root)
        self.candidate.write_bytes(b'print(2)')
        current(self.root)
        ready(self.root)
        current(self.root)
        self.candidate.write_bytes(b'print(3)')
        with self.assertRaisesRegex(ValueError, 'Candidate changed after capture'):
            current(self.root)

    def test_end_to_end(self):
        self.through_repair()
        self.candidate.write_bytes(b'print(2)')
        ready(self.root)
        self.send(self.evidence())
        self.assertIn('REPORTED FIXED',self.finish())
        self.assertEqual(self.p.read_bytes(),b'print(1)\n')
        self.assertRaises(ValueError,self.send,{})
        self.candidate.write_bytes(b'changed')
        self.assertRaises(ValueError,current,self.root)

    def test_stale_reference_no_change_and_failed_retest(self):
        self.through_repair()
        self.assertRaises(ValueError,ready,self.root)
        self.candidate.write_bytes(b'new')
        ready(self.root)
        doc=self.evidence('fail')
        self.assertRaises(ValueError,self.send,doc|dict(reference='wrong'))
        self.send(doc)
        self.assertIn('Open work remains',self.finish())

    def test_bad_review_then_clean(self):
        self.start()
        for key,val in [('line',0),('line',2),('line',True),('file','other'),('cause','')]:
            orig=self.item[key]
            self.item[key]=val
            self.assertRaises(ValueError,self.send,self.data)
            self.item[key]=orig
        self.assertRaises(ValueError,self.send,self.data|dict(snapshot='wrong'))
        self.assertRaises(ValueError,advance,self.root,b'{"x":1,"x":2}')
        self.assertRaises(ValueError,advance,self.root,b'bad')
        self.data['cases'][0]['findings']=[]
        self.send(self.data)
        self.assertTrue(current(self.root)[1])

    def test_rejected_and_deferred(self):
        self.start()
        self.data['cases'][0]['findings'].append(self.item|dict(cause='another'))
        self.send(self.data)
        doc=self.template()
        self.assertRaises(ValueError,self.send,doc|dict(decisions={}))
        for name,choice in [('1.1','reject'),('1.2','defer')]:
            doc['decisions'][name]=dict(decision=choice,reason='example')
        self.send(doc)
        self.assertTrue(current(self.root)[1])
        self.assertFalse((self.root/STEPS[2]/'candidate').exists())

    def test_record_integrity(self):
        self.start()
        self.send(self.data)
        (self.root/STEPS[1]/'input.json').write_bytes(b'{}')
        self.assertRaises(ValueError,current,self.root)

    def test_incomplete_import(self):
        self.start()
        with patch('review_flow.question',side_effect=OSError('disk full')):
            self.assertRaises(OSError,self.send,self.data)
        self.assertEqual(list(self.root.iterdir()),[self.root/STEPS[0]])
        self.send(self.data)

    def test_zip(self):
        archive=self.base/'sample.zip'
        with zipfile.ZipFile(archive,'w') as z:
            z.writestr('../escape','x')
        self.assertRaises(ValueError,prepare,str(archive),self.root)
        self.assertFalse(self.root.exists())
        with zipfile.ZipFile(archive,'w') as z:
            z.writestr('docs/a.md','x')
        prepare(str(archive),self.root)
        self.assertTrue((current(self.root)[0]/'source/docs/a.md').is_file())

    def test_overlap_and_git(self):
        self.assertRaises(ValueError,prepare,str(self.src),self.src/'child')
        self.assertRaises(FileExistsError,prepare,str(self.p),self.src)
        (self.src/'nested/.git').mkdir(parents=True)
        self.start()
        self.assertEqual(load(current(self.root)[0]/'repository.json')['excluded'],['nested/.git'])

    def test_git_alias(self):
        git = self.src/'.git'
        (git/'objects').mkdir(parents=True)
        (git/'config').write_bytes(b'fixture')
        (git/'objects/data').write_bytes(b'fixture')
        alias = self.base/'alias'
        import os
        if os.name == 'nt':
            import subprocess
            subprocess.run(['cmd', '/c', 'mklink', '/J', str(alias), str(git)], check=True)
        else:
            alias.symlink_to(git, target_is_directory=True)
        sibling = self.base/'config.txt'
        sibling.write_bytes(b'ordinary')
        prepare(str(sibling), self.base/'control')
        self.assertEqual((self.base/'control/01-review/source/config.txt').read_bytes(), b'ordinary')
        for name in ('config', 'objects'):
            with self.subTest(name=name):
                target = self.base/name
                try:
                    with self.assertRaisesRegex(ValueError, 'git'):
                        prepare(str(alias/name), target)
                except OSError as exc:
                    # Windows may itself reject untrusted junction traversal.
                    if os.name != 'nt' or exc.winerror != 448:
                        raise
                self.assertFalse(target.exists())
        self.start()
        self.assertEqual(list(load(current(self.root)[0]/'repository.json')['files']), [self.p.name])

    def test_owner_scope_handoffs(self):
        scope = 'Export only — CSV\nExclude input'
        prepare(str(self.src), self.root, scope)
        key = digest((self.root/STEPS[0]/'repository.json').read_bytes())
        self.send(dict(snapshot=key, cases=[dict(id=1, findings=[self.item])],
                       limits='static', verdict='check'))
        self.decide()
        (self.root/STEPS[2]/'candidate'/self.p.name).write_bytes(b'edit')
        ready(self.root)
        self.send(self.evidence())
        for step, name in ((1, 'prompt.txt'), (2, 'handoff.txt'), (3, 'prompt.txt')):
            with self.subTest(step=step):
                self.assertIn(scope, (self.root/STEPS[step]/name).read_text(encoding='utf8'))

    def test_report_directory(self):
        self.start()
        collision = self.root/STEPS[0]/'report.txt'
        collision.mkdir()
        with self.assertRaisesRegex(ValueError, 'report.txt'):
            current(self.root)
        collision.rmdir()
        self.data['cases'][0]['findings'] = []
        self.send(self.data)
        self.assertTrue(current(self.root)[1])

    def test_empty_abandoned_candidate(self):
        self.through_repair()
        self.candidate.unlink()
        self.assertRaises(ValueError, ready, self.root)
        ready(self.root, leave_open=True)
        folder, done = current(self.root)
        self.assertTrue(done)
        self.assertEqual(load(folder/'inventory.json'), {})
        self.assertEqual(load(folder/'changes.json'), {self.p.name:'removed'})
        row = load(folder/'ledger.json')['findings']['1.1']
        self.assertEqual(row['state'], 'open')
        self.assertNotIn('test', row)
        self.candidate.write_bytes(b'late')
        self.assertRaises(ValueError, current, self.root)
        self.p.unlink()
        self.assertRaises(ValueError, prepare, str(self.src), self.base/'empty')

    def test_demo(self):
        demo(self.root)
        folder,complete=current(self.root)
        self.assertTrue(complete)
        self.assertEqual(load(folder/'ledger.json')['findings']['1.1']['state'],'open')


if __name__=='__main__':
    unittest.main(verbosity=2)
