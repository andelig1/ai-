# -*- coding: utf-8 -*-
"""Trick or Alice — AIR 剧本校对工具

不需要命令行；本文件也可以直接 python editor_gui.pyw 运行。
"""
import json
import os
import queue
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import review_notes  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(os.path.dirname(ROOT), 'work')
ZH = os.path.join(WORK, 'zh')
UNITS = os.path.join(WORK, 'units.json')
NOTES = os.path.join(WORK, 'review_notes.json')
CFG = os.path.join(ROOT, 'tools', 'edit_config.json')

KANA = re.compile(r'[\u3041-\u30fa\u30fd\u30fe]')
TAG = re.compile(r'\[\s*([A-Za-z_][\w]*)')
UI_FONT = ('Microsoft YaHei UI', 10)
MONO = ('Microsoft YaHei UI', 11)

def console_python():
    """返回带控制台的 python.exe（本程序可能被 pythonw 启动）。"""
    exe = sys.executable or 'python'
    d, b = os.path.split(exe)
    if b.lower().startswith('pythonw'):
        cand = os.path.join(d, 'python.exe')
        if os.path.exists(cand):
            return cand
    return exe

def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    # utf-8-sig：记事本/PowerShell 存出来的 BOM 也能读
    with open(path, encoding='utf-8-sig') as f:
        return json.load(f)

def json_line_of(path, key):
    """1-based line number of the "key": line inside the json file."""
    needle = '"%s"' % key
    with open(path, encoding='utf-8') as f:
        for i, line in enumerate(f, 1):
            if needle in line:
                return i
    return 0

def shell_open(exe, params, cwd=None):
    """用 ShellExecuteW 打开（等同双击 / 资源管理器启动）。

    必须走 shell：VS Code 这类 Electron 程序如果被直接 Popen 成我们的子进程，
    在受限的父进程环境里会立刻退出（和游戏 exe 同一个坑），走 shell 就正常。
    """
    import ctypes
    try:
        rc = ctypes.windll.shell32.ShellExecuteW(
            None, 'open', exe, params, cwd or ROOT, 1)
        return rc > 32
    except Exception:  # noqa: BLE001
        return False

def editor_label():
    prefix, _ = resolve_editor()
    name = os.path.basename(prefix[-1]).lower()
    if 'code' in name:
        return '在 VS Code 中打开 JSON'
    if 'notepad' in name:
        return '用记事本打开 JSON'
    return '用 %s 打开 JSON' % os.path.basename(prefix[-1])

def resolve_editor():
    """返回 (启动用命令行列表, 是否支持 file:line)。优先级：环境变量 > 配置 > VS Code > 记事本。"""
    cfg = load_json(CFG, {}) or {}
    want = (os.environ.get('CN_JSON_EDITOR') or cfg.get('json_editor') or 'auto').strip()
    if want and want.lower() != 'auto':
        cmd = shlex.split(want, posix=False)
        base = os.path.basename(cmd[0]).lower()
        return cmd, ('code' in base or 'code' in want.lower())
    cands = [
        os.path.join(os.environ.get('LOCALAPPDATA', ''),
                     r'Programs\Microsoft VS Code\Code.exe'),
        os.path.join(os.environ.get('ProgramFiles', ''),
                     r'Microsoft VS Code\Code.exe'),
        r'D:\Microsoft VS Code\Code.exe',
        r'C:\Program Files\Microsoft VS Code\Code.exe',
    ]
    for c in cands:
        if c and os.path.exists(c):
            return [c], True
    for name in ('code.cmd', 'code'):
        p = shutil.which(name)
        if p:
            return ['cmd', '/c', p], True
    return ['notepad.exe'], False

def line_no(uid):
    n = uid.rpartition('#')[2]
    return int(n) if n.isdigit() else 0

