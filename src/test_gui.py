"""Test Tk interactions on a real display, including the asynchronous path."""
import gc
import json
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from desktop import App
from guidance import guidance
from main import main
from review_flow import digest
from io import StringIO
from contextlib import redirect_stdout


class CommandLine(unittest.TestCase):
    def test_extended(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()) as output:
            src=Path(tmp)/'sample.txt'
            src.write_bytes(b'hello')
            root=Path(tmp)/'review'
            self.assertEqual(main(['prepare',str(src),str(root),'--extended']),0)
            self.assertEqual(main(['status',str(root)]),0)
            self.assertIn('01-review',output.getvalue())
            self.assertIn('second reviewer',guidance('02-challenge',False,True))
            self.assertIn('fresh reviewer',guidance('02-challenge',False,False))


    def test_ready_options(self):
        root=Path('sample')
        for flag in ([],['--leave-open']):
            with patch('main.ready') as record, patch('main.current',return_value=(root/'03-tests',False)), \
                    patch('main.steps',return_value=('03-tests',)), redirect_stdout(StringIO()):
                self.assertEqual(main(['ready',str(root),*flag]),0)
                record.assert_called_once_with(root,leave_open=bool(flag))


class Screen(unittest.TestCase):
    def setUp(self):
        # Retire the previous test interpreter on the Tk thread before
        # another test can start a worker that triggers cyclic collection.
        gc.collect()
        self.win=tk.Tk()
        self.clipboard=[]
        for method,action in [('clipboard_clear',self.clipboard.clear),('clipboard_append',self.clipboard.append),
                              ('clipboard_get',lambda:''.join(self.clipboard))]:
            mock=patch.object(self.win,method,side_effect=action)
            mock.start()
            self.addCleanup(mock.stop)
        self.app=App(self.win)
        self.addCleanup(self.app.close)
        self.win.update()
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def wait(self):
        start=time.monotonic()
        while self.app.busy:
            self.win.update()
            self.assertLess(time.monotonic()-start,20)
            time.sleep(.02)
        self.win.update()

    def test_committed_refresh_failure(self):
        from review_flow import advance, prepare
        src = self.root/'one.txt'
        src.write_bytes(b'hello')
        root = self.root/'review'
        prepare(str(src), root)
        self.app.run(root)
        self.wait()
        def buttons():
            return {w.cget('text'):w for row in self.app.body.winfo_children()
                    for w in row.winfo_children() if w.winfo_class() == 'TButton'}
        with patch('desktop.messagebox.showerror'):
            self.app.run(root, lambda: advance(root, b'{}'))
            self.wait()
            self.assertIn('Import JSON…', buttons())
            key = digest((root/'01-review/repository.json').read_bytes())
            raw = json.dumps(dict(snapshot=key, cases=[dict(id=1, findings=[])],
                                  limits='fixture', verdict='clean')).encode()
            with patch('desktop.current', side_effect=OSError('read failed')):
                self.app.run(root, lambda: advance(root, raw))
                self.wait()
            self.assertEqual(len(list(root.iterdir())), 2)
            self.assertIn('saved', self.app.message.get().lower())
            self.assertNotIn('Import JSON…', buttons())
            buttons()['Check files'].invoke()
            self.wait()
            self.assertIn('Report', self.app.tabs.tab(0, 'text'))
            self.assertEqual(len(list(root.iterdir())), 2)

    def test_repair_actions(self):
        folder=self.root/'03-repair'
        folder.mkdir()
        (folder/'handoff.txt').write_text('approved')
        (folder/'prompt.txt').write_text('instructions')
        with patch('desktop.steps',return_value=('03-repair','03-tests','05-report')):
            self.app.show(self.root,folder,False)
        buttons={w.cget('text'):w for row in self.app.body.winfo_children()
                 for w in row.winfo_children() if w.winfo_class()=='TButton'}
        self.assertFalse({'Import JSON…','Paste response…','Fill template…'} & buttons.keys())
        with patch.object(self.app,'run',side_effect=lambda root,action:action()), \
                patch('desktop.ready') as record, patch('desktop.messagebox.askyesno',side_effect=[False,True]):
            buttons['Leave open…'].invoke()
            record.assert_not_called()
            buttons['Leave open…'].invoke()
            record.assert_called_once_with(self.root,leave_open=True)
            buttons['Ready to test'].invoke()
            record.assert_called_with(self.root)

    def test_demo_resume(self):
        with patch('desktop.filedialog.askdirectory',return_value=str(self.root)),patch('desktop.messagebox.showerror') as error:
            self.app.create(True)
            self.wait()
            error.assert_not_called()
        self.app.copy()
        self.assertIn('Open work',self.win.clipboard_get())
        self.assertIn('Debug and Learn',self.app.tabs.tab(1,'text'))
        self.app.copy_question()
        self.assertEqual(len(self.win.clipboard_get().splitlines()),3)
        self.assertNotIn('1.1',self.win.clipboard_get())
        self.app.home()
        with patch('desktop.filedialog.askdirectory',return_value=str(next(self.root.iterdir()))):
            self.app.resume()
            self.wait()
        self.assertIn('Report',self.app.tabs.tab(0,'text'))

    def test_extended_resume(self):
        src=self.root/'one.txt'
        src.write_bytes(b'hello')
        self.app.target.set(str(src))
        self.assertFalse(self.app.extended.get())
        self.app.extended.set(True)
        with patch('desktop.messagebox.showerror') as error:
            with patch('desktop.filedialog.askdirectory',return_value=str(self.root)):
                self.app.create()
                self.wait()
            error.assert_not_called()
            root=next(self.root.glob('RepoCheck-*'))
            snap=digest((root/'01-review'/'repository.json').read_bytes())
            reply=self.root/'reply.json'
            reply.write_text(json.dumps(dict(snapshot=snap,cases=[dict(id=1,findings=[])],
                                             limits='private first reply',verdict='ok')))
            with patch('desktop.filedialog.askopenfilename',return_value=str(reply)):
                self.app.import_file(root)
                self.wait()
            error.assert_not_called()
            self.app.home()
            with patch('desktop.filedialog.askdirectory',return_value=str(root)):
                self.app.resume()
                self.wait()
            error.assert_not_called()
        labels=[w.cget('text') for w in self.app.body.winfo_children() if isinstance(w,tk.Label)]
        self.assertTrue(any('Never share' in line and '01-independent' in line for line in labels))
        self.assertTrue((root/'01-independent'/'input.json').is_file())
        for panel in self.app.panels:
            self.assertNotIn('private first reply',panel.get('1.0','end'))

    def test_new_import(self):
        src=self.root/'one.txt'
        src.write_bytes(b'hello')
        self.app.target.set(str(src))
        with patch('desktop.filedialog.askdirectory',return_value=str(self.root)):
            self.app.create()
            self.wait()
        self.app.copy()
        snap=self.win.clipboard_get().split('snapshot ID: ')[1].splitlines()[0]
        reply=self.root/'reply.json'
        reply.write_bytes(b'invalid')
        with patch('desktop.filedialog.askopenfilename',return_value=str(reply)),patch('desktop.messagebox.showerror') as err:
            self.app.import_file(next(self.root.glob('RepoCheck-*')))
            self.wait()
            err.assert_called_once()
            reply.write_text(json.dumps(dict(snapshot=snap, cases=[dict(id=1, findings=[])],limits='tiny',verdict='ok')))
            self.app.import_file(next(self.root.glob('RepoCheck-*')))
            self.wait()
            self.assertIn('Report',self.app.tabs.tab(0,'text'))


if __name__=='__main__':
    unittest.main(verbosity=2)
