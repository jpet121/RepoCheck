"""Local Tk interface. The same workflow backs the command line."""
import os
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk, font as tkfont
from tkinter.scrolledtext import ScrolledText
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

from review_flow import VERSION, steps, DEFAULT_SCOPE, _advance_file, current, prepare, advance, ready
from example import demo
from guidance import guidance
from learning import QUESTION

INK, MUTED, TEAL, PAPER = '#152e42', '#465e70', '#00685e', '#f3f6f8'
TITLES = {'01-review':'Review the snapshot', '01-independent':'Get a blind second review',
          '02-challenge':'Challenge the findings', '03-repair':'Repair the copy',
          '03-tests':'Record test evidence', '04-reassess':'Reassess the changes', '05-report':'Read the result'}


class App:
    def __init__(self, win):
        self.win = win
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.busy = False
        win.title('RepoCheck '+VERSION)
        available = (win.winfo_screenwidth()-30, win.winfo_screenheight()-70)
        # Segoe UI and native Tk controls need additional vertical space.
        minimum, preferred = (630, 676) if os.name == 'nt' else (560, 622)
        self.scale = max(1, min(win.winfo_fpixels('1i')/96, available[0]/740, available[1]/minimum))
        u = self.px
        width, height = min(u(884),available[0]), min(u(preferred),available[1])
        win.geometry(f'{width}x{height}')
        win.minsize(min(width,u(740)),min(height,u(minimum)))
        win.configure(bg=PAPER)
        win.protocol('WM_DELETE_WINDOW', self.close)
        self.font = 'Segoe UI' if os.name=='nt' else 'DejaVu Sans'
        self.mono = (tkfont.nametofont('TkFixedFont').actual('family'), -u(14))
        self._configure_styles(win)
        bar = tk.Frame(win,bg=INK,padx=u(28),pady=u(14))
        bar.pack(fill='x')
        mark=tk.Canvas(bar,width=u(30),height=u(30),highlightthickness=0,bg=INK)
        mark.pack(side='left',padx=(0,u(10)))
        mark.create_rectangle(u(2),u(2),u(28),u(28),fill='#8be3ca',outline='')
        mark.create_line(*map(u,(8,15,13,20,23,10)),fill=INK,width=u(3))
        self.label(bar,'RepoCheck',16,'white',True,wrap=False).pack(side='left')
        self.label(bar,'   '+VERSION,10,'#b8d0dc',wrap=False).pack(side='left')
        self.label(bar,'LOCAL SOURCE REVIEW',9,'#b8d0dc',True,wrap=False).pack(side='right')
        self.message = tk.StringVar()
        self.status = tk.Label(win,textvariable=self.message,anchor='w',bg='#e2ebef',fg=INK,
                               padx=u(28),pady=u(9),font=self.face(13))
        self.status.pack(side='bottom',fill='x')
        self.body = tk.Frame(win,bg=PAPER,padx=u(28),pady=u(14))
        self.body.pack(fill='both',expand=True)
        self.home()

    def _configure_styles(self, win):
        u = self.px
        style = ttk.Style(win)
        style.theme_use('clam')
        style.configure('.', font=self.face(14))
        style.configure('TButton',font=self.face(13,True),padding=(u(12),u(9)),width=0,
                        background='white',foreground=INK,bordercolor='#bacbd3',
                        lightcolor='white',darkcolor='white',focuscolor=TEAL)
        style.map('TButton',background=[('pressed','#d3e3e8'),('active','#e8f1f4')],
                  bordercolor=[('focus',TEAL),('active','#7696a2')])
        style.configure('Primary.TButton',background=TEAL,foreground='white',
                        bordercolor=TEAL,darkcolor=TEAL,lightcolor=TEAL,focuscolor='white')
        style.map('Primary.TButton',background=[('pressed','#003f39'),('active','#00544c')])
        style.configure('TEntry',padding=u(8),bordercolor='#a7bcc6',foreground=INK)
        style.map('TEntry',bordercolor=[('focus',TEAL)],lightcolor=[('focus',TEAL)],
                  darkcolor=[('focus',TEAL)])
        style.configure('TCheckbutton',background='white',foreground=INK,font=self.face(14))
        style.map('TCheckbutton',background=[('active','white')],foreground=[('active',TEAL)])
        style.configure('TNotebook',background=PAPER,borderwidth=0,tabmargins=0)
        style.map('TNotebook.Tab',expand=[('selected',(0,0,0,0))])
        style.configure('TNotebook.Tab',padding=(u(10),u(7)),font=self.face(13,True))
        style.map('TNotebook.Tab',background=[('selected',TEAL),('active','#d7e7eb'),('!selected','#e3ebef')],
                  foreground=[('selected','white'),('!selected',INK)])

    def px(self, value):
        return round(value * self.scale)

    def face(self, size, bold=False):
        return (self.font, -self.px(size), 'bold' if bold else 'normal')

    def label(self,parent,text,size=10,color=INK,bold=False,wrap=True):
        label=tk.Label(parent,text=text,fg=color,bg=parent['bg'],anchor='w',justify='left',
                       font=self.face(round(size*1.35),bold),wraplength=self.px(640),padx=0,pady=0)
        def reflow(event):
            width = max(1, event.width-4)
            if int(label.cget('wraplength')) != width:
                label.configure(wraplength=width)
        if wrap:
            label.bind('<Configure>', reflow)
        return label

    def row(self):
        frame=tk.Frame(self.body,bg=PAPER)
        frame.pack(fill='x',pady=6)
        return frame

    def button(self,parent,name,command,main=False):
        b=ttk.Button(parent,text=name,command=lambda: None if self.busy else command(),
                     style='Primary.TButton' if main else 'TButton')
        b.pack(side='left',padx=(0,7))
        return b

    def clear(self):
        self.body.unbind('<Configure>')
        for widget in self.body.winfo_children():
            widget.destroy()

    def home(self):
        self.clear()
        u = self.px
        self.message.set('RepoCheck does not run, edit or upload your project.')
        self.label(self.body,'Start a source review',20,INK,True).pack(fill='x',pady=(u(5),u(5)))
        self.label(self.body,'Use your own reviewer or AI assistant. Keep replies and evidence together.',
                   11,MUTED).pack(fill='x')
        card=tk.Frame(self.body,bg='white',padx=u(22),
                      highlightbackground='#d2dee4',highlightcolor='#d2dee4',highlightthickness=1)
        card.pack(fill='x')
        def fit_card(event):
            compact = self.win.winfo_height() < u(660 if os.name == 'nt' else 600)
            card.configure(pady=u(8 if compact else 17))
            card.pack_configure(pady=(u(9),u(3)) if compact else (u(18),u(12)))
        self.body.bind('<Configure>', fit_card)
        fit_card(None)
        self.label(card,'Source',11,INK,True).pack(fill='x')
        self.label(card,'Enter a path without quotes or paste a public GitHub repository URL.',
                   10,MUTED).pack(fill='x',pady=(u(3),u(8)))
        self._source_entry(card)
        self.label(card,'Review focus (optional)',10,INK,True).pack(fill='x',pady=(u(16),u(6)))
        self.scope=tk.StringVar()
        ttk.Entry(card,textvariable=self.scope,font=self.face(15)).pack(fill='x')
        self.extended=tk.BooleanVar(value=False)
        ttk.Checkbutton(card,text='Extended review  ·  Add a blind second review before the challenge',
                        variable=self.extended).pack(anchor='w',pady=(u(14),0))
        tk.Frame(card,bg='#dfe8ec',height=1).pack(fill='x',pady=u(13))
        self.label(card,'Save outside the source folder. Check hidden files for secrets before sharing.',
                   10,MUTED).pack(fill='x')
        actions=self.row()
        self.button(actions,'Create workspace…',self.create,True)
        self.button(actions,'Resume review…',self.resume)
        self.button(actions,'Try example…',lambda:self.create(True))
        self.label(self.body,'Try example opens an offline review with simulated evidence.',
                   10,MUTED).pack(fill='x',pady=u(6))

    def _source_entry(self, card):
        u = self.px
        self.target=tk.StringVar()
        source=tk.Frame(card,bg='white')
        source.pack(fill='x')
        entry=ttk.Entry(source,width=12,textvariable=self.target,font=self.face(15))
        entry.pack(side='left',fill='x',expand=True,padx=(0,u(8)))
        entry.focus_set()
        self.button(source,'Choose folder',lambda:self.choose(True))
        self.button(source,'Choose file or ZIP',lambda:self.choose(False))

    def choose(self,folder):
        path=filedialog.askdirectory() if folder else filedialog.askopenfilename()
        if path:
            self.target.set(path)

    def create(self,example=False):
        value=self.target.get()
        scope=self.scope.get().strip() or DEFAULT_SCOPE
        extended=self.extended.get()
        if not example and not value.strip():
            return messagebox.showinfo('Choose a source','Choose a file or folder, or enter a public GitHub URL.')
        parent=filedialog.askdirectory(title='Choose a parent folder outside your source')
        if parent:
            root=Path(parent)/(('RepoCheck-demo-' if example else 'RepoCheck-')+datetime.now().strftime('%Y%m%d-%H%M%S'))
            self.run(root,lambda:demo(root) if example else prepare(value,root,scope,extended=extended))

    def resume(self):
        folder=filedialog.askdirectory(title='Select the review folder containing 01-review')
        if folder:
            self.run(Path(folder))

    def run(self,root,action=None,editor=None):
        self.busy=True
        self.message.set('Checking the workspace… Keep this window open.')
        committed=False
        def work():
            nonlocal committed
            if action:
                action()
                committed=True
            return current(root)
        future=self.pool.submit(work)
        def done():
            if not future.done():
                return self.win.after(75,done)
            self.busy=False
            try:
                result=future.result()
                if editor and editor.winfo_exists():
                    editor.destroy()
                self.show(root,*result)
            except Exception as exc:
                if committed:
                    if editor and editor.winfo_exists():
                        editor.destroy()
                    self.clear()
                    self.message.set('Step saved. Select Check files to reload it. Do not submit it again.')
                    self.label(self.body,str(root)).pack(fill='x')
                    nav=self.row()
                    self.button(nav,'Check files',lambda:self.run(root),True)
                    self.button(nav,'Home',self.home)
                    messagebox.showerror('Step saved. Refresh failed',str(exc))
                    return
                self.message.set('Review paused. Check the details and retry the current step.')
                messagebox.showerror('Review stopped',str(exc))
        self.win.after(50,done)

    def show(self,root,latest,complete,view=None):
        folder=view or latest
        history=folder!=latest
        self.clear()
        order=steps(root)
        step=order.index(folder.name)
        location = str(root)
        if len(location) > 78:
            location = location[:24] + '…' + location[-52:]
        self.message.set(location)
        nav=self.row()
        self.button(nav,'Home',self.home)
        self.button(nav,'Open workspace',lambda:self.open_folder(root))
        self.button(nav,'Check files',lambda:self.run(root))
        picker=ttk.Combobox(nav,state='readonly',width=17,font=self.face(13),values=order[:order.index(latest.name)+1])
        picker.set(folder.name)
        picker.pack(side='right',ipady=4)
        def switch(event):
            if not self.busy:
                self.show(root,latest,complete,root/picker.get())
        picker.bind('<<ComboboxSelected>>',switch)
        result=complete and not history
        title='Review result' if result else TITLES[folder.name]
        context = 'EARLIER STEP   /   READ ONLY' if history else ('REVIEW COMPLETE' if result else
                  f'STEP {step+1} OF {len(order)-1}')
        self.label(self.body,context,9,TEAL,True).pack(fill='x',pady=(self.px(10),self.px(3)))
        self.label(self.body,title,17,INK,True).pack(fill='x')
        hint=guidance(folder.name,result,'01-independent' in order)
        self.label(self.body,hint,10,MUTED).pack(fill='x',pady=(self.px(5),self.px(14)))
        self._tabs(folder)
        self._actions(root,folder,result,not (complete or history))

    def _tabs(self,folder):
        self.tabs=ttk.Notebook(self.body)
        self.tabs.enable_traversal()
        self.panels=[]
        self.tabs.pack(fill='both',expand=True)
        for name,title in [('report.txt','Report'),('debug-and-learn.md','Debug and Learn'),('prompt.txt','Instructions'),('findings.txt','Findings'),
                           ('handoff.txt','Repair plan'),('template.json','Response form'),('changes.json','Changes'),
                           ('evidence.json','Evidence'),('decisions.json','Decisions')]:
            path=folder/name
            if path.is_file():
                box=ScrolledText(self.tabs,width=45,height=6,wrap='word',padx=14,pady=10,
                                 font=(self.mono if name.endswith('.json') else self.face(15)),
                                 spacing2=self.px(3),spacing3=self.px(4),fg=INK,bg='white',
                                 selectbackground=TEAL,selectforeground='white',relief='flat')
                box.insert('1.0',path.read_text(encoding='utf-8'))
                if name == 'report.txt':
                    box.tag_configure('summary',font=self.face(17,True),foreground=INK)
                    box.tag_add('summary','1.0','1.end')
                box.configure(state='disabled')
                self.panels.append(box)
                self.tabs.add(box,text=' '+title+' ')

    def _actions(self,root,folder,result,editable):
        repair = folder.name == '03-repair'
        actions=self.row()
        actions.pack(before=self.tabs,side='bottom')
        if editable and repair:
            self.button(actions,'Ready to test',lambda:self.run(root,lambda:ready(root)),True)
            self.button(actions,'Leave open…',lambda:self.leave_open(root))
        elif editable:
            self.button(actions,'Import JSON…',lambda:self.import_file(root),True)
            self.button(actions,'Paste response…',lambda:self.paste(root))
        self.button(actions,'Copy tab',self.copy)
        if result:
            self.button(actions,'Copy question template',self.copy_question)
        self._folder_action(actions,root,folder,editable,repair)

    def _folder_action(self,actions,root,folder,editable,repair):
        if folder.name=='01-independent':
            self.button(actions,'Open 01-review',lambda:self.open_folder(root/'01-review'))
        elif not editable:
            self.button(actions,'Open step folder',lambda:self.open_folder(folder))
        elif not repair and (folder/'template.json').is_file():
            self.button(actions,'Fill template…',lambda:self.paste(root,(folder/'template.json').read_text(encoding='utf-8')))

    def leave_open(self,root):
        if messagebox.askyesno('Leave repairs open?',
                'Finish this review without recording test evidence? Repairs will remain open in the report.',
                default='no'):
            self.run(root,lambda:ready(root,leave_open=True))

    def open_folder(self,path):
        try:
            if os.name=='nt':
                os.startfile(str(path))
            else:
                subprocess.Popen(['xdg-open',str(path)])
        except OSError as exc:
            messagebox.showerror('Open folder',str(exc))

    def _copy_text(self, text, message):
        self.win.clipboard_clear()
        self.win.clipboard_append(text)
        self.message.set(message)

    def copy_question(self):
        self._copy_text(QUESTION, 'Copied a blank template. Paste into a private note outside the workspace and source.')

    def copy(self):
        box=self.panels[self.tabs.index('current')]
        self._copy_text(box.get('1.0','end-1c'), 'Copied this tab only. Check the sharing instructions above before attaching files.')

    def paste(self,root,initial=""):
        popup=tk.Toplevel(self.win)
        popup.title('Import response')
        popup.transient(self.win)
        popup.configure(bg=PAPER)
        popup.geometry(f'{self.px(660)}x{self.px(440)}')
        popup.minsize(self.px(430),self.px(280))
        self.label(popup,'Response JSON',14,INK,True).pack(fill='x',padx=16,pady=(14,4))
        self.label(popup,'Use raw JSON without Markdown fences. Keep the reference and IDs unchanged.',
                   10,MUTED).pack(fill='x',padx=16)
        box=ScrolledText(popup,width=60,height=8,wrap='word',font=self.mono,padx=10,pady=8,relief='flat')
        box.pack(fill='both',expand=True,padx=12,pady=12)
        box.insert('1.0',initial)
        box.focus_set()
        def submit():
            raw=box.get('1.0','end-1c').encode()
            self.run(root,lambda:advance(root,raw),popup)
        actions=tk.Frame(popup,bg=PAPER)
        actions.pack(side='bottom',before=box.frame,fill='x',padx=12,pady=(0,12))
        self.button(actions,'Import response',submit,True)
        popup.grab_set()

    def import_file(self,root):
        path=filedialog.askopenfilename(title='Choose a JSON response saved outside the step folders')
        if path:
            self.run(root,lambda:_advance_file(root,path))

    def close(self):
        if not self.busy:
            self.pool.shutdown()
            self.win.destroy()


def launch():
    if sys.platform=='win32':
        import ctypes
        kernel=ctypes.windll.kernel32
        ids=(ctypes.c_uint32*2)()
        if kernel.GetConsoleProcessList(ids,2) in (1,2):
            kernel.FreeConsole()
    root=tk.Tk()
    App(root)
    root.mainloop()