def window_titles():
    import ctypes
    import ctypes.wintypes as wt
    u = ctypes.windll.user32
    out = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, l):
        if u.IsWindowVisible(h):
            n = u.GetWindowTextLengthW(h)
            if n:
                b = ctypes.create_unicode_buffer(n + 2)
                u.GetWindowTextW(h, b, n + 2)
                out.append(b.value)
        return True

    u.EnumWindows(cb, 0)
    return out

class App:
    def __init__(self, root):
        self.root = root
        self.units = {u['id']: u for u in load_json(UNITS, [])}
        self.files = {}          # 场景 -> {uid: text}
        self.notes = {}          # 只供编辑器使用，不参与译文导出
        self.notes_error = ''
        self.rows = []           # 搜索结果
        self.current = None      # 当前编辑的 uid
        self.mode = 'search'     # search = 搜索结果视图；file = 某个 json 的文件视图
        self.file_scene = None
        self.dirty = False
        self.proc = None
        self.q = queue.Queue()

        root.title('汉化文本编辑器 — Trick or Alice')
        root.geometry('1280x860')
        root.minsize(1000, 640)
        self._build_ui()
        self.reload_data()
        self.root.after(300, self._auto_select)
        self.ent.focus_set()
        self.do_search()
        # 任何回调异常都要看得见，不能"点了没反应"
        self.root.report_callback_exception = self._on_error
        if os.environ.get('CN_EDITOR_AUTOSELECT'):
            # 仅用于截图/自检：自动选中第一条
            self.root.after(500, self._auto_select)
        demo = os.environ.get('CN_EDITOR_DEMO')
        if demo:
            self.root.after(600, lambda: self._demo(demo))
        self.root.after(120, self._pump)

    def _demo(self, mode):
        """截图/自检用：搜一搜，可选直接进入文件视图。"""
        self.var_search.set('蒂蒂尔')
        self.do_search()
        if mode == 'file' and self.rows:
            self.enter_file(self.rows[0]['uid'])

    def _auto_select(self):
        kids = self.tree.get_children()
        if kids:
            self.tree.selection_set(kids[0])
            self.tree.focus(kids[0])
            self.on_select()

    # ---------------------------------------------------------------- UI
    def _build_ui(self):
        st = ttk.Style()
        try:
            st.theme_use('vista')
        except tk.TclError:
            pass
        st.configure('.', font=UI_FONT)
        st.configure('Treeview', rowheight=24)

        bar = ttk.Frame(self.root, padding=(10, 8))
        bar.pack(fill='x')
        ttk.Label(bar, text='搜索').pack(side='left')
        self.var_search = tk.StringVar()
        self.ent = ttk.Entry(bar, textvariable=self.var_search, width=34)
        self.ent.pack(side='left', padx=(6, 6))
        self.ent.bind('<Return>', lambda e: self.do_search())
        ttk.Button(bar, text='搜索 (Enter)', command=self.do_search).pack(side='left')

        self.var_scope = tk.StringVar(value='both')
        ttk.Radiobutton(bar, text='译文+原文', variable=self.var_scope,
                        value='both').pack(side='left', padx=(14, 0))
        ttk.Radiobutton(bar, text='仅译文', variable=self.var_scope,
                        value='zh').pack(side='left')
        ttk.Radiobutton(bar, text='仅原文', variable=self.var_scope,
                        value='src').pack(side='left')

        ttk.Label(bar, text='  场景').pack(side='left')
        self.var_scene = tk.StringVar(value='全部')
        self.cmb_scene = ttk.Combobox(bar, textvariable=self.var_scene, width=18,
                                      state='readonly')
        self.cmb_scene.pack(side='left', padx=4)
        self.cmb_scene.bind('<<ComboboxSelected>>', lambda e: self.do_search())

        self.lbl_count = ttk.Label(bar, text='', foreground='#555')
        self.lbl_count.pack(side='right')

        bar2 = ttk.Frame(self.root, padding=(10, 0, 10, 6))
        bar2.pack(fill='x')
        self.btn_back = ttk.Button(bar2, text='← 返回搜索结果',
                                   command=self.back_to_search, state='disabled')
        self.btn_back.pack(side='left')
        self.lbl_mode = ttk.Label(bar2, text='', foreground='#0a6b3d')
        self.lbl_mode.pack(side='left', padx=10)
        self.var_pending = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar2, text='仅待审备注', variable=self.var_pending,
                        command=self.do_search).pack(side='left')
        ttk.Label(bar2, text='双击某一行 = 左侧列表换成这条所在的 JSON 的全部内容',
                  foreground='#777').pack(side='right')

        mid = ttk.Panedwindow(self.root, orient='horizontal')
        mid.pack(fill='both', expand=True, padx=10)

        left = ttk.Frame(mid)
        cols = ('scene', 'line', 'review', 'zh', 'src')
        self.tree = ttk.Treeview(left, columns=cols, show='headings',
                                 selectmode='browse')
        for c, t, w, a in (('scene', '场景', 84, 'w'), ('line', '行', 44, 'e'),
                           ('review', '备注', 64, 'w'),
                           ('zh', '译文', 330, 'w'), ('src', '原文', 300, 'w')):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor=a, stretch=(c in ('zh', 'src')))
        vs = ttk.Scrollbar(left, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=vs.set)
        self.tree.pack(side='left', fill='both', expand=True)
        vs.pack(side='right', fill='y')
        self.tree.bind('<<TreeviewSelect>>', self.on_select)
        self.tree.bind('<Double-1>', self.on_double)
        mid.add(left, weight=3)

        right = ttk.Frame(mid, padding=(10, 0, 0, 0))
        self.lbl_pos = ttk.Label(right, text='未选择 — 左侧搜索后选一条',
                                 font=('Microsoft YaHei UI', 10, 'bold'))
        self.lbl_pos.pack(anchor='w')

        ttk.Label(right, text='原文（只读）').pack(anchor='w', pady=(8, 2))
        self.txt_src = tk.Text(right, height=4, wrap='char', font=MONO, undo=False,
                               background='#f4f4f4', relief='flat',
                               highlightthickness=1, highlightbackground='#ccc')
        self.txt_src.pack(fill='x')

        ttk.Label(right, text='译文（可编辑 — 保留 [ ] 里的标签，只改文字）'
                  ).pack(anchor='w', pady=(10, 2))
        self.txt_zh = tk.Text(right, height=8, wrap='char', font=MONO, undo=True,
                              relief='flat', highlightthickness=1,
                              highlightbackground='#999')
        self.txt_zh.pack(fill='x')
        self.txt_zh.bind('<KeyRelease>', self.on_edit)

        btns = ttk.Frame(right)
        btns.pack(fill='x', pady=(10, 6))
        self.btn_save = ttk.Button(btns, text='保存修改 (Ctrl+S)', command=self.save)
        self.btn_save.pack(side='left')
        self.btn_revert = ttk.Button(btns, text='还原', command=self.revert)
        self.btn_revert.pack(side='left', padx=6)
        self.btn_open = ttk.Button(btns, text=editor_label(), command=self.open_json)
        self.btn_open.pack(side='left')

        self.review_tabs = ttk.Notebook(right)
        self.review_tabs.pack(fill='both', expand=True, pady=(8, 0))
        self.notes_tab = ttk.Frame(self.review_tabs, padding=8)
        tools_tab = ttk.Frame(self.review_tabs, padding=8)
        self.review_tabs.add(self.notes_tab, text='汉化备注')
        self.review_tabs.add(tools_tab, text='打包与日志')
        self.lbl_note = ttk.Label(self.notes_tab, text='选中一句后自动显示备注',
                                  foreground='#8a5300')
        self.lbl_note.pack(anchor='w')
        note_body = ttk.Frame(self.notes_tab)
        note_body.pack(fill='both', expand=True, pady=6)
        self.txt_note = tk.Text(note_body, height=6, wrap='char', font=UI_FONT,
                                background='#fff9e9', relief='flat',
                                state='disabled')
        note_scroll = ttk.Scrollbar(note_body, orient='vertical',
                                    command=self.txt_note.yview)
        self.txt_note.configure(yscrollcommand=note_scroll.set)
        self.txt_note.pack(side='left', fill='both', expand=True)
        note_scroll.pack(side='right', fill='y')
        note_buttons = ttk.Frame(self.notes_tab)
        note_buttons.pack(fill='x')
        self.btn_note_resolve = ttk.Button(note_buttons, text='标为已审查',
                                           command=self.toggle_note,
                                           state='disabled')
        self.btn_note_resolve.pack(side='left')
        ttk.Button(note_buttons, text='刷新备注', command=self.refresh_notes
                   ).pack(side='left', padx=6)

        ttk.Label(tools_tab,text='保留变量和控制符。每条对应一个文本块，请保留初译行数。').pack(anchor='w')

        pk = ttk.LabelFrame(tools_tab, text='发布', padding=8)
        pk.pack(fill='x', pady=(8, 0))

        self.btn_build = ttk.Button(pk, text='打包并安装到游戏 (F5)', command=self.build)
        self.btn_build.pack(anchor='w', pady=(6, 0))
        self.lbl_game = ttk.Label(pk, text='', foreground='#555', wraplength=520)
        self.lbl_game.pack(anchor='w', pady=(6, 0))
        mid.add(right, weight=2)

        logf = ttk.LabelFrame(self.root, text='日志', padding=(8, 4))
        logf.pack(fill='both', padx=10, pady=(0, 6))
        self.log = tk.Text(logf, height=9, wrap='word', font=('Consolas', 9),
                           background='#1e1e1e', foreground='#d8d8d8',
                           insertbackground='#d8d8d8', relief='flat')
        lg = ttk.Scrollbar(logf, orient='vertical', command=self.log.yview)
        self.log.configure(yscrollcommand=lg.set)
        self.log.pack(side='left', fill='both', expand=True)
        lg.pack(side='right', fill='y')

        self.status = ttk.Label(self.root, text='', anchor='w', padding=(12, 2),
                                foreground='#333')
        self.status.pack(fill='x')

        self.root.bind('<Control-s>', lambda e: (self.save(), 'break')[1])
        self.root.bind('<F5>', lambda e: self.build())
        self.root.bind('<Escape>', lambda e: self.back_to_search())

    # ---------------------------------------------------------------- data
    def reload_data(self):
        self._load_notes()
        self.files = {}
        for fn in sorted(os.listdir(ZH)):
            if fn.endswith('.json'):
                self.files[fn[:-5]] = load_json(os.path.join(ZH, fn), {})
        scenes = ['全部'] + sorted(self.files)
        self.cmb_scene['values'] = scenes
        self.lbl_game.configure(text='仅安装至 play_cn/package.dat。请先退出游戏。')

        total = sum(len(v) for v in self.files.values())
        self._log('载入 %d 个场景文件，%d 行译文' % (len(self.files), total))
        self.set_status('%d 行译文 / %d 个场景' % (total, len(self.files)))

    def _load_notes(self):
        self.notes_error = ''
        try:
            self.notes = review_notes.load_notes(NOTES)
        except (OSError, ValueError) as exc:
            self.notes = {}
            self.notes_error = '备注读取失败：%s' % exc
            self._log(self.notes_error)

    def _show_note(self, uid, translation):
        note = self.notes.get(uid)
        state = review_notes.note_state(note, translation)
        self.lbl_note.configure(text=(self.notes_error or
            ('%s · 仅供编辑器审校，不写入补丁' % state if note else
             '本句暂无备注（不代表已经完成语义审校）')))
        text = self.notes_error or (note['text'] if note else '')
        if state == '译文已变':
            text = ('这条备注对应的译文已经变化，请结合当前译文重新审查。\n\n' + text)
        self.txt_note.configure(state='normal')
        self.txt_note.delete('1.0', 'end')
        self.txt_note.insert('1.0', text)
        self.txt_note.configure(state='disabled')
        self.btn_note_resolve.configure(
            state='normal' if note and not self.notes_error else 'disabled',
            text='重新标为待审' if state == '已审' else '标为已审查')
        self.review_tabs.select(self.notes_tab)

    def refresh_notes(self):
        self._load_notes()
        for iid in self.tree.get_children():
            row = self.rows[int(iid)]
            self.tree.set(iid, 'review', review_notes.note_state(
                self.notes.get(row['uid']), row['zh']))
        if self.current:
            self._show_note(self.current, self.txt_zh.get('1.0', 'end-1c'))

    def toggle_note(self):
        if not self.current:
            return
        # Surface malformed files rather than overwriting them with an empty map.
        try:
            notes = review_notes.load_notes(NOTES)
            note = notes.get(self.current)
            if not note:
                self.refresh_notes()
                return
            if self.dirty:
                messagebox.showinfo('先保存译文', '请先保存当前译文，再标记审查结果。')
                return
            text = self.txt_zh.get('1.0', 'end-1c')
            state = review_notes.note_state(note, text)
            note = dict(note, status='pending' if state == '已审' else 'resolved',
                        translation=text)
            self.notes = review_notes.save_note(NOTES, self.current, note)
        except (OSError, ValueError) as exc:
            messagebox.showerror('备注未保存', str(exc))
            return
        self.refresh_notes()
        self.set_status('已更新 %s 的审查状态（备注不参与打包）' % self.current)

    def all_rows(self):
        out = []
        for scene in sorted(self.files):
            for uid, zh in self.files[scene].items():
                u = self.units.get(uid)
                out.append(dict(scene=scene, uid=uid, zh=zh,
                                src=u['src'] if u else '',
                                line=u['line'] if u else line_no(uid)))
        return out

    # ---------------------------------------------------------------- search
    def _fill_tree(self, rows):
        """把 rows 画进列表（搜索视图和文件视图共用）。"""
        self.rows = rows
        self.tree.delete(*self.tree.get_children())
        for i, r in enumerate(rows):
            self.tree.insert('', 'end', iid=str(i),
                             values=(r['scene'], r['line'],
                                     review_notes.note_state(self.notes.get(r['uid']), r['zh']),
                                     r['zh'].replace('\n', ' ')[:62],
                                     r['src'].replace('\n', ' ')[:62]))

    def do_search(self):
        kw = self.var_search.get().strip()
        scope = self.var_scope.get()
        scene = self.var_scene.get()
        rows = self.all_rows()
        if self.var_pending.get():
            rows = [r for r in rows if review_notes.note_state(
                self.notes.get(r['uid']), r['zh']) in ('待审', '译文已变')]
        if scene and scene != '全部':
            rows = [r for r in rows if r['scene'] == scene]
        if kw:
            if scope == 'zh':
                rows = [r for r in rows if kw in r['zh']]
            elif scope == 'src':
                rows = [r for r in rows if kw in r['src']]
            else:
                rows = [r for r in rows if kw in r['zh'] or kw in r['src']]
        rows.sort(key=lambda r: (r['scene'], r['line']))
        self.mode = 'search'
        self.file_scene = None
        self._fill_tree(rows)
        self.btn_back.configure(state='disabled')
        self.lbl_mode.configure(text='')
        self.lbl_count.configure(text='%d 条结果' % len(rows))
        self._log('搜索「%s」→ %d 条' % (kw or '(空)', len(rows)))

    def enter_file(self, uid, focus_row=True):
        """进入 uid 所在的 json：列表改成显示该文件全部内容，并选中这一条。"""
        scene = uid.rpartition('#')[0]
        if scene not in self.files:
            messagebox.showerror('找不到文件', '没有 work/zh/%s.json' % scene)
            return
        if self.dirty and not messagebox.askyesno('未保存', '当前修改还没保存，放弃吗？'):
            return
        self.dirty = False
        data = self.files[scene]
        rows = []
        for k, v in data.items():
            u = self.units.get(k)
            rows.append(dict(scene=scene, uid=k, zh=v,
                             src=u['src'] if u else '',
                             line=u['line'] if u else line_no(k)))
        rows.sort(key=lambda r: r['line'])
        self.mode = 'file'
        self.file_scene = scene
        self._fill_tree(rows)
        self.btn_back.configure(state='normal')
        self.lbl_mode.configure(text='📄 文件视图：work\\zh\\%s.json —— %d 行'
                                     % (scene, len(rows)))
        self.lbl_count.configure(text='%d 行' % len(rows))
        self._log('进入 %s.json（%d 行）' % (scene, len(rows)))
        idx = next((i for i, r in enumerate(rows) if r['uid'] == uid), None)
        if idx is not None and focus_row:
            iid = str(idx)
            self.tree.selection_set(iid)
            self.tree.focus(iid)
            self.tree.see(iid)
            self.on_select(force=True)
        self.set_status('文件视图：%s.json（双击 = 在 VS Code 打开该行）' % scene)

    def back_to_search(self):
        self.do_search()
        self.set_status('已返回搜索结果')

    def on_double(self, event=None):
        """双击 = 把左侧列表换成这条所在的 json 的全部内容（不调用外部编辑器）。

        已经在同一个文件视图里再双击，就只是重新定位到那一行。
        """
        if event is not None:
            iid = self.tree.identify_row(event.y)
            if not iid:
                return
            self.tree.selection_set(iid)
            self.tree.focus(iid)
        sel = self.tree.selection()
        if not sel:
            return
        i = int(sel[0])
        if i >= len(self.rows):
            return
        uid = self.rows[i]['uid']
        scene = uid.rpartition('#')[0]
        if self.mode == 'file' and scene == self.file_scene:
            self.current = uid
            self.on_select(force=True)
            self.tree.see(sel[0])
            return
        self.enter_file(uid)

    def on_select(self, event=None, force=False):
        sel = self.tree.selection()
        if not sel:
            return
        i = int(sel[0])
        if i >= len(self.rows):
            return
        if self.dirty and not force and not messagebox.askyesno('未保存', '当前修改还没保存，放弃吗？'):
            return
        r = self.rows[i]
        self.current = r['uid']
        self.lbl_pos.configure(text='%s   （%s.was 中文 %d 行 · 日文 %d 行）'
                               % (r['uid'], r['scene'], r['line'], self.units[r['uid']]['jp_line']))
        self.txt_src.configure(state='normal')
        self.txt_src.delete('1.0', 'end')
        self.txt_src.insert('1.0', r['src'])
        self.txt_src.configure(state='disabled')
        self.txt_zh.delete('1.0', 'end')
        self.txt_zh.insert('1.0', r['zh'])
        self._show_note(r['uid'], r['zh'])
        self.dirty = False
        self.set_status('正在编辑 %s' % r['uid'])

    def on_edit(self, event=None):
        if not self.dirty:
            self.dirty = True
            self.set_status('有未保存的修改 — Ctrl+S 保存')

    def revert(self):
        if not self.current:
            return
        for scene, d in self.files.items():
            if self.current in d:
                self.txt_zh.delete('1.0', 'end')
                self.txt_zh.insert('1.0', d[self.current])
                self.dirty = False
                self.set_status('已还原 %s' % self.current)
                return

    def open_json(self):
        if not self.current:
            messagebox.showinfo('提示', '先在左边选一条，再点这里')
            return
        scene = self.current.rpartition('#')[0]
        p = os.path.join(ZH, scene + '.json')
        if not os.path.exists(p):
            messagebox.showerror('找不到文件', '这个场景的 json 不存在：\n' + p)
            return
        prefix, jump = resolve_editor()
        line = json_line_of(p, self.current) or 1
        exe = prefix[-1]
        params = ('-g "%s:%d"' % (p, line)) if jump else '"%s"' % p
        ok = shell_open(exe, params)
        if not ok:
            # 退一步：直接交给系统关联
            try:
                os.startfile(p)
                ok = True
                exe, params = '（系统默认程序）', p
            except Exception as e:  # noqa: BLE001
                messagebox.showerror('打不开 JSON',
                                     '调用 %s 失败：\n%s\n\n请手动打开：\n%s'
                                     % (exe, e, p))
                self._log('✘ 打开 JSON 失败：%s' % p)
                return
        name = os.path.basename(exe)
        self._log('打开 JSON：%s  第 %d 行  （%s）' % (p, line, name))
        self.set_status('已用 %s 打开 %s（定位第 %d 行）'
                        % (name, os.path.basename(p), line))
        self.root.after(2600, lambda: self._verify_opened(p, line, name))

    def _verify_opened(self, path, line, editor):
        """2.6 秒后确认外部编辑器真的起来了；没起来就给出可用的替代操作。"""
        base = os.path.basename(path)
        if any(base in t for t in window_titles()):
            return
        self._show_fallback(path, line, editor)

    def _show_fallback(self, path, line, editor):
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append('%s:%d' % (path, line))
        except Exception:  # noqa: BLE001
            pass
        try:
            with open(path, encoding='utf-8') as f:
                content = f.read().splitlines()[line - 1]
        except Exception:  # noqa: BLE001
            content = ''
        win = tk.Toplevel(self.root)
        win.title('已复制路径 — 外部编辑器没打开')
        win.geometry('860x300')
        win.transient(self.root)
        ttk.Label(win, text='没能调起 %s（可能它以管理员权限运行，普通权限打不开它）。' % editor,
                  padding=(12, 10, 12, 0)).pack(anchor='w')
        ttk.Label(win, text='路径已复制到剪贴板，第 %d 行；也可以点下面的按钮用记事本打开。' % line,
                  padding=(12, 2)).pack(anchor='w')
        box = tk.Text(win, height=4, wrap='char', font=('Consolas', 10))
        box.insert('1.0', path + '\n\n' + content)
        box.configure(state='disabled')
        box.pack(fill='both', expand=True, padx=12, pady=8)
        row = ttk.Frame(win, padding=(12, 0, 12, 12))
        row.pack(fill='x')

        def copy_path():
            self.root.clipboard_clear()
            self.root.clipboard_append('%s:%d' % (path, line))
            self.set_status('路径已复制：%s:%d' % (path, line))

        def open_np():
            shell_open('notepad.exe', '"%s"' % path)
            win.destroy()

        ttk.Button(row, text='复制路径', command=copy_path).pack(side='left')
        ttk.Button(row, text='用记事本打开', command=open_np).pack(side='left', padx=8)
        ttk.Button(row, text='关闭', command=win.destroy).pack(side='right')
        self._log('⚠ 外部编辑器未启动，路径已复制到剪贴板')

    # ---------------------------------------------------------------- save
    def validate(self, uid, text):
        from air import validate
        return validate(self.units[uid]['initial'], text)

    def _backup(self, scene):
        """写文件前先备份一份，出问题能回滚（work/zh_backup/）。"""
        src = os.path.join(ZH, scene + '.json')
        if not os.path.exists(src):
            return None
        d = os.path.join(WORK, 'zh_backup')
        os.makedirs(d, exist_ok=True)
        dst = os.path.join(d, '%s.%s.json' % (scene, time.strftime('%Y%m%d-%H%M%S')))
        try:
            shutil.copyfile(src, dst)
            return dst
        except Exception:  # noqa: BLE001
            return None

    def save(self):
        if not self.current:
            messagebox.showinfo('提示', '先在左边选一条')
            return
        text = self.txt_zh.get('1.0', 'end').rstrip('\n')
        bad = self.validate(self.current, text)
        if bad:
            messagebox.showerror('没保存，校验不通过',
                                 '\n\n'.join('· ' + b for b in bad))
            return
        scene = self.current.rpartition('#')[0]
        data = self.files.setdefault(scene, {})
        data[self.current] = text
        self._backup(scene)
        path = os.path.join(ZH, scene + '.json')
        ordered = dict(sorted(data.items(), key=lambda kv: line_no(kv[0])))
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(ordered, f, ensure_ascii=False, indent=1)
            f.write('\n')
        self.dirty = False
        # 同步刷新列表里的那一行
        for i, r in enumerate(self.rows):
            if r['uid'] == self.current:
                r['zh'] = text
                self.tree.item(str(i), values=(r['scene'], r['line'],
                                               review_notes.note_state(self.notes.get(r['uid']), text),
                                               text.replace('\n', ' ')[:80],
                                               r['src'].replace('\n', ' ')[:80]))
                break
        self._show_note(self.current, text)
        self._log('保存 %s → work/zh/%s.json' % (self.current, scene))
        self.set_status('已保存 %s（记得点「打包并安装」生效）' % self.current)

    # ---------------------------------------------------------------- build
    def build(self):
        if self.proc and self.proc.poll() is None:
            messagebox.showinfo('提示', '正在打包，请稍等')
            return
        if self.dirty and not messagebox.askyesno('未保存', '当前修改没保存，继续打包吗？'):
            return
        args = [console_python(), os.path.join('tools', 'edit.py'), 'build']

        self.btn_build.configure(state='disabled')
        self.btn_save.configure(state='disabled')
        self._log('▶ 开始打包：%s' % ' '.join(args))
        self.set_status('打包中…')

        def worker():
            try:
                env = dict(os.environ)
                env['PYTHONIOENCODING'] = 'utf-8'
                self.proc = subprocess.Popen(
                    args, cwd=ROOT, stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT, text=True, encoding='utf-8',
                    errors='replace', env=env, creationflags=0x08000000)
                for line in self.proc.stdout:
                    self.q.put(line.rstrip('\n'))
                self.proc.wait()
                self.q.put('__DONE__%d' % self.proc.returncode)
            except Exception as e:  # noqa: BLE001
                self.q.put('打包异常：%s' % e)
                self.q.put('__DONE__1')

        threading.Thread(target=worker, daemon=True).start()

    def _pump(self):
        try:
            while True:
                msg = self.q.get_nowait()
                if msg.startswith('__DONE__'):
                    rc = int(msg.split('__DONE__')[1])
                    self.btn_build.configure(state='normal')
                    self.btn_save.configure(state='normal')
                    if rc == 0:
                        self._log('✔ 打包完成，已安装到游戏目录')
                        self.set_status('打包完成 —— 直接启动游戏即可')
                    else:
                        self._log('✘ 打包失败（退出码 %d）' % rc)
                        self.set_status('打包失败，看下面的日志')
                        lines = self.log.get('1.0', 'end').strip().splitlines()
                        tail = '\n'.join(lines[-14:])
                        messagebox.showerror(
                            '打包失败',
                            '最后几行日志：\n\n' + tail +
                            '\n\n完整日志已存到 work\\build.log')
                else:
                    self._log(msg)
        except queue.Empty:
            pass
        self.root.after(120, self._pump)

    # ---------------------------------------------------------------- misc
    def _on_error(self, exc, val, tb):
        import traceback
        detail = ''.join(traceback.format_exception(exc, val, tb))
        self._log('✘ 出错：%s' % val)
        self._log(detail)
        try:
            messagebox.showerror('出错了', '%s\n\n详情见下方日志' % val)
        except Exception:  # noqa: BLE001
            pass

    def _log(self, s):
        self.log.insert('end', s + '\n')
        self.log.see('end')

    def set_status(self, s):
        self.status.configure(text=s)

def main():
    root = tk.Tk()
    app = App(root)
    if len(sys.argv) > 1:
        app.var_search.set(' '.join(sys.argv[1:]))
        app.do_search()
    root.mainloop()

if __name__ == '__main__':
    main()