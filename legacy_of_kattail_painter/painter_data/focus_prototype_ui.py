"""Prototyping Trees: plan a focus tree on a canvas and export it for an agent.

Reads the mod from disk and writes only painter_data/focus_prototypes. It must never touch
the draft store (world.docs), except to read icons and warn about unsaved tree drafts.
"""
import re
import textwrap
import tkinter as tk
from tkinter import font as tkfont, messagebox, ttk

from PIL import Image, ImageTk

import focus_prototype_model as fpm
from focus_prototype_model import KINDS, Prototype, UNCHANGED
from model import read_text
from select_ui import Choice, ChoiceBox, ChoiceIndex

COLUMN, ROW = 138, 330              # stretched grid. Focuses normally sit two columns apart.
GAME_COLUMN, GAME_ROW = 96, 130     # the compact view uses the game's spacing
ICON_HEIGHT, CARD_HEIGHT = 96, 176
BLANK = Choice('', 'Blank tree')
COLORS = {'new': '#6fd08c', 'changed': '#ffd16a', 'moved': '#6db7e8', 'same': '#516568', 'removed': '#d9655b'}
LABELS = {'new': 'New', 'changed': 'Changed', 'moved': 'Moved', 'same': 'Unchanged', 'removed': 'Removed'}
LINES = {'all': '#93aaa2', 'any': '#efd072', 'exclusive': '#ea7668'}
BACKGROUND, CARD, TARGET = '#192326', '#304448', '#8dff9e'
MENU = (('all', 'Mandatory Prereq'), ('any', 'Optional Prereq'), ('exclusive', 'Mutually Exclusive'))
THUMBNAIL = 84


def plain(text):
    return re.sub('§.', '', text)


def chosen(box):
    """The code of a ChoiceBox. Typed text counts when it matches exactly one entry."""
    text = box.display.get().strip()
    code = box.index.resolve(text)
    if code is None and text:
        matches = box.index.matching(text)
        if len(matches) != 1:
            raise ValueError(f'"{text}" matches {len(matches) or "no"} entries. Pick one from the list.')
        code = matches[0].code
    code = code or ''
    box.hide()
    box.set(code)
    return code


