"""Generate Batch from Stellaris: choose variants, one finish for all, review, add to pools."""
from collections import OrderedDict
from dataclasses import replace
import hashlib
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser

from PIL import Image, ImageTk

from character_ui import DraftDialog
from model import default_paths
from select_ui import Choice, ChoiceBox, normalized
from small_portrait import generate_small_portrait
from stellaris_portraits import Catalogue, PLAIN, Renderer, installed_sources
from stellaris_batch_model import (BATCHES, GENDERS, LOOKS, Look, Variant, add_portraits, default_outfits, finish, pose_frame,
                                   labels, limit, load_looks, pretty, save_look, variants)

THUMB = (78, 105)
PAGE = 40
MANY = 200               # ask before adding more files than this
MOST = 2000              # refuse: a species such as human has tens of thousands of combinations
ART_CACHE = 12           # full-size drawings kept for the preview
SMALL_CACHE = 240        # thumbnail drawings, so a look change only repeats the finish
SMALL = 420
PREVIEWS = Path(tempfile.gettempdir())/'lok_stellaris_previews'   # species pictures; safe to delete
DRAWING = '2'            # raise when the renderer draws differently, so old pictures are not reused
CATALOGUES = {}          # reading a source takes a second, so keep it while the Painter runs
ERRORS = (ValueError, OSError, KeyError)


