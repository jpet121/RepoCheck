"""Measure actual Tk widgets after layout without reading the desktop."""
import gc
import os
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from desktop import App
from example import demo
from review_flow import current, steps


class Layout(unittest.TestCase):
    def setUp(self):
        gc.collect()
        self.win = tk.Tk()
        self.app = App(self.win)
        self.addCleanup(self.app.close)
        self.win.geometry('%dx%d' % self.win.minsize())
        self.win.update()

    def visible_controls(self, parent):
        if os.name == 'nt' and not self.win.winfo_ismapped():
            # Windows SSH sessions can leave every child unmapped at 1x1.
            # Check the natural packing budget, never claim visual coverage.
            width, height = parent.winfo_width(), parent.winfo_height()
            required = sum(c.winfo_reqheight() for c in parent.pack_slaves()
                           if c.winfo_class() != 'Frame' or not isinstance(parent,tk.Toplevel)
                           or any(x.winfo_class() == 'TButton' for x in c.pack_slaves()))
            if isinstance(parent,tk.Toplevel):
                required += self.app.px(60)
            self.assertGreater(width, 1)
            self.assertGreater(required, 1)
            self.assertLessEqual(required, height, 'vertical packing budget')
            container = self.app.body if parent is self.win else parent
            for row in container.pack_slaves():
                if row.winfo_class() == 'Frame' and any(x.winfo_class()=='TButton' for x in row.pack_slaves()):
                    self.assertLessEqual(row.winfo_reqwidth(),width-2*self.app.px(28))
            return
        for child in parent.winfo_children():
            kind = child.winfo_class()
            if kind in ('TButton', 'TCheckbutton', 'TCombobox', 'TEntry', 'Label'):
                name = str(child)
                self.assertTrue(child.winfo_ismapped(), name)
                self.assertGreaterEqual(child.winfo_height(), child.winfo_reqheight(), name)
                if kind not in ('Label','TEntry'):
                    self.assertGreaterEqual(child.winfo_width(), child.winfo_reqwidth(), name)
            if kind == 'Frame':
                self.visible_controls(child)

    def test_compact_home_and_resize(self):
        self.visible_controls(self.win)
        self.win.geometry('%dx%d' % (self.app.px(880),self.app.px(680)))
        self.win.update()
        self.visible_controls(self.win)
        self.win.geometry('%dx%d' % self.win.minsize())
        self.win.update()
        self.visible_controls(self.win)

    def test_compact_steps_and_result(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)/'review'
            demo(root)
            latest,done = current(root)
            for name in steps(root):
                with self.subTest(stage=name):
                    self.app.show(root,latest,done,root/name)
                    self.win.update()
                    self.visible_controls(self.win)
                    if self.win.winfo_ismapped():
                        self.assertGreater(self.app.tabs.winfo_height(), self.app.px(90))
                    else:
                        self.assertGreater(self.app.tabs.winfo_reqheight(), self.app.px(90))
                    if root/name != latest:
                        self.app.show(root,root/name,False)
                        self.win.update()
                        self.visible_controls(self.win)

    def test_editor_keeps_submit_visible(self):
        self.app.paste(Path('.'), '{}')
        editor = next(c for c in self.win.winfo_children() if isinstance(c,tk.Toplevel))
        editor.geometry('%dx%d' % editor.minsize())
        self.win.update()
        self.visible_controls(editor)
        editor.destroy()

    def test_whitespace_path_stays_on_form(self):
        with patch('desktop.messagebox.showinfo') as info, patch('desktop.filedialog.askdirectory') as select:
            self.app.target.set('   ')
            self.app.create()
            info.assert_called_once()
            select.assert_not_called()