class FocusIconDialog(tk.Toplevel):
    """Searchable thumbnail grid. Only visible icons are loaded, a few at a time."""
    CELL = (132, 122)

    def __init__(self, parent, images, icons, icon, note, done):
        super().__init__(parent)
        self.title('Focus icon')
        self.geometry('900x680')
        self.transient(parent.winfo_toplevel())
        self.attributes('-alpha', parent.winfo_toplevel().attributes('-alpha'))
        self.images, self.icons, self.done = images, icons, done
        self.photos, self.queue, self._job, self._search_job = {}, [], None, None
        self.icon = tk.StringVar(value=icon)
        self.query = tk.StringVar()
        self.sources = {s: tk.BooleanVar(value=True) for s in ('Mod', 'Vanilla')}
        self.indexes = {}
        bar = ttk.Frame(self, padding=8)
        bar.pack(fill='x')
        ttk.Label(bar, text='Search:').pack(side='left')
        self.search = ttk.Entry(bar, textvariable=self.query)
        self.search.pack(side='left', fill='x', expand=True, padx=6)
        self.search.bind('<KeyRelease>', self.typed)
        for source, var in self.sources.items():
            ttk.Checkbutton(bar, text=source, variable=var, command=self.refresh).pack(side='left', padx=4)
        self.count = ttk.Label(bar)
        self.count.pack(side='left', padx=6)
        foot = ttk.Frame(self, padding=8)
        foot.pack(side='bottom', fill='x')
        row = ttk.Frame(foot)
        row.pack(fill='x')
        ttk.Label(row, text='Wanted art, if none of these fit (optional):').pack(side='left')
        self.note = ttk.Entry(row)
        self.note.insert(0, note)
        self.note.pack(side='left', fill='x', expand=True, padx=6)
        row = ttk.Frame(foot)
        row.pack(fill='x', pady=(6, 0))
        self.chosen = ttk.Label(row)
        self.chosen.pack(side='left')
        ttk.Button(row, text='Cancel', command=self.destroy).pack(side='right')
        ttk.Button(row, text='Use', command=self.ok).pack(side='right')
        ttk.Button(row, text='No icon', command=lambda: self.pick('')).pack(side='right')
        body = ttk.Frame(self)
        body.pack(fill='both', expand=True)
        self.c = tk.Canvas(body, bg=BACKGROUND, highlightthickness=0)
        self.bar = ttk.Scrollbar(body, command=self.scroll)
        self.c.configure(yscrollcommand=self.bar.set)
        self.bar.pack(side='right', fill='y')
        self.c.pack(fill='both', expand=True)
        self.c.bind('<Configure>', lambda e: self.draw())
        self.c.bind('<MouseWheel>', lambda e: self.scroll('scroll', -1 if e.delta > 0 else 1, 'units'))
        self.c.bind('<Button-1>', lambda e: self.click(e))
        self.c.bind('<Double-1>', lambda e: self.click(e) and self.ok())
        self.bind('<Escape>', lambda e: self.destroy())
        self.search.bind('<Return>', lambda e: self.ok())
        self.refresh()
        self.grab_set()
        self.search.focus_set()

    def typed(self, event=None):
        if self._search_job:
            self.after_cancel(self._search_job)
        self._search_job = self.after(120, self.refresh)

    def refresh(self):
        self._search_job = None
        shown = tuple(s for s, v in self.sources.items() if v.get())
        if shown not in self.indexes:
            self.indexes[shown] = ChoiceIndex(Choice(k, k.removeprefix('GFX_').replace('_', ' '))
                                              for k, source in self.icons.items() if source in shown)
        self.matches = [c.code for c in self.indexes[shown].matching(self.query.get())]
        self.count.configure(text=f'{len(self.matches)} icons')
        self.c.yview_moveto(0)
        self.draw()

    def scroll(self, *args):
        self.c.yview(*args)
        self.draw()

    def columns(self):
        return max(1, self.c.winfo_width() // self.CELL[0])

    def draw(self):
        c, (w, h), n = self.c, self.CELL, self.columns()
        rows = (len(self.matches) + n - 1) // n
        c.configure(scrollregion=(0, 0, n * w, max(rows * h, c.winfo_height())), yscrollincrement=h // 2)
        c.delete('all')
        first = max(0, int(c.canvasy(0)) // h)
        last = int(c.canvasy(c.winfo_height())) // h + 1
        self.queue = []
        for i in range(first * n, min(len(self.matches), last * n)):
            icon, x, y = self.matches[i], i % n * w, i // n * h
            c.create_rectangle(x + 3, y + 3, x + w - 3, y + h - 3, fill=CARD,
                               outline='#ffd16a' if icon == self.icon.get() else '#516568')
            c.create_text(x + w / 2, y + h - 16, text=icon.removeprefix('GFX_').removeprefix('goal_')[-38:], fill='white',
                          width=w - 10, font=('Segoe UI', -9), justify='center')
            if icon in self.photos:
                self.put(icon, x, y)
            else:
                self.queue.append((icon, x, y))
        self.chosen.configure(text='Chosen: ' + (self.icon.get() or 'no icon'))
        if self.queue and self._job is None:
            self._job = self.after(1, self.load)

    def put(self, icon, x, y):
        if self.photos[icon]:
            self.c.create_image(x + self.CELL[0] / 2, y + 48, image=self.photos[icon])
        else:
            self.c.create_text(x + self.CELL[0] / 2, y + 48, text='?', fill='orange')

    def load(self):
        self._job = None
        for icon, x, y in self.queue[:6]:
            image = self.images(icon, (THUMBNAIL, THUMBNAIL))
            self.photos[icon] = ImageTk.PhotoImage(image, master=self) if image else None
            self.put(icon, x, y)
        del self.queue[:6]
        if self.queue:
            self._job = self.after(1, self.load)

    def click(self, event):
        x, y = int(self.c.canvasx(event.x)) // self.CELL[0], int(self.c.canvasy(event.y)) // self.CELL[1]
        i = y * self.columns() + x
        if x < self.columns() and i < len(self.matches):
            self.pick(self.matches[i])
            return True

    def pick(self, icon):
        self.icon.set(icon)
        self.draw()

    def ok(self):
        icon, note = self.icon.get(), self.note.get().strip()
        self.destroy()
        self.done(icon, note)

    def destroy(self):
        for job in (self._job, self._search_job):
            if job:
                self.after_cancel(job)
        self._job = self._search_job = None
        super().destroy()


class FormDialog(tk.Toplevel):
    """Labelled fields with OK and Cancel. The dialog stays open while accept() raises."""

    def __init__(self, parent, title, fields, accept):
        super().__init__(parent)
        self.title(title)
        self.transient(parent.winfo_toplevel())
        self.attributes('-alpha', parent.winfo_toplevel().attributes('-alpha'))
        self.accept, self.widgets = accept, {}
        body = ttk.Frame(self, padding=12)
        body.pack(fill='both', expand=True)
        for key, label, initial, choices in fields:
            ttk.Label(body, text=label).pack(anchor='w', pady=(6, 0))
            if choices == 'text':
                w = tk.Text(body, width=70, height=10, wrap='word', undo=True)
                w.insert('1.0', initial)
            elif choices is None:
                w = ttk.Entry(body, width=60)
                w.insert(0, initial)
            else:
                w = ChoiceBox(body, values=choices, width=60)
                w.set(initial)
            w.pack(fill='both' if choices == 'text' else 'x', expand=choices == 'text')
            self.widgets[key] = w
        row = ttk.Frame(body)
        row.pack(fill='x', pady=(12, 0))
        ttk.Button(row, text='Cancel', command=self.destroy).pack(side='right')
        ttk.Button(row, text='OK', command=self.ok).pack(side='right')
        self.bind('<Escape>', lambda e: self.destroy())
        self.grab_set()

    def values(self):
        return {k: w.get('1.0', 'end-1c') if isinstance(w, tk.Text) else chosen(w) if isinstance(w, ChoiceBox) else w.get()
                for k, w in self.widgets.items()}

    def ok(self):
        try:
            self.accept(self.values())
        except (ValueError, OSError) as exc:
            messagebox.showerror(self.title(), str(exc), parent=self)
            return
        self.destroy()


class CardEditor(ttk.Frame):
    """The real text fields of one focus, laid over its card."""

    def __init__(self, canvas, owner, k):
        super().__init__(canvas, padding=6, relief='solid', borderwidth=1)
        self.owner, self.k = owner, k
        f = owner.p.focuses[k]
        self.start = {s: f[s] for s in ('id', 'title', 'desc', 'days', 'effects')}
        self.widgets = {}
        if f['base'] is None:
            self.row('id', 'ID')
        else:
            ttk.Label(self, text=f['id']).pack(anchor='w')
        self.row('title', 'Title')
        self.area('desc', 'Description', 3)
        self.row('days', 'Length in days')
        self.area('effects', 'Effects', 8)
        foot = ttk.Frame(self)
        foot.pack(fill='x', pady=(4, 0))
        ttk.Label(foot, text='Escape cancels', foreground='#777777').pack(side='left')
        ttk.Button(foot, text='Done', command=owner.finish).pack(side='right')
        for w in self.widgets.values():
            w.bind('<Escape>', lambda e: owner.finish(False) or 'break')
            w.bind('<Control-Return>', lambda e: owner.finish() or 'break')
            w.bind('<Control-s>', lambda e: owner.save() or 'break')
        effects = self.widgets['effects']
        effects.bind('<FocusIn>', lambda e: effects.get('1.0', 'end-1c') == UNCHANGED and effects.tag_add('sel', '1.0', 'end-1c'))

    def row(self, key, label):
        line = ttk.Frame(self)
        line.pack(fill='x', pady=1)
        ttk.Label(line, text=label).pack(side='left')
        w = ttk.Entry(line)
        w.insert(0, self.start[key])
        w.pack(side='left', fill='x', expand=True, padx=(6, 0))
        self.widgets[key] = w

    def area(self, key, label, height):
        ttk.Label(self, text=label).pack(anchor='w')
        w = tk.Text(self, height=height, width=44, wrap='word', undo=True, font=('Segoe UI', 9))
        w.insert('1.0', self.start[key])
        w.pack(fill='both', expand=True)
        w.bind('<Tab>', lambda e: e.widget.tk_focusNext().focus_set() or 'break')
        self.widgets[key] = w

    def changed(self):
        now = {k: w.get('1.0', 'end-1c') if isinstance(w, tk.Text) else w.get() for k, w in self.widgets.items()}
        now = {k: v.strip() if k in ('id', 'days') else v for k, v in now.items()}
        return {k: v for k, v in now.items() if v != self.start[k]}


class PrototypeWorkspace(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app, self.cs, self.docs, self.root_dir = app, app.character_store, app.world.docs, app.world.root
        self.store = fpm.STORE
        self.p = None
        self.zoom, self.compact = 1, False
        self.sel, self.drag, self.rubber, self.picking = set(), None, False, None
        self.editor = self.editor_item = None
        self.images, self.textures, self._fonts = {}, None, {}
        self.revision = None
        self._build()

    # ---- widgets ----
    def _build(self):
        def button(parent, text, fn):
            w = ttk.Button(parent, text=text, command=lambda: self.run(fn))
            w.pack(side='left')
            return w
        top = ttk.Frame(self)
        top.pack(fill='x')
        ttk.Label(top, text='Tree or saved prototype:').pack(side='left', padx=(4, 4))
        self.saved_box = ChoiceBox(top, width=46)
        self.saved_box.pack(side='left')
        for text, fn in (('Open', self.open), ('New prototype…', self.new), ('Save', self.save), ('Save as…', self.save_as),
                         ('Notes and details…', self.details), ('Update from tree', self.update_from_tree),
                         ('Export for agent', self.export), ('Copy agent prompt', self.copy_prompt)):
            button(top, text, fn)
        bar = ttk.Frame(self)
        bar.pack(fill='x')
        for text, fn in (('Undo', self.undo), ('Redo', self.redo), ('Add focus', self.add_center)):
            button(bar, text, fn)
        self.find = ChoiceBox(bar, width=34)
        self.find.pack(side='left', padx=(12, 0))
        self.find.bind('<<ComboboxSelected>>', lambda e: self.run(lambda: self.locate(self.find.get())))
        button(bar, 'Locate', lambda: self.locate(self.find.commit()))
        self.layer = ChoiceBox(bar, width=22)
        self.layer.pack(side='left', padx=(12, 0))
        self.layer.bind('<<ComboboxSelected>>', lambda e: self.draw())
        button(bar, '100%', lambda: self.scale(1))
        button(bar, 'Fit', self.fit)
        self.compact_var = tk.BooleanVar()
        ttk.Checkbutton(bar, text='Compact', variable=self.compact_var, command=lambda: self.run(self.toggle_compact)).pack(side='left', padx=6)
        legend = ttk.Frame(bar)
        legend.pack(side='right')
        for state in COLORS:
            tk.Label(legend, text=LABELS[state], bg=COLORS[state], fg='#101818', padx=5).pack(side='left', padx=1)
        self.info = ttk.Label(self, anchor='w', padding=(6, 3))
        self.info.pack(side='bottom', fill='x')
        self.banner = tk.Label(self, bg='#2f6b3c', fg='white', font=('Segoe UI', 11, 'bold'), pady=4)
        c = self.c = tk.Canvas(self, bg=BACKGROUND, highlightthickness=0)
        c.pack(fill='both', expand=True)
        for event, fn in (('<Button-1>', self.press), ('<B1-Motion>', self.motion), ('<ButtonRelease-1>', self.release),
                          ('<Double-1>', self.double), ('<Button-3>', self.context),
                          ('<Button-2>', lambda e: c.scan_mark(e.x, e.y)),
                          ('<B2-Motion>', lambda e: c.scan_dragto(e.x, e.y, gain=1)),
                          ('<MouseWheel>', lambda e: self.scale(self.zoom * (1.2 if e.delta > 0 else 1 / 1.2), e.x, e.y)),
                          ('<Escape>', lambda e: self.cancel()),
                          ('<Delete>', lambda e: self.run(lambda: self.toggle_removed(self.sel)))):
            c.bind(event, fn)
        for key, fn in (('<Control-s>', self.save), ('<Control-z>', self.undo), ('<Control-y>', self.redo)):
            c.bind(key, lambda e, fn=fn: self.run(fn) or 'break')

    def run(self, fn):
        """Run a command, showing problems instead of losing them in a Tk callback."""
        try:
            fn()
        except (ValueError, OSError, KeyError) as exc:
            messagebox.showerror('Prototyping Trees', str(exc), parent=self)

    def refresh(self):
        """Called when the tab is shown and after Painter drafts change."""
        if self.revision != self.docs.revision:
            self.revision = self.docs.revision
            self.images.clear()
            self.textures = None
            self.after_idle(self.draw)      # after the tab has its size
        self.list_saved()

    def list_saved(self):
        """Fill the main list: saved prototypes and every existing tree."""
        self.trees = {}
        choices = []
        for path, _, tree, count in fpm.tree_list(self.root_dir):
            code = f'{path}#{tree}'
            self.trees[code] = path, tree
            choices.append(Choice(code, f'{tree}: existing tree, {count} focuses' if tree else 'Cannot be read'))
        for name in fpm.names(self.store):
            try:
                p = Prototype.load(name, self.store)
                n = p.counts()
                planned = sum(n.values()) - n['same']
                choices.append(Choice(name, f'{name}: saved prototype of {p.data["tree"]}, {planned} planned changes'))
            except (ValueError, KeyError, OSError):
                choices.append(Choice(name, name + ': unreadable'))
        self.saved_box.configure(values=choices)
        self.status()

    def status(self, message=''):
        if not self.p:
            self.info.configure(text='Choose an existing tree or a saved prototype above, then Open. Prototypes are plans: they never change the real trees.')
            return
        n, d = self.p.counts(), self.p.data
        parts = [('* ' if self.p.dirty else '') + d['name'], d['tree'],
                 ', '.join(f'{n[s]} {LABELS[s].lower()}' for s in LABELS if n[s]) or 'empty', f'{self.zoom:.0%}']
        parts.append(message or 'Click icon: choose art. Click text: edit. Drag: move, Shift with descendants. Right-click: links and more. Middle-drag: pan.')
        self.info.configure(text='   |   '.join(parts))

    # ---- files ----
    def show(self, prototype):
        self.close_editor()
        self.cancel()
        self.p, self.sel, self.compact = prototype, set(), self.compact_var.get()
        self.p.known = fpm.focus_ids(self.root_dir)
        self.images.clear()
        self.layer.configure(values=[Choice('', 'All branches')] + [Choice(b, b) for b in sorted(
            {f['base']['branch'] for f in self.p.focuses.values() if f['base'] and f['base']['branch']})])
        self.layer.set('')
        self.changed()
        self.after_idle(self.fit)

    def confirm_leave(self):
        """False when the user wants to stay with unsaved work."""
        self.finish()
        if self.p is None or not self.p.dirty or (self.p.saved is None and not self.p.past):
            return True         # nothing to lose, also for a tree opened only to look at it
        answer = messagebox.askyesnocancel('Unsaved prototype', f'Save the prototype "{self.p.data["name"]}" first?', parent=self)
        if answer:
            try:
                self.save()
            except (ValueError, OSError) as exc:
                messagebox.showerror('Prototyping Trees', str(exc), parent=self)
                return False
        return answer is not None

    def open(self):
        name = chosen(self.saved_box)
        if not name:
            raise ValueError('Choose a tree or a saved prototype in the list first')
        if not self.confirm_leave():
            return
        if name in self.trees:
            self.start_from(name)
        else:
            self.show(Prototype.load(name, self.store))
            if self.stale():
                self.status('The real tree has changed since this was imported. Use Update from tree.')

    def start_from(self, code, name=''):
        """A new prototype of an existing tree."""
        path, tree = self.trees[code]
        self.show(Prototype.from_tree(name or self.free_name(tree or 'tree'), self.root_dir, path, tree,
                                      fpm.disk_localisations(self.root_dir)))
        if path in self.docs.changed:
            messagebox.showwarning('Unsaved drafts', 'This tree has unsaved edits in Focus Tree Editing. The prototype '
                                   'shows the saved tree, because that is what an agent will see.', parent=self)

    def free_name(self, tree):
        name = base = re.sub('[^A-Za-z0-9_ -]', '_', tree).strip('_') + ' plan'
        i = 2
        while self.exists(name):
            name, i = f'{base} {i}', i + 1
        return name

    def stale(self):
        d = self.p.data
        try:
            return fpm.fingerprint(fpm.load_tree(self.root_dir, d['path'], d['tree'])) != d['fingerprint']
        except ValueError:
            return d['imported']

    def new(self):
        if not self.confirm_leave():
            return
        self.list_saved()
        choices = [BLANK] + [c for c in self.saved_box.index.source if c.code in self.trees]

        def accept(v):
            name = fpm.check_name(v['name']) if v['name'].strip() else ''
            if name and self.exists(name):
                raise ValueError('A prototype with that name already exists')
            if v['source']:
                self.start_from(v['source'], name)
            else:
                self.show(Prototype.blank(name or self.free_name(v['tag']), v['tag'], v['tree']))
        return FormDialog(self, 'New prototype', [
            ('name', 'Prototype name (optional)', '', None), ('source', 'Start from', '', choices),
            ('tag', 'Country tag (blank tree only)', '', None),
            ('tree', 'Tree ID (blank tree only, default TAG_TREE)', '', None)], accept)

    def exists(self, name):
        return name.casefold() in {n.casefold() for n in fpm.names(self.store)}

    def need(self):
        self.finish()
        if self.p is None:
            raise ValueError('Open or create a prototype first')
        return self.p

    def save(self):
        p = self.need()
        if p.saved is None and self.exists(p.data['name']):
            raise ValueError('A prototype with that name already exists. Use Save as.')
        p.save(folder=self.store)
        self.list_saved()
        self.saved_box.set(p.data['name'])

    def save_as(self):
        p = self.need()

        def accept(v):
            name = fpm.check_name(v['name'])
            if self.exists(name) and not messagebox.askyesno('Save as', f'Replace the prototype "{name}"?', parent=self):
                raise ValueError('Choose another name')
            p.save(name, self.store)
            self.list_saved()
            self.saved_box.set(name)
        return FormDialog(self, 'Save prototype as', [('name', 'Prototype name', p.data['name'], None)], accept)

    def details(self):
        p = self.need()
        fields = [('notes', 'General notes for the agent', p.data['notes'], 'text'),
                  ('prefix', 'ID prefix for new focuses', p.data['prefix'], None)]
        if not p.data['imported']:
            fields.append(('tree', 'Tree ID', p.data['tree'], None))

        def accept(v):
            if not all(re.fullmatch('[A-Za-z0-9_]+', v[k]) for k in v if k != 'notes'):
                raise ValueError('IDs use letters, digits and _')
            with p.step():
                p.data.update(v)
            self.changed()
        return FormDialog(self, 'Notes and details', fields, accept)

    def update_from_tree(self):
        p = self.need()
        graph = fpm.load_tree(self.root_dir, p.data['path'], p.data['tree'])
        with p.step():
            notes = p.update_from(graph, fpm.disk_localisations(self.root_dir))
        p.known = fpm.focus_ids(self.root_dir)
        self.changed()
        messagebox.showinfo('Update from tree', '\n'.join(notes[:25] + ([f'... and {len(notes) - 25} more'] if len(notes) > 25 else []))
                            or 'Up to date. Nothing conflicts with your plan.', parent=self)

    def export(self):
        p = self.need()
        warnings = []
        if p.data['imported'] and self.stale():
            warnings.append('the tree changed after this plan was made, compare before editing')
        if p.data['path'] in self.docs.changed:
            warnings.append('the Painter had unsaved drafts of this tree at export')
        if p.data['imported'] and self.stale() and not messagebox.askyesno(
                'Tree changed', 'The real tree has changed since the import, so positions may be out of date.\n\n'
                'Update from tree is safer. Export anyway?', parent=self):
            return
        p.known = fpm.focus_ids(self.root_dir)
        self.save()     # the check tool reads the saved prototype
        references = fpm.reference_finder(self.root_dir, p.data['path'])
        path = p.write_export(self.store, references=references, source_note='; '.join(warnings))
        points = p.problems(references)[1]
        self.copy_prompt()
        messagebox.showinfo('Exported', f'{path}\n\nA prompt with this path is on the clipboard.' + (
            f'\n\n{len(points)} open points are listed in the file:\n' + '\n'.join(points[:12]) if points else ''), parent=self)

    def copy_prompt(self):
        p = self.need()
        path = self.store / 'exports' / (p.data['name'] + '.md')
        if not path.is_file():
            raise ValueError('Export the prototype first')
        try:
            shown = path.relative_to(self.root_dir).as_posix()
        except ValueError:
            shown = str(path)
        self.clipboard_clear()
        self.clipboard_append(f'Implement the focus tree plan in "{shown}". Follow its instructions exactly and ask me about its open points first.')
        self.status('Prompt copied')

    # ---- history ----
    def changed(self):
        self.sel.intersection_update(self.p.focuses)
        self.find.configure(values=[Choice(k, f'{plain(f["title"])} ({f["id"]})') for k, f in self.p.focuses.items()])
        self.draw()

    def undo(self):
        self.need().undo()
        self.changed()

    def redo(self):
        self.need().redo()
        self.changed()

    def edit_step(self, fn, *args, **kwargs):
        with self.p.step():
            result = fn(*args, **kwargs)
        self.changed()
        return result

    # ---- view ----
    @property
    def cell(self):
        return (GAME_COLUMN, GAME_ROW) if self.compact else (COLUMN, ROW)

    def toggle_compact(self):
        self.finish()
        cx, cy = self.center()
        self.compact = self.compact_var.get()
        if self.p:
            self.center_on(cx, cy)
            self.draw()

    def center(self):
        w, h = self.cell
        return (self.c.canvasx(self.c.winfo_width() / 2) / (w * self.zoom), self.c.canvasy(self.c.winfo_height() / 2) / (h * self.zoom))

    def center_on(self, x, y):
        w, h = self.cell
        self.origin(x * w * self.zoom - self.c.winfo_width() / 2, y * h * self.zoom - self.c.winfo_height() / 2)

    def origin(self, x, y):
        self.c.configure(scrollregion=(-200000, -200000, 200000, 200000))
        self.c.xview_moveto((x + 200000) / 400000)
        self.c.yview_moveto((y + 200000) / 400000)

    def scale(self, z, x=None, y=None):
        if not self.p:
            return
        self.finish()
        if x is None:
            x, y = self.c.winfo_width() / 2, self.c.winfo_height() / 2
        old, self.zoom = self.zoom, max(.05, min(2, z))
        self.origin(self.c.canvasx(x) * self.zoom / old - x, self.c.canvasy(y) * self.zoom / old - y)
        self.draw()

    def fit(self):
        if not self.p:
            return
        self.finish()
        spots = [(f['x'], f['y']) for f in self.p.focuses.values()] or [(0, 0)]
        xs, ys = zip(*spots)
        w, h = self.cell
        self.zoom = max(.05, min(1, self.c.winfo_width() / ((max(xs) - min(xs) + 3) * w), self.c.winfo_height() / ((max(ys) - min(ys) + 1.3) * h)))
        self.center_on((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2 + (0 if self.compact else .22))
        self.draw()

    def locate(self, k):
        self.need()
        if k not in self.p.focuses:
            raise ValueError('Choose a focus first')
        self.sel, self.zoom = {k}, 1
        self.layer.set('')
        self.center_on(self.p.focuses[k]['x'], self.p.focuses[k]['y'] + (0 if self.compact else .22))
        self.draw()

    def characters(self, size):
        """Average character width of the card font."""
        if size not in self._fonts:
            sample = 'the quick brown fox jumps over the lazy dog ETAOIN 0123'
            self._fonts[size] = tkfont.Font(root=self, family='Segoe UI', size=-size).measure(sample) / len(sample)
        return self._fonts[size]

    def clip(self, text, width, lines, size):
        """Wrap to the card and cut with an ellipsis. Clicking the card shows everything."""
        per_line = max(4, int(width / self.characters(size)))
        out = [part for line in plain(text).splitlines() for part in (textwrap.wrap(line, per_line) or [''])]
        return '\n'.join(out[:lines - 1] + [out[lines - 1][:per_line - 1] + '…'] if len(out) > lines else out)

    def image(self, icon, size=None):
        rows = self.cs.sprites().get(icon)      # many mod icons have no GFX_ prefix, which cs.image needs
        try:
            return self.cs.image(rows[0]['texture'] if rows else icon, size) if icon else None
        except (OSError, ValueError):
            return None

    def photo(self, icon):
        key = icon, self.zoom
        if key not in self.images:
            if len(self.images) > 1500:
                self.images = {k: v for k, v in self.images.items() if k[1] == self.zoom}
            image = self.image(icon)
            if image:
                fit = min(1, ICON_HEIGHT / image.height, COLUMN * 1.3 / image.width) * self.zoom
                image = image.resize((max(1, int(image.width * fit)), max(1, int(image.height * fit))), Image.Resampling.LANCZOS)
            self.images[key] = ImageTk.PhotoImage(image, master=self) if image else None
        return self.images[key]

    def visible(self, k):
        layer, base = self.layer.get(), self.p.focuses[k]['base']
        return not layer or not base or not base['branch'] or base['branch'] == layer

    def draw(self):
        self.drag = None
        c = self.c
        if self.editor:
            return              # redrawn when the editor closes
        c.delete('all')
        if not self.p:
            c.create_text(c.canvasx(c.winfo_width() / 2), c.canvasy(c.winfo_height() / 2), fill='#c4d0d0', justify='center',
                          font=('Segoe UI', 14), text='Choose an existing tree or a saved prototype above and press Open.\n'
                                                      'Use New prototype for a blank tree.')
            self.status()
            return
        z, (w, h) = self.zoom, self.cell
        for i in range(int(c.canvasx(0) // (w * z)) - 20, int(c.canvasx(c.winfo_width()) // (w * z)) + 21):
            c.create_line(i * w * z, c.canvasy(0) - 2000, i * w * z, c.canvasy(0) + 4000, fill='#1f2c2f')
        for i in range(int(c.canvasy(0) // (h * z)) - 6, int(c.canvasy(c.winfo_height()) // (h * z)) + 7):
            c.create_line(c.canvasx(0) - 2000, i * h * z, c.canvasx(0) + 5000, i * h * z, fill='#1f2c2f')
        focuses = self.p.focuses
        self.points = {k: (f['x'] * w * z, f['y'] * h * z) for k, f in focuses.items() if self.visible(k)}
        self.cells = {(focuses[k]['x'], focuses[k]['y']) for k in self.points}
        for k in self.points:
            self.draw_links(k)
        for k in sorted(self.points, key=lambda k: k in self.sel):
            self.draw_focus(k)
        self.status()

    def edges(self):
        """Offsets from the icon centre to the top and bottom of a focus."""
        return (-50, 60) if self.compact else (-ICON_HEIGHT / 2, ICON_HEIGHT / 2 + CARD_HEIGHT)

    def draw_links(self, k):
        c, z, f = self.c, self.zoom, self.p.focuses[k]
        x, y = self.points[k]
        top, bottom = (e * z for e in self.edges())
        for kind, parents in [('all', f['all'])] + [('any', g) for g in f['any']]:
            for p in parents:
                if p not in self.points:
                    continue
                a, b = self.points[p]
                live = self.p.live(p) and self.p.live(k)
                start, end = (b + bottom, y + top) if y > b else (b, y)
                mid = (start + end) / 2 if kind == 'all' else (start + end) / 2 + 9 * z
                c.create_line(a, start, a, mid, x, mid, x, end, fill=LINES[kind] if live else '#4b3a3a',
                              width=3 if self.sel.intersection((k, p)) else 2 if live else 1, dash=(6, 4) if kind == 'any' else (),
                              arrow='last', arrowshape=(8 * z + 2, 10 * z + 2, 4 * z + 1))
        for e in f['exclusive']:
            if e in self.points and (k < e or k not in self.p.focuses[e]['exclusive']):
                a, b = self.points[e]
                c.create_line(a, b, x, y, fill=LINES['exclusive'] if self.p.live(e) and self.p.live(k) else '#4b3a3a',
                              width=3 if self.sel.intersection((k, e)) else 2, arrow='both')

    def card_width(self, k):
        f = self.p.focuses[k]
        crowded = any((f['x'] + d, f['y']) in self.cells for d in (-1, 1))
        return self.cell[0] * (1 if crowded else 2) - 14

    def draw_focus(self, k):
        c, z, f = self.c, self.zoom, self.p.focuses[k]
        x, y = self.points[k]
        state = self.p.state(k)
        node, icon, card = 'node:' + k, ('node:' + k, 'part:icon'), ('node:' + k, 'part:card')
        target = self.picking and k in self.picking[2]
        outline = TARGET if target else '#ffffff' if k in self.sel else COLORS[state]
        width = 4 if target or k in self.sel else 1 if state == 'same' else 3
        half = self.card_width(k) / 2 * z
        top, bottom = (e * z for e in self.edges())
        dark = '#253034' if state == 'removed' else CARD
        c.create_rectangle(x - min(half, 68 * z), y + top, x + min(half, 68 * z), y + ICON_HEIGHT / 2 * z, fill=dark, outline=outline, width=width, tags=icon)
        if z > .14:
            if photo := self.photo(f['icon']):
                c.create_image(x, y - (6 * z if self.compact else 0), image=photo, tags=icon)
            else:
                c.create_text(x, y, text='?' if f['icon'] else 'Click for icon' if z > .5 else '+', fill='orange', tags=icon)
        size = max(5, int(12 * z))
        if self.compact:
            c.create_rectangle(x - half, y + 32 * z, x + half, y + bottom, fill=dark, outline=outline, width=width, tags=card)
            if z > .3:
                c.create_text(x, y + 46 * z, text=self.clip(f['title'] or f['id'], 2 * half - 6, 2, size), fill='white', font=('Segoe UI', -size),
                              justify='center', tags=card)
        else:
            c.create_rectangle(x - half, y + ICON_HEIGHT / 2 * z, x + half, y + bottom, fill=dark, outline=outline, width=width, tags=card)
            if z > .3:
                self.draw_card(x - half + 7 * z, y + (ICON_HEIGHT / 2 + 5) * z, 2 * half - 14 * z, f, size, card)
        if state == 'removed':
            for a, b in ((top, bottom), (bottom, top)):
                c.create_line(x - half, y + a, x + half, y + b, fill=COLORS['removed'], width=3, tags=(node, 'part:card'))

    def draw_card(self, x, y, width, f, size, tags):
        z = self.zoom

        def line(text, at, lines, color, weight='normal'):
            self.c.create_text(x, y + at * z, text=self.clip(text, width, lines, size), anchor='nw', fill=color,
                               font=('Segoe UI', -size, weight), tags=tags)
        line(f['title'] or f['id'], 0, 1, '#ffffff', 'bold')
        line(f['desc'] or 'No description', 18, 2, '#c4d0d0' if f['desc'] else '#7d8c8f')
        line(f['days'] + ' days', 52, 1, '#a9d6ff')
        note = f'Art: {f["icon_note"]}\n' if f['icon_note'] else ''
        line(note + (f['effects'] or 'Click to describe the effects'), 70, 6,
             '#7d8c8f' if f['effects'] in ('', UNCHANGED) and not note else '#f3e6c0')

    # ---- in-place editor ----
    def begin_edit(self, k):
        self.finish()
        self.sel = {k}
        self.draw()
        x, y = self.points[k]
        self.editor = CardEditor(self.c, self, k)
        y += ICON_HEIGHT / 2 * self.zoom
        self.make_room(x, y)            # before placing it: panning a placed window leaves ghosts
        self.editor_item = self.c.create_window(x, y, window=self.editor, anchor='n')
        self.editor.widgets['effects' if self.p.focuses[k]['title'] else 'title'].focus_set()

    def make_room(self, x, y):
        """Pan so the whole text box is inside the window. Its top wins when it cannot fit."""
        c = self.c
        self.editor.update_idletasks()
        w, h = self.editor.winfo_reqwidth(), self.editor.winfo_reqheight()

        def shift(low, size, view, extent):
            return min(low - 8, max(view, low + size + 8 - extent))
        self.origin(shift(x - w / 2, w, c.canvasx(0), c.winfo_width()), shift(y, h, c.canvasy(0), c.winfo_height()))

    def close_editor(self):
        editor, self.editor = self.editor, None
        if editor:
            self.c.delete(self.editor_item)
            editor.destroy()

    def finish(self, keep=True):
        """Close the open text box. Text is kept unless Escape was pressed."""
        editor = self.editor
        if not editor:
            return
        fields = editor.changed() if keep else {}
        k = editor.k
        problem = ''
        if 'id' in fields:
            try:
                self.p.check_id(fields['id'], k)
            except ValueError as exc:
                problem = str(exc)
                del fields['id']        # keep everything else that was typed
        self.close_editor()
        with self.p.step():
            self.p.edit(k, **fields)
        self.changed()
        self.c.focus_set()
        if problem:
            messagebox.showerror('Focus ID', problem + '\n\nThe old ID was kept.', parent=self)

    # ---- mouse ----
    def at(self, event):
        """(focus key, 'icon' or 'card') under the pointer."""
        x, y = self.c.canvasx(event.x), self.c.canvasy(event.y)
        for item in reversed(self.c.find_overlapping(x, y, x, y)):
            tags = self.c.gettags(item)
            k = next((t[5:] for t in tags if t.startswith('node:')), None)
            if k:
                return k, 'icon' if 'part:icon' in tags else 'card'
        return None, None

    def cell_at(self, event):
        w, h = self.cell
        return round(self.c.canvasx(event.x) / (w * self.zoom)), round(self.c.canvasy(event.y) / (h * self.zoom))

    def press(self, event):
        self.c.focus_set()
        if not self.p:
            return
        self.finish()
        k, part = self.at(event)
        if self.picking:
            self.pick(k)
            return
        if event.state & 4 and k:
            self.sel.symmetric_difference_update({k})
        elif k not in self.sel:
            self.sel = {k} if k else set()
        if event.state & 1 and k:
            self.sel = self.p.children(self.sel)
        self.draw()
        self.rubber = not k
        self.drag = (event.x, event.y, 0, 0, k, None if event.state & 5 else part)

    def motion(self, event):
        if not self.drag:
            return
        x, y, a, b, k, part = self.drag
        if self.rubber:
            self.c.delete('rubber')
            self.c.create_rectangle(self.c.canvasx(x), self.c.canvasy(y), self.c.canvasx(event.x), self.c.canvasy(event.y), outline='gold', tags='rubber')
            return
        w, h = self.cell
        dx, dy = round((event.x - x) / (w * self.zoom)), round((event.y - y) / (h * self.zoom))
        for s in self.sel:
            self.c.move('node:' + s, (dx - a) * w * self.zoom, (dy - b) * h * self.zoom)
        if abs(event.x - x) + abs(event.y - y) > 6:
            part = None             # a drag, not a click
        self.drag = x, y, dx, dy, k, part

    def release(self, event):
        if not self.drag:
            return
        x, y, dx, dy, k, part = self.drag
        self.drag = None
        if self.rubber:
            left, right = sorted((self.c.canvasx(x), self.c.canvasx(event.x)))
            top, bottom = sorted((self.c.canvasy(y), self.c.canvasy(event.y)))
            self.sel = {s for s, (a, b) in self.points.items() if left <= a <= right and top <= b <= bottom}
            self.draw()
        elif dx or dy:
            self.run(lambda: self.edit_step(self.p.move, self.sel, dx, dy))
            taken = {(f['x'], f['y']) for s, f in self.p.focuses.items() if s not in self.sel and s in self.points}
            if taken.intersection((self.p.focuses[s]['x'], self.p.focuses[s]['y']) for s in self.sel):
                self.status('Overlap: two focuses share a cell. Undo or drag one away.')
        elif part == 'icon':
            self.after_idle(self.choose_icon, k)
        elif part == 'card':
            self.after_idle(self.begin_edit, k)

    def double(self, event):
        if self.p and not self.picking and not self.editor and not self.at(event)[0]:
            self.add(*self.cell_at(event))

    # ---- commands ----
    def add(self, x, y, parent=None, like=None):
        self.need()
        k = self.edit_step(self.p.add, x, y, parent, like)
        self.begin_edit(k)
        return k

    def add_center(self):
        self.need()
        x, y = self.center()
        self.add(*self.p.free_cell(round(x), round(y)))

    def add_child(self, k):
        f = self.p.focuses[k]
        return self.add(*self.p.free_cell(f['x'], f['y'] + 1), parent=k)

    def duplicate(self, k):
        f = self.p.focuses[k]
        return self.add(*self.p.free_cell(f['x'] + 2, f['y']), like=k)

    def toggle_removed(self, keys):
        if not keys:
            return
        self.finish()
        keys = list(keys)
        if all(self.p.focuses[k]['removed'] for k in keys):
            def restore():
                for k in keys:
                    self.p.focuses[k]['removed'] = False
            self.edit_step(restore)
        else:
            self.edit_step(self.p.remove, keys)

    def choose_icon(self, k):
        f = self.p.focuses[k]

        def done(icon, note):
            self.edit_step(self.p.edit, k, icon=icon, icon_note=note)
        return FocusIconDialog(self, self.image, self.icon_catalog(), f['icon'], f['icon_note'], done)

    def icon_catalog(self):
        """{sprite: 'Mod' or 'Vanilla'}. Vanilla is read with a regex, a full parse is slow."""
        if self.textures is None:
            out = {}
            game = self.cs.game_root / 'interface'
            pattern = re.compile(r'name\s*=\s*"?(GFX_(?:goal|focus)_[^"\s]+)', re.I)
            for path in sorted(game.glob('*.gfx')) if game.is_dir() else ():
                text = re.sub('#.*', '', read_text(path))
                out.update((name, 'Vanilla') for name in pattern.findall(text))
            for name, rows in self.cs.sprites().items():
                if 'goal' in rows[0]['texture'].lower() or 'focus' in rows[0]['path'].lower():
                    out[name] = 'Mod'
            self.textures = {k: v for k, v in out.items() if not k.lower().endswith(('_shine', '_button'))}
        return self.textures

    # ---- links ----
    def begin_pick(self, kind, k, adding):
        self.finish()
        p = self.p
        targets = {o for o in self.points if not p.blocked(kind, k, o)} if adding else p.linked(kind, k)
        self.picking = kind, k, targets, adding
        self.sel = {k}
        name = plain(p.focuses[k]['title']) or p.id(k)
        text = f'Click the {KINDS[kind]} to {"add to" if adding else "remove from"} "{name}". Escape cancels.'
        self.banner.configure(text=text)
        self.banner.pack(fill='x', before=self.c)
        self.c.focus_set()          # for Escape
        self.draw()

    def pick(self, other):
        kind, k, targets, adding = self.picking
        if other is None:
            return
        if other not in targets:
            self.status(self.p.blocked(kind, k, other) if adding else 'Not linked that way')
            return
        self.cancel()
        self.edit_step(self.p.link if adding else self.p.unlink, kind, k, other)

    def cancel(self):
        self.picking = self.drag = None
        self.banner.pack_forget()
        self.finish(False)
        self.draw()

    def menu_items(self, k):
        """[(label, command, enabled)] for a focus. None is a separator."""
        p, f, items = self.p, self.p.focuses[k], []
        removed = f['removed']
        for kind, label in MENU:
            items.append((f'Add {label}', lambda kind=kind: self.begin_pick(kind, k, True), not removed))
            items.append((f'Remove {label}', lambda kind=kind: self.begin_pick(kind, k, False), bool(p.linked(kind, k))))
            items.append(None)
        items += [('Edit text', lambda: self.begin_edit(k), True), ('Change icon', lambda: self.choose_icon(k), True),
                  ('Add child focus', lambda: self.add_child(k), not removed), ('Duplicate', lambda: self.duplicate(k), True), None]
        if f['base'] is not None:
            items.append(('Reset to original', lambda: self.edit_step(p.reset, k), p.state(k) != 'same'))
        items.append(('Restore focus' if removed else 'Remove focus', lambda: self.toggle_removed([k]), True))
        return items

    def context(self, event):
        if not self.p:
            return
        self.finish()
        if self.picking:
            self.cancel()
            return
        k, _ = self.at(event)
        if k:
            self.sel = {k}
            self.draw()
            items = self.menu_items(k)
        else:
            cell = self.cell_at(event)
            items = [('Add focus here', lambda: self.add(*cell), True)]
        menu = tk.Menu(self, tearoff=False)
        for item in items:
            if item is None:
                menu.add_separator()
            else:
                label, fn, enabled = item
                menu.add_command(label=label, command=lambda fn=fn: self.run(fn), state='normal' if enabled else 'disabled')
        menu.tk_popup(event.x_root, event.y_root)
        menu.grab_release()