class TickGrid(ttk.Frame):
    """Paged picture tick boxes. Only the visible page is ever rendered.

    With ``pick`` it has no tick boxes: a search field, and a click chooses."""
    def __init__(self, parent, dialog, picture, changed, focus, pick=False):
        super().__init__(parent, padding=6); self.pick = pick; self.everything = []
        self.dialog, self.picture, self.changed, self.on_focus = dialog, picture, changed, focus
        self.items, self.ticked, self.page, self.cards = [], set(), 0, {}
        bar = ttk.Frame(self); bar.pack(fill='x')
        if pick:
            self.query = tk.StringVar(self); ttk.Label(bar, text='Search:').pack(side='left')
            entry = ttk.Entry(bar, textvariable=self.query, width=28); entry.pack(side='left', padx=4); entry.bind('<KeyRelease>', lambda e: self.search())
        else:
          for text, command in (('All', lambda: self.tick_all(True)), ('None', lambda: self.tick_all(False)), ('Invert', self.invert)):
              ttk.Button(bar, text=text, command=command, width=7).pack(side='left', padx=(0, 4))
        self.info = ttk.Label(bar); self.info.pack(side='left', padx=8)
        self.next = ttk.Button(bar, text='Next page', command=lambda: self.turn(1)); self.next.pack(side='right')
        self.previous = ttk.Button(bar, text='Previous page', command=lambda: self.turn(-1)); self.previous.pack(side='right', padx=4)
        area = ttk.Frame(self); area.pack(fill='both', expand=True, pady=(6, 0))
        self.canvas = tk.Canvas(area, highlightthickness=0, background=ttk.Style().lookup('TFrame', 'background') or 'SystemButtonFace')
        scroll = ttk.Scrollbar(area, command=self.canvas.yview); self.canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y'); self.canvas.pack(side='left', fill='both', expand=True)
        self.inner = ttk.Frame(self.canvas); self.canvas.create_window(0, 0, window=self.inner, anchor='nw')
        self.inner.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>', lambda e: self.arrange()); self.bind('<Map>', lambda e: self.show())
        self.columns = 0
        self.wheel(self.canvas)

    def wheel(self, widget): widget.bind('<MouseWheel>', lambda e: self.canvas.yview_scroll(-1 if e.delta > 0 else 1, 'units'))

    def set_items(self, items, ticked):
        self.items = list(items); keys = {k for k, _ in self.items}; self.ticked = set(ticked) & keys
        self.page = min(self.page, max(0, (len(self.items)-1)//PAGE)); self.show()

    def search(self):
        wanted = normalized(self.query.get()); self.page = 0
        self.set_items([i for i in self.everything if wanted in normalized(i[1])], ())

    def show(self):
        self.dialog.cancel_jobs(self)
        for card in self.cards.values(): card[0].destroy()
        self.cards = {}; self.columns = 0
        pages = max(1, (len(self.items)+PAGE-1)//PAGE)
        self.previous.state(['!disabled' if self.page else 'disabled']); self.next.state(['!disabled' if self.page+1 < pages else 'disabled'])
        self.count()
        if not self.winfo_ismapped(): return
        for key, label in self.items[self.page*PAGE:(self.page+1)*PAGE]:
            frame = ttk.Frame(self.inner, padding=3); variable = tk.BooleanVar(self, key in self.ticked)
            image = tk.Label(frame, image=self.dialog.blank, cursor='hand2'); image.pack()
            text = label if len(label) < 26 else '…'+label[-24:]
            box = ttk.Label(frame, text=text) if self.pick else ttk.Checkbutton(frame, text=text, variable=variable, command=lambda k=key, v=variable: self.toggle(k, v.get()))
            box.pack(anchor='w')
            image.bind('<Button-1>', lambda e, k=key: self.on_focus(k))
            for widget in (frame, image, box): self.wheel(widget)
            self.cards[key] = [frame, image, variable, None]
            self.dialog.add_job(self, lambda k=key: self.paint(k))
        self.update_idletasks()          # new cards report a width of 1 until Tk has measured them
        self.arrange(); self.canvas.yview_moveto(0)

    def paint(self, key):
        card = self.cards.get(key)
        if card is None: return
        picture = self.picture(key)
        if picture is None: return
        card[3] = ImageTk.PhotoImage(picture if picture.size == THUMB else picture.resize(THUMB), master=self); card[1].configure(image=card[3])

    def repaint(self):
        """Redraw the visible page in place, keeping the scroll position."""
        self.dialog.cancel_jobs(self)
        for key in self.cards: self.dialog.add_job(self, lambda k=key: self.paint(k))

    def arrange(self):
        widest = max([c[0].winfo_reqwidth() for c in self.cards.values()] or [THUMB[0]]); columns = max(1, self.canvas.winfo_width()//(widest+6))
        if columns == self.columns: return
        self.columns = columns
        for index, card in enumerate(self.cards.values()): card[0].grid(row=index//columns, column=index % columns, sticky='nw')

    def count(self):
        pages = max(1, (len(self.items)+PAGE-1)//PAGE)
        self.info.configure(text=(f'{len(self.items)} species. Click one to use it.' if self.pick else f'{len(self.ticked)} of {len(self.items)} ticked')+(f'   Page {self.page+1} of {pages}' if pages > 1 else ''))

    def toggle(self, key, on):
        (self.ticked.add if on else self.ticked.discard)(key); self.count(); self.changed()

    def _set(self, ticked):
        self.ticked = ticked
        for key, card in self.cards.items(): card[2].set(key in ticked)
        self.count(); self.changed()

    def tick_all(self, on): self._set({k for k, _ in self.items} if on else set())
    def invert(self): self._set({k for k, _ in self.items}-self.ticked)
    def turn(self, step): self.page += step; self.show()


class TickList(ttk.Frame):
    """Searchable names with tick marks, for long lists such as species."""
    def __init__(self, parent, title, changed, height=12):
        super().__init__(parent); self.changed = changed; self.items = []; self.ticked = set()
        self.query = tk.StringVar(self)
        ttk.Label(self, text=title, font=('Segoe UI', 10, 'bold')).pack(anchor='w')
        entry = ttk.Entry(self, textvariable=self.query); entry.pack(fill='x', pady=3); entry.bind('<KeyRelease>', lambda e: self.refresh())
        area = ttk.Frame(self); area.pack(fill='both', expand=True)
        self.tree = ttk.Treeview(area, show='tree', height=height, selectmode='browse'); scroll = ttk.Scrollbar(area, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set); scroll.pack(side='right', fill='y'); self.tree.pack(fill='both', expand=True)
        self.tree.bind('<ButtonRelease-1>', lambda e: self.toggle(self.tree.identify_row(e.y)))
        self.tree.bind('<space>', lambda e: self.toggle(self.tree.focus()))
        self.info = ttk.Label(self); self.info.pack(anchor='w')

    def set_items(self, items, ticked): self.items = list(items); self.ticked = set(ticked); self.refresh()

    def refresh(self):
        wanted = normalized(self.query.get()); self.tree.delete(*self.tree.get_children())
        # Ticked rows first, so a search never hides what is already chosen without a trace.
        for key, label in sorted(self.items, key=lambda i: i[0] not in self.ticked):
            if key in self.ticked or wanted in normalized(label): self.tree.insert('', 'end', iid=key, text=self.mark(key)+label)
        self.info.configure(text=f'{len(self.ticked)} ticked')

    def mark(self, key): return '☑  ' if key in self.ticked else '☐  '

    def toggle(self, key):
        if not key: return
        self.ticked.symmetric_difference_update({key}); label = dict(self.items)[key]
        self.tree.item(key, text=self.mark(key)+label); self.info.configure(text=f'{len(self.ticked)} ticked'); self.changed()


class StellarisBatchDialog(DraftDialog):
    SLIDERS = (('zoom', 'Zoom', .3, 4), ('x', 'Move right', -100, 100), ('y', 'Move down', -100, 100),
               ('outline', 'Outline width', 0, 5), ('shadow', 'Shadow strength', 0, 1), ('shadow_blur', 'Shadow size', 0, 30),
               ('shadow_x', 'Shadow right', -20, 20), ('shadow_y', 'Shadow down', -20, 20))
    CROP = ('zoom', 'x', 'y', 'mirror')

    def __init__(self, parent, app, key='', stellaris=None, documents=None, looks=LOOKS):
        super().__init__(parent, app.character_store, 'Generate Batch from Stellaris')
        self.app, self.groups, self.looks = app, app.character_store.generic_portraits, looks
        self.stellaris = Path(stellaris or default_paths()['stellaris']); self.documents = documents or Path.home()/'Documents/Paradox Interactive/Stellaris'
        self.jobs, self.art, self.small_art, self.overrides = [], OrderedDict(), OrderedDict(), {}; self.thumbs_id = None; self.pose_seed = 0
        self.catalogue = self.renderer = self.current = None; self.items = []; self.after_id = None; self.preview_id = None; self.loading = False; self.outfits = {}; self.applying = False
        self.geometry('1320x860'); self.minsize(1080, 720)
        self.blank = tk.PhotoImage(master=self, width=THUMB[0], height=THUMB[1])
        self.status = tk.StringVar(self); self._build(key)
        self.bind('<Destroy>', self._destroyed, add='+')
        sources = installed_sources(self.stellaris, self.documents)
        if not sources: self.status.set('Stellaris was not found. Use Find Stellaris folder.')
        self.set_sources(sources)

    # --- layout ---------------------------------------------------------------
    def _build(self, key):
        top = ttk.Frame(self, padding=(10, 10, 10, 4)); top.pack(fill='x')
        ttk.Label(top, text='Portraits from:').pack(side='left')
        self.source = tk.StringVar(self); self.source_box = ChoiceBox(top, textvariable=self.source, width=38); self.source_box.pack(side='left', padx=6)
        self.source_box.bind('<<ComboboxSelected>>', lambda e: self.load_source())
        ttk.Label(top, text='Stellaris species:').pack(side='left', padx=(12, 0))
        self.species = tk.StringVar(self); self.species_box = ChoiceBox(top, textvariable=self.species, width=34); self.species_box.pack(side='left', padx=6)
        self.species_box.bind('<<ComboboxSelected>>', lambda e: self.load_species())
        ttk.Button(top, text='Find Stellaris folder', command=self.find_stellaris).pack(side='right')
        self.notice = ttk.Label(self, foreground='#9a5b00', padding=(10, 0)); self.notice.pack(fill='x')

        foot = ttk.Frame(self, padding=10); foot.pack(side='bottom', fill='x')
        self.add_button = ttk.Button(foot, text='Add to portrait pools', command=self.apply); self.add_button.pack(side='right')
        ttk.Button(foot, text='Cancel', command=self.cancel).pack(side='right', padx=6)
        self.progress = ttk.Progressbar(foot, length=160); self.progress.pack(side='right', padx=6)
        ttk.Label(foot, textvariable=self.status, wraplength=760).pack(side='left')

        right = ttk.Frame(self, padding=(4, 4, 10, 4)); right.pack(side='right', fill='y'); self._look_panel(right)
        self.tabs = ttk.Notebook(self); self.tabs.pack(side='left', fill='both', expand=True, padx=(10, 4), pady=4)
        self.browser = TickGrid(self.tabs, self, self.species_picture, lambda: None, self.pick_species, pick=True); self.tabs.add(self.browser, text='Stellaris species')
        page = ttk.Frame(self.tabs, padding=8); self.batch_page = page; self.tabs.add(page, text='Species and batches')
        side = ttk.Frame(page); side.pack(side='right', fill='y', padx=(12, 0))
        ttk.Label(side, text='Generate', font=('Segoe UI', 10, 'bold')).pack(anchor='w')
        self.batches = {}
        for batch in BATCHES.values():
            self.batches[batch.key] = tk.BooleanVar(self, batch.key == 'military')
            ttk.Checkbutton(side, text=batch.label, variable=self.batches[batch.key], command=self.batches_changed).pack(anchor='w')
        ttk.Label(side, text='For', font=('Segoe UI', 10, 'bold')).pack(anchor='w', pady=(12, 0))
        self.genders = {g: tk.BooleanVar(self, True) for g in GENDERS}
        for gender, variable in self.genders.items(): ttk.Checkbutton(side, text=gender.title(), variable=variable, command=self.changed).pack(anchor='w')
        ttk.Label(side, text='Portraits', font=('Segoe UI', 10, 'bold')).pack(anchor='w', pady=(12, 0))
        self.replace_all = tk.BooleanVar(self, False)
        ttk.Checkbutton(side, text='Replace all current portraits', variable=self.replace_all).pack(anchor='w')
        ttk.Label(side, text='Placeholders are always replaced. Other portraits stay unless this is ticked.', wraplength=230).pack(anchor='w')
        row = ttk.Frame(side); row.pack(anchor='w', pady=(10, 0)); ttk.Label(row, text='At most').pack(side='left')
        self.most = tk.StringVar(self, '0'); spin = ttk.Spinbox(row, from_=0, to=999, width=5, textvariable=self.most, command=self.changed); spin.pack(side='left', padx=4)
        spin.bind('<KeyRelease>', lambda e: self.changed()); ttk.Label(row, text='per batch and gender').pack(side='left')
        ttk.Label(side, text='0 makes every combination. Otherwise a varied selection is picked.', wraplength=230).pack(anchor='w')
        ttk.Button(side, text='Pick another selection', command=self.reshuffle).pack(anchor='w', pady=4); self.seed = 0
        self.targets = TickList(page, 'Legacy of Kattail species', self.changed, 24); self.targets.pack(side='left', fill='both', expand=True)
        self.targets.set_items([(k, f'{g.name} ({k})') for k, g in self.groups.groups().items()], {key} if key else ())

        self.grids = {}
        for name, title in (('faces', 'Portraits'), ('colours', 'Colours')): self._grid(name, title, self.tabs)
        page = ttk.Frame(self.tabs); self.clothes_page = page; self.tabs.add(page, text='Clothes')
        bar = ttk.Frame(page, padding=(6, 6, 6, 0)); bar.pack(fill='x'); ttk.Label(bar, text='Outfits for:').pack(side='left')
        self.outfit_batch = tk.StringVar(self); self.outfit_box = ChoiceBox(bar, textvariable=self.outfit_batch, width=18); self.outfit_box.pack(side='left', padx=6)
        self.outfit_box.bind('<<ComboboxSelected>>', lambda e: self.show_outfits())
        self._grid('clothes', None, page).pack(fill='both', expand=True)
        for name, title in (('hair', 'Hair'), ('stages', 'Upgrades')): self._grid(name, title, self.tabs)
        self.review = TickGrid(self.tabs, self, self.review_picture, self.update_count, self.focus_variant); self.tabs.add(self.review, text='Review')
        self.tabs.bind('<<NotebookTabChanged>>', lambda e: self.refresh_visible())

    def _grid(self, name, title, parent):
        grid = self.grids[name] = TickGrid(parent, self, lambda k, n=name: self.option_picture(n, k), lambda n=name: self.option_changed(n), lambda k, n=name: self.focus_option(n, k))
        if title: self.tabs.add(grid, text=title)
        return grid

    def _look_panel(self, parent):
        ttk.Label(parent, text='Look for all portraits', font=('Segoe UI', 11, 'bold')).pack(anchor='w')
        shown = ttk.Frame(parent); shown.pack(pady=6)
        self.large = ttk.Label(shown); self.large.pack(side='left'); self.small = ttk.Label(shown); self.small.pack(side='left', padx=10)
        nav = ttk.Frame(parent); nav.pack(fill='x')
        ttk.Button(nav, text='◀', width=3, command=lambda: self.step(-1)).pack(side='left')
        ttk.Button(nav, text='▶', width=3, command=lambda: self.step(1)).pack(side='left', padx=4)
        self.shown_name = ttk.Label(nav, wraplength=250); self.shown_name.pack(side='left', padx=4)
        self.values = {}; self.numbers = {}; look = Look()
        for name, text, low, high in self.SLIDERS:
            row = ttk.Frame(parent); row.pack(fill='x', pady=1); ttk.Label(row, text=text, width=15).pack(side='left')
            variable = self.values[name] = tk.DoubleVar(self, getattr(look, name))
            ttk.Scale(row, from_=low, to=high, variable=variable, command=lambda v, n=name: self.look_changed(n)).pack(side='left', fill='x', expand=True)
            self.numbers[name] = ttk.Label(row, width=6, anchor='e'); self.numbers[name].pack(side='left')
        row = ttk.Frame(parent); row.pack(fill='x', pady=1); ttk.Label(row, text='Pose', width=15).pack(side='left')
        self.moment_value = tk.DoubleVar(self, 0); self.frame_scale = ttk.Scale(row, from_=0, to=1, variable=self.moment_value, command=lambda v: self.look_changed('frame'))
        self.frame_scale.pack(side='left', fill='x', expand=True); self.numbers['frame'] = ttk.Label(row, width=6, anchor='e'); self.numbers['frame'].pack(side='left')
        row = ttk.Frame(parent); row.pack(fill='x'); self.random_pose = tk.BooleanVar(self, False)
        ttk.Checkbutton(row, text='Randomize pose', variable=self.random_pose, command=self.pose_changed).pack(side='left')
        self.shuffle_button = ttk.Button(row, text='Shuffle poses', command=self.shuffle_poses); self.shuffle_button.pack(side='left', padx=8); self.shuffle_button.state(['disabled'])
        self.values['mirror'] = tk.BooleanVar(self, False)
        ttk.Checkbutton(parent, text='Mirror', variable=self.values['mirror'], command=lambda: self.look_changed('mirror')).pack(anchor='w')
        self.only_this = tk.BooleanVar(self, False)
        ttk.Checkbutton(parent, text='Zoom, move and mirror only the portrait shown', variable=self.only_this, command=self.sync_crop).pack(anchor='w')
        row = ttk.Frame(parent); row.pack(fill='x', pady=3); ttk.Label(row, text='Outline', width=15).pack(side='left')
        self.values['outline_colour'] = tk.StringVar(self, look.outline_colour); ttk.Button(row, text='Colour', command=lambda: self.pick_colour('outline_colour')).pack(side='left')
        row = ttk.Frame(parent); row.pack(fill='x', pady=3); ttk.Label(row, text='Background', width=15).pack(side='left')
        self.values['background'] = tk.StringVar(self, look.background)
        self.background_box = ChoiceBox(row, textvariable=self.values['background'], width=22, values=[Choice('kattail', 'Legacy of Kattail beige'), Choice('colour', 'One colour'), Choice('image', 'My image'), Choice('transparent', 'None')])
        self.background_box.pack(side='left'); self.background_box.bind('<<ComboboxSelected>>', lambda e: self.pick_background())
        self.values['background_colour'] = tk.StringVar(self, look.background_colour); self.values['background_image'] = tk.StringVar(self, '')
        self.values['role_background'] = tk.BooleanVar(self, look.role_background)
        ttk.Checkbutton(parent, text='Scientists and spies get their own background', variable=self.values['role_background'], command=self.look_changed).pack(anchor='w')
        row = ttk.Frame(parent); row.pack(fill='x', pady=(8, 0)); ttk.Label(row, text='Saved look', width=15).pack(side='left')
        self.look_name = tk.StringVar(self); self.look_box = ttk.Combobox(row, textvariable=self.look_name, width=18, values=sorted(load_looks(self.looks))); self.look_box.pack(side='left')
        self.look_box.bind('<<ComboboxSelected>>', lambda e: self.use_look())
        row = ttk.Frame(parent); row.pack(fill='x', pady=3)
        ttk.Button(row, text='Save look', command=self.store_look).pack(side='left'); ttk.Button(row, text='Reset look', command=lambda: self.set_look(Look())).pack(side='left', padx=4)
        self.show_numbers()

    # --- background work: one short job per idle turn keeps the window usable -------
    def add_job(self, owner, job):
        self.jobs.append((owner, job))
        if self.after_id is None: self.after_id = self.after(1, self.pump)

    def cancel_jobs(self, owner): self.jobs = [j for j in self.jobs if j[0] is not owner]

    def pump(self):
        self.after_id = None
        if self.jobs:
            _, job = self.jobs.pop(0)
            try: job()
            except ERRORS as exc: self.status.set('Could not draw a portrait: '+str(exc))
        if self.jobs and self.after_id is None: self.after_id = self.after(1, self.pump)

    def _destroyed(self, event):
        if event.widget is self:
            self.jobs = []
            for ident in (self.after_id, self.preview_id, self.thumbs_id):
                if ident is not None: self.after_cancel(ident)
            self.after_id = self.preview_id = self.thumbs_id = None

    def fail(self, exc): messagebox.showerror('Generate Batch from Stellaris', str(exc), parent=self)

    # --- source ------------------------------------------------------------------
    def set_sources(self, sources):
        self.sources = {s.key: s for s in sources}
        self.source_box.configure(values=[Choice(s.key, s.name) for s in sources])
        if sources: self.source.set(sources[0].key); self.load_source()

    def find_stellaris(self):
        folder = filedialog.askdirectory(parent=self, title='Choose the Stellaris game folder', mustexist=True)
        if not folder: return
        sources = installed_sources(folder, self.documents)
        if not sources: self.fail(ValueError('That folder has no Stellaris portraits')); return
        self.stellaris = Path(folder); CATALOGUES.clear(); self.set_sources(sources)

    def load_source(self):
        self.source_box.commit(); source = self.sources.get(self.source.get())
        if source is None: return
        self.configure(cursor='watch'); self.update_idletasks()
        try:
            known = str(self.stellaris), str(source.root)
            if known not in CATALOGUES: CATALOGUES[known] = Catalogue(source, self.stellaris)
        except ERRORS as exc: self.fail(exc); return
        finally: self.configure(cursor='')
        self.catalogue = CATALOGUES[known]; self.renderer = Renderer(self.catalogue); self.art.clear(); self.small_art.clear(); self.overrides.clear()
        self.notice.configure(text='' if source.key == 'base' else 'Mod art: record its author and permission in CREDITS.txt before you use it'+(f' (Workshop {source.workshop}).' if source.workshop else '.'))
        names = list(self.catalogue.groups); self.small_renderer = Renderer(self.catalogue, SMALL)
        self.browser.everything = [(n, n.replace('_', ' ')) for n in names]; self.browser.query.set(''); self.browser.search()
        self.species_box.configure(values=[Choice(n, n.replace('_', ' ')) for n in names])
        if names: self.species.set(names[0]); self.load_species()
        else: self.status.set('This source has no usable portraits.')

    def species_picture(self, name):
        """Picker pictures keep the standard look, so they can be reused next time."""
        portrait = self.catalogue.portraits[self.catalogue.groups[name][0]]; outfit = (default_outfits(portrait.clothes, 'military') or [''])[0]
        parts = [DRAWING, str(self.catalogue.source.root), portrait.key, portrait.entity, outfit, *portrait.hair[:1]]
        for path in (portrait.colours[0], outfit):
            found = self.catalogue.resolve(path) if path else None
            if found: stat = found.stat(); parts += [str(found), str(stat.st_mtime_ns), str(stat.st_size)]
        cached = PREVIEWS/(hashlib.sha1('|'.join(parts).encode()).hexdigest()+'.png')
        try:
            with Image.open(cached) as image: return image.convert('RGBA')
        except OSError: pass
        art = self.small_renderer.render(portrait, portrait.colours[0], outfit, portrait.hair[0] if portrait.hair else '')
        picture = finish(art, self.small_renderer.geometry(portrait.entity).head, Look(), THUMB)
        try: PREVIEWS.mkdir(exist_ok=True); picture.save(cached)
        except OSError: pass          # only a shortcut for next time
        return picture

    def pick_species(self, name): self.species.set(name); self.load_species(); self.tabs.select(self.batch_page)

    def load_species(self):
        self.species_box.commit(); faces = self.catalogue.groups.get(self.species.get()) if self.catalogue else None
        if not faces: return
        self.loading = True; self.current = None; self.overrides.clear(); self.moment_value.set(0)
        names = labels(faces); self.grids['faces'].page = 0; self.grids['faces'].set_items([(f, names[f] if len(faces) > 1 else f) for f in faces], faces)
        self.loading = False; self.load_options()

    def faces(self): return [k for k, _ in self.grids['faces'].items if k in self.grids['faces'].ticked]

    def load_options(self):
        """Colours, clothes, hair and stages of the ticked portraits; keep earlier choices."""
        portraits = [self.catalogue.portraits[f] for f in self.faces()]; self.loading = True
        for name, attribute in (('colours', 'colours'), ('hair', 'hair')):
            found = list(dict.fromkeys(v for p in portraits for v in getattr(p, attribute) if v)); self._fill_options(name, found, labels(found), found)
        stages = list(dict.fromkeys(s for p in portraits for s in p.stages)); names = labels([s.decal for s in stages if s.decal])
        self._fill_options('stages', stages, {s: names.get(s.decal, 'Plain') for s in stages}, [PLAIN])
        self.clothes = OrderedDict()
        for portrait in portraits:
            for path, roles in portrait.clothes.items(): self.clothes.setdefault(path, set()).update(roles)
        self.outfits = {b: {p for p in chosen if p in self.clothes} for b, chosen in self.outfits.items()}
        for batch in BATCHES:
            if not self.outfits.get(batch): self.outfits[batch] = set(default_outfits(self.clothes, batch))
        self.loading = False; self.batches_changed()

    def _fill_options(self, name, found, names, default):
        grid = self.grids[name]; before = {k for k, _ in grid.items}
        # New options start with their default; ones the user already saw keep their tick.
        ticked = {k for k in found if (k in grid.ticked if k in before else k in default)}
        grid.set_items([(k, names[k]) for k in found], ticked or default)

    def active(self): return [b for b, v in self.batches.items() if v.get()]

    def batches_changed(self):
        active = self.active(); self.outfit_box.configure(values=[Choice(b, BATCHES[b].label) for b in active])
        if self.outfit_batch.get() not in active: self.outfit_batch.set(active[0] if active else '')
        self.show_outfits(); self.changed()

    def show_outfits(self):
        self.outfit_box.commit(); batch = self.outfit_batch.get(); names = labels(list(self.clothes)) if self.catalogue else {}
        self.loading = True
        self.grids['clothes'].set_items([(p, names[p]) for p in self.clothes] if batch and self.catalogue else [], self.outfits.get(batch, ())); self.loading = False

    def option_changed(self, name):
        if self.loading: return
        if name == 'faces': self.load_options(); return
        if name == 'clothes' and self.outfit_batch.get(): self.outfits[self.outfit_batch.get()] = set(self.grids['clothes'].ticked)
        self.changed()

    # --- variants --------------------------------------------------------------------
    def changed(self):
        if self.loading or self.catalogue is None: return
        try: most = max(0, int(self.most.get() or 0))
        except ValueError: most = 0
        genders = [g for g, v in self.genders.items() if v.get()]; ticks = {n: g.ticked for n, g in self.grids.items()}
        every = variants(self.catalogue, self.faces(), self.active(), genders, ticks['colours'], self.outfits, ticks['hair'], ticks['stages'])
        dropped = {k for k, _ in self.review.items}-self.review.ticked; self.total = len(every)
        self.items = limit(every, most, self.seed)
        counts = {}; cards = []
        for item in self.items:
            counts[item.batch] = counts.get(item.batch, 0)+1; cards.append((item, f'{BATCHES[item.batch].label} {counts[item.batch]}'))
        self.review.set_items(cards, [v for v in self.items if v not in dropped])
        if self.current not in self.items: self.current = self.items[0] if self.items else None
        self.update_count(); self.sync_crop()

    def reshuffle(self): self.seed += 1; self.changed()

    def chosen(self): return [v for v in self.items if v in self.review.ticked]

    def update_count(self):
        chosen = self.chosen(); species = len(self.targets.ticked)
        if not self.active(): text = 'Tick at least one batch.'
        elif not self.items: text = 'Nothing to generate. Tick at least one option on each tab'+'.'
        else:
            empty = [BATCHES[b].label for b in self.active() if not any(v.batch == b for v in chosen)]
            text = f'{len(chosen)} portraits for {species} species'+(f', from {self.total} combinations' if self.total != len(self.items) else '')+('. Nothing ticked for '+', '.join(empty) if empty else '')+'.'
        self.status.set(text); self.add_button.state(['!disabled' if chosen and species and not self.applying else 'disabled'])

    # --- look --------------------------------------------------------------------------
    def base_look(self): return replace(Look.load({n: v.get() for n, v in self.values.items()}))

    def look_for(self, variant):
        look = self.base_look(); own = self.overrides.get(variant)
        shared = self.shared_crop if self.only_this.get() else {n: getattr(look, n) for n in self.CROP}
        return replace(look, **(own or shared))

    shared_crop = {n: getattr(Look(), n) for n in CROP}

    def sync_crop(self):
        """Point the crop sliders at the shared crop, or at the shown portrait's own."""
        if self.only_this.get():
            if not self._own: self.shared_crop = {n: self.values[n].get() for n in self.CROP}; self._own = True
            crop = self.overrides.get(self.current, self.shared_crop)
        else:
            if not self._own: self.queue_preview(); return
            crop = self.shared_crop; self._own = False
        for name, value in crop.items(): self.values[name].set(value)
        self.show_numbers(); self.queue_preview()

    _own = False

    def look_changed(self, name=''):
        if name in self.CROP and self.only_this.get() and self.current is not None:
            self.overrides[self.current] = {n: self.values[n].get() for n in self.CROP}
        self.show_numbers(); self.queue_preview(); self.queue_thumbs()

    def pose_changed(self):
        for widget, on in ((self.frame_scale, not self.random_pose.get()), (self.shuffle_button, self.random_pose.get())): widget.state(['!disabled' if on else 'disabled'])
        self.look_changed('frame')

    def shuffle_poses(self): self.pose_seed += 1; self.look_changed('frame')

    def set_look(self, look):
        self.only_this.set(False); self._own = False; self.overrides.clear()
        for name, variable in self.values.items(): variable.set(getattr(look, name))
        self.show_numbers(); self.queue_preview(); self.queue_thumbs()

    def show_numbers(self):
        for name, label in self.numbers.items():
            value = self.moment_value.get() if name == 'frame' else self.values[name].get()
            label.configure(text=f'{value*100:.0f}%' if name == 'frame' else f'{value:.0f}' if name in ('x', 'y') else f'{value:.2f}' if name in ('zoom', 'shadow') else f'{value:.1f}')

    def pick_colour(self, name):
        _, colour = colorchooser.askcolor(self.values[name].get(), parent=self, title='Portrait '+name.replace('_', ' '))
        if colour: self.values[name].set(colour); self.look_changed()

    def pick_background(self):
        self.background_box.commit(); kind = self.values['background'].get()
        if kind == 'colour': self.pick_colour('background_colour')
        if kind == 'image':
            file = filedialog.askopenfilename(parent=self, title='Portrait background', filetypes=[('Images', '*.png *.tga *.dds *.jpg *.jpeg *.bmp *.webp'), ('All files', '*.*')])
            if file: self.values['background_image'].set(file)
            if not self.values['background_image'].get(): self.values['background'].set('kattail')
        self.look_changed()

    def store_look(self):
        try: save_look(self.look_name.get(), replace(self.base_look(), **(self.shared_crop if self._own else {})), self.looks)
        except ERRORS as exc: self.fail(exc); return
        self.look_box.configure(values=sorted(load_looks(self.looks))); self.status.set('Saved look '+self.look_name.get().strip())

    def use_look(self):
        look = load_looks(self.looks).get(self.look_name.get())
        if look: self.set_look(look)

    # --- pictures -----------------------------------------------------------------------
    def frame_for(self, variant):
        entity = self.catalogue.portraits[variant.portrait].entity
        return pose_frame(variant, self.renderer.frames(entity), self.moment_value.get(), self.pose_seed if self.random_pose.get() else None)

    def raw(self, variant, frame, small=False):
        """Drawing without crop or finish, and its head box."""
        cache, renderer, most = (self.small_art, self.small_renderer, SMALL_CACHE) if small else (self.art, self.renderer, ART_CACHE)
        key = variant.portrait, variant.colour, variant.clothes, variant.hair, variant.stage, frame
        if key not in cache:
            portrait = self.catalogue.portraits[variant.portrait]
            cache[key] = renderer.render(portrait, *key[1:]), renderer.geometry(portrait.entity, frame).head
            while len(cache) > most: cache.popitem(last=False)
        cache.move_to_end(key); return cache[key]

    def thumbnail(self, variant): return finish(*self.raw(variant, self.frame_for(variant), True), self.look_for(variant), THUMB, variant.batch)

    def review_picture(self, variant): return self.thumbnail(variant)

    def option_variant(self, name, key):
        """A sample that shows one option on a portrait that has it."""
        faces = self.faces() or [k for k, _ in self.grids['faces'].items]
        if name == 'faces': faces = [key]
        elif name == 'colours': faces = [f for f in faces if key in self.catalogue.portraits[f].colours]
        elif name == 'clothes': faces = [f for f in faces if key in self.catalogue.portraits[f].clothes]
        elif name == 'hair': faces = [f for f in faces if key in self.catalogue.portraits[f].hair]
        elif name == 'stages': faces = [f for f in faces if key in self.catalogue.portraits[f].stages]
        if not faces: return None
        portrait = self.catalogue.portraits[faces[0]]; batch = (name == 'clothes' and self.outfit_batch.get()) or (self.active() or ['military'])[0]
        outfits = [c for c in portrait.clothes if c in self.outfits.get(batch, ())] or list(portrait.clothes) or ['']
        values = dict(colour=portrait.colours[0], clothes=outfits[0], hair=portrait.hair[0] if portrait.hair else '', stage=PLAIN)
        field = {'colours': 'colour', 'clothes': 'clothes', 'hair': 'hair', 'stages': 'stage'}.get(name)
        if field: values[field] = key
        if name == 'stages': values['colour'] = next((c for c in portrait.colours if portrait.fits(c, key)), values['colour'])
        return Variant(batch if name == 'clothes' else 'sample', portrait.key, **values)

    def option_picture(self, name, key):
        variant = self.option_variant(name, key)
        return self.thumbnail(variant) if variant else None

    def focus_option(self, name, key):
        variant = self.option_variant(name, key)
        if variant: self.current = variant; self.sync_crop()

    def focus_variant(self, variant): self.current = variant; self.sync_crop()

    def step(self, by):
        if not self.items: return
        index = self.items.index(self.current)+by if self.current in self.items else 0
        self.current = self.items[index % len(self.items)]; self.sync_crop()

    def refresh_visible(self):
        """Thumbnails follow the look when their tab is opened."""
        for grid in (self.browser, *self.grids.values(), self.review):
            if grid.winfo_ismapped(): grid.show()

    def queue_preview(self):
        # Throttled, not debounced, so the pictures keep moving while a slider is dragged.
        if self.preview_id is None: self.preview_id = self.after(30, self.preview)

    def queue_thumbs(self):
        """Any look or pose change reaches every picture on the open tab."""
        if self.thumbs_id is not None: self.after_cancel(self.thumbs_id)
        self.thumbs_id = self.after(150, self.repaint_thumbs)

    def repaint_thumbs(self):
        self.thumbs_id = None
        for grid in (*self.grids.values(), self.review):
            if grid.winfo_ismapped(): grid.repaint()

    def preview(self):
        self.preview_id = None
        if self.current is None or self.catalogue is None:
            self.large.configure(image=''); self.small.configure(image=''); self.shown_name.configure(text=''); return
        try: image = finish(*self.raw(self.current, self.frame_for(self.current)), self.look_for(self.current), batch=self.current.batch)
        except ERRORS as exc: self.status.set('Could not draw this portrait: '+str(exc)); return
        self.photos = [ImageTk.PhotoImage(i, master=self) for i in (image, generate_small_portrait(image))]
        self.large.configure(image=self.photos[0]); self.small.configure(image=self.photos[1])
        parts = [pretty(p) for p in (self.current.colour, self.current.clothes, self.current.hair) if p and 'transparent' not in p]
        self.shown_name.configure(text=', '.join(parts) or self.current.portrait)

    # --- result ---------------------------------------------------------------------------
    def apply(self):
        chosen = self.chosen(); species = sorted(self.targets.ticked)
        if not chosen or not species or self.applying: return
        files = len(chosen)*len(species)
        if files > MOST: self.fail(ValueError(f'This would add {files} portraits. Untick some options, or set At most per batch and gender, to stay below {MOST}.')); return
        if files > MANY and not messagebox.askyesno('Generate Batch from Stellaris', f'This adds {files} portraits ({len(chosen)} for each of {len(species)} species), about {files*.145:.0f} MB. Continue?', parent=self): return
        self.applying = True; self.add_button.state(['disabled']); self.tabs.state(['disabled'])
        self.jobs = []; self.progress.configure(maximum=len(chosen), value=0); results = []; frozen = {v: (self.frame_for(v), self.look_for(v)) for v in chosen}
        def render(variant):
            try:
                frame, look = frozen[variant]; image = finish(*self.raw(variant, frame), look, batch=variant.batch)
                results.append((variant, image)); self.progress.configure(value=len(results)); self.status.set(f'Drawing portrait {len(results)} of {len(chosen)}')
                if len(results) == len(chosen): self.finish_apply(species, results)
            except ERRORS as exc:
                self.jobs = []; self.applying = False; self.tabs.state(['!disabled']); self.update_count(); self.fail(exc)
        for variant in chosen: self.add_job('apply', lambda v=variant: render(v))

    def finish_apply(self, species, results):
        self.jobs = []; add_portraits(self.groups, species, results, self.replace_all.get()); self.accept(len(results))
