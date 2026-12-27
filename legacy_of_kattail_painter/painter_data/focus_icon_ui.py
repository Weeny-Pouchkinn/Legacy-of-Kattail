"""GFX workspace and its Focus Icon Generator (see focus_icon_model for the rules)."""
from __future__ import annotations

import copy
import functools
import io
import math
import os
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog, colorchooser

import numpy as np
from PIL import Image, ImageTk

import focus_icon_model as fim
import layer_art
from character_ui import PortraitDialog
from select_ui import Choice, ChoiceBox
from small_portrait import generate_small_portrait

PREVIEW_PAD = 16
RENDER_DELAY_MS = 15
PAN_MARGIN = 0.25           # share of the view drawn beyond each edge when zoomed in
ZOOMS = (1, 1.5, 2, 3, 4, 5, 6, 8, 10, 12, 16, 24)
HISTORY_LIMIT = 200
HISTORY_DELAY_MS = 500      # typing and spinning within this pause is one Undo step
PLAIN_KINDS = ("image", "text", "draw")     # kinds that never follow a country
EMPTY = "@empty"
IMAGE_FILES = [("Images", "*.png *.dds *.tga *.jpg *.jpeg *.bmp *.pdn"), ("All files", "*.*")]


@functools.lru_cache(maxsize=8)
def _checker(size: tuple[int, int], cell: int, phase: tuple[int, int]) -> Image.Image:
    yy, xx = np.ogrid[:size[1], :size[0]]
    odd = ((xx + phase[0]) // cell + (yy + phase[1]) // cell) % 2 == 1
    rgba = np.where(odd[..., None], np.array([72, 72, 77, 255], np.uint8), np.array([58, 58, 62, 255], np.uint8))
    return Image.fromarray(rgba.astype(np.uint8), "RGBA")


def checker(size: tuple[int, int], cell: int = 8, phase: tuple[int, int] = (0, 0)) -> Image.Image:
    """Transparency checkerboard (a fresh copy; drawing on it never touches the cache).
    phase shifts the pattern, so a cropped view keeps the squares where they were."""
    return _checker(tuple(size), cell, (phase[0] % (2 * cell), phase[1] % (2 * cell))).copy()


def positive(text) -> float:
    return max(0.01, float(text))


class GfxWorkspace(ttk.Frame):
    """Top-level GFX tab; holds GFX tools in an inner notebook."""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.pack(fill="both", expand=True)
        tabs = ttk.Notebook(self)
        tabs.pack(fill="both", expand=True)
        frame = ttk.Frame(tabs)
        tabs.add(frame, text="Focus Icon Generator")
        self.generator = FocusIconGenerator(frame, app)

    def refresh(self):
        self.generator.refresh()


class ScrollFrame(ttk.Frame):
    def __init__(self, parent, width=380):
        super().__init__(parent)
        self.canvas = tk.Canvas(self, highlightthickness=0, width=width)
        bar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas, padding=(0, 0, 8, 0))
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self._window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._window, width=e.width))
        self.canvas.configure(yscrollcommand=bar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        self.inner.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self._wheel))
        self.inner.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

    def _wheel(self, event):
        self.canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")


class BespokeDialog(tk.Toplevel):
    """Sprite name plus an optional existing focus / idea / decision / category to assign
    the icon to (off by default). result: (name, code or None), or None on Cancel.
    For technologies (fim.NAMED_TARGETS) picking one names the icon after it instead."""

    def __init__(self, master, title, prompt, initial, kind, targets):
        super().__init__(master)
        self.title(title)
        self.transient(master.winfo_toplevel())
        self.resizable(False, False)
        self.result = None
        self.targets = {t.code: t for t in targets}
        thing = fim.ASSIGN_THING[kind]
        self.named = kind in fim.NAMED_TARGETS
        self.spec = fim.icon_type(kind)
        self.typed = initial
        self.name = tk.StringVar(value=initial)
        self.apply = tk.BooleanVar(value=False)
        self.code = tk.StringVar()
        self.current = tk.StringVar()
        body = ttk.Frame(self, padding=10)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=prompt).pack(anchor="w")
        entry = self.entry = ttk.Entry(body, textvariable=self.name, width=48)
        entry.pack(fill="x", pady=(2, 10))
        ttk.Checkbutton(body, text=(f"Use it as the icon of an existing {thing}" if self.named else
                                    f"Also assign it to an existing {thing}"), variable=self.apply,
                        command=self.toggled).pack(anchor="w")
        choices = [Choice(t.code, master.world.localisation.get(t.code, "")) for t in targets]
        self.box = ChoiceBox(body, values=choices, textvariable=self.code, width=46, state="disabled")
        self.box.pack(fill="x", pady=(2, 2))
        ttk.Label(body, textvariable=self.current, foreground="#555", wraplength=380).pack(anchor="w")
        self.code.trace_add("write", lambda *_: self.show_current())
        buttons = ttk.Frame(body)
        buttons.pack(fill="x", pady=(10, 0))
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="right")
        ttk.Button(buttons, text="OK", command=self.ok).pack(side="right", padx=6)
        self.bind("<Escape>", lambda e: self.destroy())
        entry.bind("<Return>", lambda e: self.ok())
        self.show_current()
        entry.focus_set()
        entry.icursor("end")

    def toggled(self):
        self.box.configure(state="normal" if self.apply.get() else "disabled")
        if self.named:                                  # the name follows the picked technology
            if self.apply.get():
                self.typed = self.name.get()
            else:
                self.name.set(self.typed)
            self.entry.configure(state="disabled" if self.apply.get() else "normal")
        if self.apply.get():
            self.box.focus_set()
        self.show_current()

    def show_current(self):
        target = self.targets.get(self.code.get())
        if self.named and self.apply.get() and target is not None:
            self.name.set(target.code)
        if not self.apply.get():
            self.current.set("Off: only the sprite and its icon file are made.")
        elif target is None:
            self.current.set("Pick one from the list (type to search by name or code).")
        elif self.named:
            sprite = self.spec.prefix + target.code + self.spec.suffix
            self.current.set(f"In {target.path}. The icon becomes {sprite}; its icon now: "
                             f"{target.current or '(none in the mod: the game default)'}.")
        else:
            self.current.set(f"In {target.path}; its icon now: {target.current or '(none)'}. "
                             "The old sprite and icon file are kept.")

    def ok(self):
        if not self.name.get().strip():
            return
        code = None
        if self.apply.get():
            code = self.code.get()
            if code not in self.targets:
                messagebox.showerror("Assign icon", "Pick an existing entry from the list, or untick the box.",
                                     parent=self)
                return
            if self.named and not fim.NAME_PATTERN.fullmatch(code):
                messagebox.showerror("Assign icon", f"{code} cannot be a sprite name (letters, digits and "
                                     "underscores only).", parent=self)
                return
        self.result = (self.name.get().strip(), code)
        self.destroy()

    def ask(self):
        self.grab_set()
        self.wait_window()
        return self.result


class PortraitTargetDialog(tk.Toplevel):
    """Replace an existing portrait definition or make a new one.
    result: the portrait key to replace, "" for a new pair, or None on Cancel."""

    def __init__(self, master, store):
        super().__init__(master)
        self.title("Generate portrait")
        self.transient(master.winfo_toplevel())
        self.resizable(False, False)
        self.store, self.result, self.photo = store, None, None
        self.mode = tk.StringVar(value="new")
        self.key = tk.StringVar()
        body = ttk.Frame(self, padding=10)
        body.pack(fill="both", expand=True)
        ttk.Radiobutton(body, text="Create a new portrait pair", value="new", variable=self.mode,
                        command=self.toggled).pack(anchor="w")
        ttk.Radiobutton(body, text="Replace an existing portrait definition", value="replace", variable=self.mode,
                        command=self.toggled).pack(anchor="w", pady=(4, 0))
        self.box = ChoiceBox(body, values=store.choices("portraits"), textvariable=self.key, width=46, state="disabled")
        self.box.pack(fill="x", padx=(20, 0), pady=(2, 4))
        self.preview = ttk.Label(body, foreground="#555")
        self.preview.pack(anchor="w", padx=(20, 0))
        self.key.trace_add("write", lambda *_: self.show_current())
        buttons = ttk.Frame(body)
        buttons.pack(fill="x", pady=(10, 0))
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="right")
        ttk.Button(buttons, text="Next…", command=self.ok).pack(side="right", padx=6)
        self.bind("<Escape>", lambda e: self.destroy())
        self.show_current()

    def toggled(self):
        self.box.configure(state="normal" if self.mode.get() == "replace" else "disabled")
        self.show_current()

    def show_current(self):
        record = self.store.portraits().get(self.key.get()) if self.mode.get() == "replace" else None
        image = self.store.image(record.large, (78, 105)) if record and record.large else None
        self.photo = ImageTk.PhotoImage(image) if image else None
        if self.mode.get() != "replace":
            text = "The next window asks for the portrait ID and tag."
        elif record is None:
            text = "Pick one from the list (type to search by name or ID)."
        else:
            text = f"{record.key} ({record.tag}); its images are replaced, the sprite names stay."
        self.preview.configure(image=self.photo or "", text=text, compound="left")

    def ok(self):
        if self.mode.get() == "new":
            self.result = ""
        else:
            self.box.commit()
            if self.key.get() not in self.store.portraits():
                messagebox.showerror("Generate portrait", "Pick an existing portrait from the list.", parent=self)
                return
            self.result = self.key.get()
        self.destroy()

    def ask(self):
        self.grab_set()
        self.wait_window()
        return self.result


class FocusIconGenerator(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=8)
        self.pack(fill="both", expand=True)
        self.app, self.world = app, app.world
        self.data = self.renderer = None
        self._last_library = {}          # library last chosen per purpose (images, a background pool)
        self.comp = fim.default_composition()
        self.selection = [0] if self.comp.layers else []       # layer indices, bottom to top
        self.setup_name = ""
        self._undo, self._redo, self._history_job = [], [], None
        self._present = self._snapshot()
        self.draw_mode = tk.BooleanVar(value=False)
        self._stroke = None             # icon points of the line being drawn
        self.preview_tag = tk.StringVar()
        self.zoom = tk.DoubleVar(value=4)
        self.view = [PREVIEW_PAD, PREVIEW_PAD]         # screen position of the icon's top-left corner
        self._pan = None
        self.mask_mode = tk.BooleanVar(value=False)
        self.brush = tk.DoubleVar(value=4)
        self._mask_last = None
        self.status = tk.StringVar(value="Open this tab to load the map.")
        self.batch_info = tk.StringVar()
        self.bg_name = tk.StringVar()
        self.texture_names = {"grime": tk.StringVar(), "shading": tk.StringVar()}
        self.filters = {k: tk.BooleanVar(value=getattr(self.comp, k))
                        for k in ("exclude_space", "exclude_elongated", "land_only")}
        self.exclude_text = tk.StringVar(value=" ".join(self.comp.exclude))
        self.include_text = tk.StringVar(value=" ".join(self.comp.include))
        self.output_folder = tk.StringVar(value=self.comp.output_folder)
        self.type_label = tk.StringVar(value=self.type_text(self.comp.icon_type))
        self.output_hint = tk.StringVar()
        self._render_job = None
        self._filter_job = None
        self._photo = None
        self._drag = None
        self._batch_tags, self._skipped = [], {}
        self._tag_choices = []
        self._assigned_note = ""
        self._building_props = False
        self._build()
        self.bind("<Map>", lambda e: self.after_idle(self.refresh))
        top = self.winfo_toplevel()
        for keys in ("<Control-z>", "<Control-Z>", "<Control-y>", "<Control-Y>"):
            top.bind(keys, self.history_key, add="+")

    # ------------------------------------------------------------ layout
    def _build(self):
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 6))
        for text, command in [("New", self.new), ("Load setup…", self.load_setup), ("Save setup…", self.save_setup)]:
            ttk.Button(bar, text=text, command=command).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="Generate…", command=self.generate).pack(side="left", padx=(12, 6))
        ttk.Button(bar, text="Generate outside mod…", command=lambda: self.generate(outside=True)).pack(side="left", padx=(0, 6))
        for text, command in [("Save", self.app.save), ("Discard drafts", self.app.discard)]:
            ttk.Button(bar, text=text, command=command).pack(side="left", padx=(0, 6))
        self.undo_button = ttk.Button(bar, text="Undo edit", command=self.undo, state="disabled")
        self.undo_button.pack(side="left", padx=(12, 6))
        self.redo_button = ttk.Button(bar, text="Redo edit", command=self.redo, state="disabled")
        self.redo_button.pack(side="left", padx=(0, 6))
        ttk.Label(bar, textvariable=self.status, foreground="#555").pack(side="left", padx=12)

        split = ttk.Panedwindow(self, orient="horizontal")
        split.pack(fill="both", expand=True)
        scroll = ScrollFrame(split)
        split.add(scroll, weight=0)
        left = scroll.inner
        right = ttk.Frame(split, padding=(10, 0, 0, 0))
        split.add(right, weight=1)

        kind_box = ttk.Frame(left)
        kind_box.pack(fill="x", pady=(0, 6))
        ttk.Label(kind_box, text="Icon type:", font=("Segoe UI", 10, "bold")).pack(side="left")
        self.type_box = ttk.Combobox(kind_box, textvariable=self.type_label, state="readonly", width=30,
                                     values=[self.type_text(k) for k in fim.ICON_TYPES])
        self.type_box.pack(side="left", padx=6)
        self.type_box.bind("<<ComboboxSelected>>", lambda e: self.type_changed())

        self.out_frame = out = ttk.LabelFrame(left, text="Output folder", padding=6)
        out.pack(fill="x", pady=(0, 6))
        r = ttk.Frame(out)
        r.pack(fill="x")
        self.folder_box = ttk.Combobox(r, textvariable=self.output_folder, state="readonly", width=24)
        self.folder_box.pack(side="left")
        self.folder_box.bind("<<ComboboxSelected>>", lambda e: self.folder_changed())
        ttk.Button(r, text="New folder…", command=self.new_folder).pack(side="left", padx=6)
        ttk.Label(out, textvariable=self.output_hint, foreground="#555", wraplength=330).pack(anchor="w", pady=(4, 0))

        self.bg_frame = bg = ttk.LabelFrame(left, text="Background", padding=6)
        bg.pack(fill="x", pady=(0, 6))
        ttk.Label(bg, textvariable=self.bg_name, wraplength=330).pack(anchor="w")
        ttk.Button(bg, text="Choose…", command=self.choose_background).pack(anchor="w", pady=(4, 0))

        layers = ttk.LabelFrame(left, text="Layers (top first)", padding=6)
        layers.pack(fill="x", pady=(0, 6))
        box = ttk.Frame(layers)
        box.pack(fill="x")
        self.tree = ttk.Treeview(box, columns=("mode", "shown"), show="tree headings", height=7, selectmode="extended")
        self.tree.heading("#0", text="Layer")
        self.tree.heading("mode", text="Mode")
        self.tree.heading("shown", text="Shown")
        self.tree.column("#0", width=190)
        self.tree.column("mode", width=70, anchor="center")
        self.tree.column("shown", width=50, anchor="center")
        tree_bar = ttk.Scrollbar(box, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=tree_bar.set)
        tree_bar.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="x", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.tree_selected)
        self.tree.bind("<MouseWheel>", self.tree_wheel)
        row = ttk.Frame(layers)
        row.pack(fill="x", pady=(4, 0))
        for text, command in [("+ Image…", self.add_image), ("+ Flag", self.add_flag), ("+ Shape", self.add_shape),
                              ("+ Saved shape…", self.add_saved_shape)]:
            ttk.Button(row, text=text, command=command).pack(side="left", padx=(0, 4))
        row = ttk.Frame(layers)
        row.pack(fill="x", pady=(4, 0))
        for text, command in [("+ Text", self.add_text), ("+ Freedraw", self.add_drawing),
                              ("Show/Hide", self.toggle_layer)]:
            ttk.Button(row, text=text, command=command).pack(side="left", padx=(0, 4))
        row = ttk.Frame(layers)
        row.pack(fill="x", pady=(4, 0))
        for text, command in [("Duplicate", self.duplicate_layer), ("Remove", self.remove_layer),
                              ("Up", lambda: self.move_layer(1)),
                              ("Down", lambda: self.move_layer(-1))]:
            ttk.Button(row, text=text, command=command).pack(side="left", padx=(0, 4))

        self.props = ttk.LabelFrame(left, text="Layer properties", padding=6)
        self.props.pack(fill="x", pady=(0, 6))

        self.tex_frame = tex = ttk.LabelFrame(left, text="Shape textures", padding=6)
        tex.pack(fill="x", pady=(0, 6))
        for kind, label in (("grime", "Grime"), ("shading", "Shading")):
            r = ttk.Frame(tex)
            r.pack(fill="x", pady=1)
            ttk.Label(r, text=label + ":", width=8).pack(side="left")
            ttk.Label(r, textvariable=self.texture_names[kind], width=24).pack(side="left")
            ttk.Button(r, text="Import…", command=lambda k=kind: self.import_texture(k)).pack(side="right")

        self.batch_frame = ttk.LabelFrame(left, text="Batch (one icon per tag)", padding=6)
        self.batch_frame.pack(fill="x", pady=(0, 6))
        for key, text in [("exclude_space", "Exclude space / non-playable tags"),
                          ("exclude_elongated", "Exclude elongated tags (span ≥ half the map)"),
                          ("land_only", "Only tags with land (no core-state fallback)")]:
            ttk.Checkbutton(self.batch_frame, text=text, variable=self.filters[key],
                            command=self.filters_changed).pack(anchor="w")
        for label, var in (("Only these tags:", self.include_text), ("Exclude tags:", self.exclude_text)):
            r = ttk.Frame(self.batch_frame)
            r.pack(fill="x", pady=(4, 0))
            ttk.Label(r, text=label, width=15).pack(side="left")
            entry = ttk.Entry(r, textvariable=var)
            entry.pack(side="left", fill="x", expand=True, padx=(4, 0))
            entry.bind("<KeyRelease>", lambda e: self.schedule_filters())
            entry.bind("<FocusOut>", lambda e: self.filters_changed())
            entry.bind("<Return>", lambda e: self.filters_changed())
        ttk.Label(self.batch_frame, text="Only these tags: leave empty for every tag. Listed tags skip the filters "
                                         "above; Exclude tags always wins. Separate tags with spaces or commas.",
                  foreground="#555", wraplength=330).pack(anchor="w")
        ttk.Label(self.batch_frame, textvariable=self.batch_info, wraplength=330, foreground="#555").pack(anchor="w", pady=(4, 0))

        nav = ttk.Frame(right)
        nav.pack(fill="x", pady=(0, 6))
        ttk.Label(nav, text="Preview tag:").pack(side="left")
        ttk.Button(nav, text="◀", width=3, command=lambda: self.step_tag(-1)).pack(side="left", padx=(6, 2))
        self.tag_box = ChoiceBox(nav, textvariable=self.preview_tag, width=26)
        self.tag_box.pack(side="left")
        ttk.Button(nav, text="▶", width=3, command=lambda: self.step_tag(1)).pack(side="left", padx=2)
        ttk.Button(nav, text="Contact sheet…", command=self.contact_sheet).pack(side="left", padx=(10, 0))
        ttk.Label(nav, text="Zoom:").pack(side="left", padx=(14, 4))
        zoom = ttk.Combobox(nav, values=ZOOMS, textvariable=self.zoom, width=4, state="readonly")
        zoom.pack(side="left")
        zoom.bind("<<ComboboxSelected>>", lambda e: self.zoom_to(float(self.zoom.get())))
        ttk.Button(nav, text="Fit", command=self.fit_view).pack(side="left", padx=(6, 0))
        self.preview_tag.trace_add("write", lambda *a: self.schedule_render())

        self.canvas = tk.Canvas(right, background="#2b2b2e", highlightthickness=0)
        self.canvas.bind("<Button-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.motion)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        self.canvas.bind("<Button-3>", self.right_press)
        self.canvas.bind("<B3-Motion>", lambda e: self.mask_stroke(e, hide=False))
        self.canvas.bind("<ButtonRelease-3>", self.release)
        self.canvas.bind("<Button-2>", self.pan_start)
        self.canvas.bind("<B2-Motion>", self.pan_move)
        self.canvas.bind("<MouseWheel>", self.wheel)
        self.canvas.bind("<Motion>", self.hover)
        self.canvas.bind("<Leave>", lambda e: self.canvas.delete("brush"))
        hint = ttk.Label(right, text="Wheel zooms; drag empty space or middle-drag pans. Click a layer to select it, "
                              "Shift+click adds or removes layers. Drag inside to move, a corner to resize in "
                              "proportion, a side to stretch, the knob to rotate (Shift snaps to 15°). Several "
                              "selected layers change as one. Ctrl+wheel: radius / scale, Shift+wheel: rotation. "
                              "Mask painting: left hides, right reveals. Freedraw: left draws (Shift: straight "
                              "line), right removes a line. Ctrl+Z / Ctrl+Y: undo / redo.", foreground="#555",
                         wraplength=700)
        hint.pack(side="bottom", fill="x", pady=(4, 0))         # before the canvas, so it is never cut off
        hint.bind("<Configure>", lambda e: hint.configure(wraplength=max(200, e.width)))
        self.canvas.pack(fill="both", expand=True)

    # ------------------------------------------------------------ state
    def refresh(self):
        if not self.winfo_viewable():
            return
        if self.data is None:
            self.status.set("Loading map…")
            self.update_idletasks()
            try:
                self.data = fim.MapData(self.world)
            except (OSError, ValueError) as exc:
                self.status.set(str(exc))
                return
            self.renderer = fim.Renderer(self.data)
            self.status.set("")
            self.after(120, self.fit_view)
        loc = self.app.character_store.localisations()
        self._tag_choices = [Choice(t, self.app.character_store.neutral_name(t, loc)) for t in self.data.all_tags()]
        self.sync_all()

    def sync_all(self):
        self.bg_name.set(Path(self.comp.background).name if self.comp.background else "Empty (no background)")
        self.type_label.set(self.type_text(self.comp.icon_type))
        for kind in ("grime", "shading"):
            path = getattr(self.comp, f"{kind}_texture")
            self.texture_names[kind].set(Path(path).name if path else "none")
        for key, var in self.filters.items():
            var.set(getattr(self.comp, key))
        self.exclude_text.set(" ".join(self.comp.exclude))
        self.include_text.set(" ".join(self.comp.include))
        self.refresh_folders()
        self.show_type_frames()
        self.fill_tree()
        self.build_props()
        self.update_batch()
        self.schedule_render()
        self.record()

    def batch_type(self):
        return fim.icon_type(self.comp.icon_type).batch

    def show_type_frames(self):
        """Portraits have no output folder (the portrait pair decides); unbatched types
        (portraits, technologies) have no batch settings."""
        if self.comp.icon_type != "portrait":
            self.out_frame.pack(fill="x", pady=(0, 6), before=self.bg_frame)
        else:
            self.out_frame.pack_forget()
        if self.batch_type():
            self.batch_frame.pack(fill="x", pady=(0, 6), after=self.tex_frame)
        else:
            self.batch_frame.pack_forget()

    # ------------------------------------------------------------ undo / redo
    # Edits of the icon itself. Drafts made by Generate belong to the main window's Undo.
    def _snapshot(self):
        return copy.deepcopy(self.comp), list(self.selection), self.setup_name

    def schedule_record(self):
        """Safety net for every edit; typing and spinning become one step after a short pause."""
        if self._history_job is not None:
            self.after_cancel(self._history_job)
        self._history_job = self.after(HISTORY_DELAY_MS, self.record)

    def mid_drag(self):
        return self._drag is not None or self._stroke is not None or self._mask_last is not None

    def record(self):
        """Make the edits since the last step an Undo step (nothing when there are none)."""
        if self._history_job is not None:
            self.after_cancel(self._history_job)
            self._history_job = None
        if self.mid_drag() or self.comp == self._present[0]:
            return                                      # a drag is recorded when it is released
        self._undo.append(self._present)
        del self._undo[:-HISTORY_LIMIT]
        self._redo.clear()
        self._present = self._snapshot()
        self.show_history()

    def show_history(self):
        self.undo_button.configure(state="normal" if self._undo else "disabled")
        self.redo_button.configure(state="normal" if self._redo else "disabled")

    def undo(self):
        if self.mid_drag():
            return
        if self._filter_job is not None:                # typed batch filters not applied yet
            self.after_cancel(self._filter_job)
            self._apply_typed_filters()
        self.record()
        self._step_history(self._undo, self._redo)

    def redo(self):
        if self.mid_drag():
            return
        self.record()
        self._step_history(self._redo, self._undo)

    def _step_history(self, source, target):
        if not source:
            return
        kind, count, selection = self.comp.icon_type, len(self.comp.layers), self.selection
        target.append(self._present)
        self._present = source.pop()
        comp, old_selection, self.setup_name = self._present
        self.comp = copy.deepcopy(comp)
        keep = selection if count == len(comp.layers) else old_selection
        self.selection = [i for i in keep if i < len(comp.layers)]
        self.sync_all()
        self.show_history()
        if kind != self.comp.icon_type:
            self.fit_view()

    def history_key(self, event):
        if not self.winfo_viewable():
            return
        redo = event.keysym.lower() == "y" or event.state & 1
        (self.redo if redo else self.undo)()

    # ------------------------------------------------------------ selection
    def layer(self):
        """The selected layer when exactly one is selected."""
        return self.comp.layers[self.selection[0]] if len(self.selection) == 1 else None

    def selected_layers(self):
        return [self.comp.layers[i] for i in self.selection]

    def select(self, indices):
        self.selection = sorted(set(indices))
        self.fill_tree()
        self.build_props()
        self.schedule_render()

    def _row(self, layer):
        mode = "-" if layer.kind in PLAIN_KINDS else ("dynamic" if layer.dynamic else "fixed")
        return {"text": layer.label(), "values": (mode, "yes" if layer.visible else "no")}

    def fill_tree(self):
        top = self.tree.yview()[0]
        self.tree.delete(*self.tree.get_children())
        for index in reversed(range(len(self.comp.layers))):
            self.tree.insert("", "end", iid=str(index), **self._row(self.comp.layers[index]))
        self.tree.yview_moveto(top)
        self.tree.selection_set([str(i) for i in self.selection])
        if self.selection:
            self.tree.see(str(self.selection[-1]))

    def tree_selected(self, event=None):
        new = sorted(int(i) for i in self.tree.selection())
        if new != self.selection:
            self.record()
            self.selection = new
            self.build_props()
            self.schedule_render()

    def tree_wheel(self, event):
        """Scroll only the list, not the whole panel as well."""
        self.tree.yview_scroll(-1 if event.delta > 0 else 1, "units")
        return "break"

    def layer_changed(self, rebuild=False):
        for index in self.selection:
            if self.tree.exists(str(index)):
                self.tree.item(str(index), **self._row(self.comp.layers[index]))
        if rebuild:
            self.build_props()
        self.schedule_render()

    # ------------------------------------------------------------ layers
    def canvas_size(self):
        return fim.icon_type(self.comp.icon_type).size

    @staticmethod
    def type_text(kind):
        spec = fim.icon_type(kind)
        return f"{spec.label} ({spec.size[0]}×{spec.size[1]})"

    def type_changed(self):
        kind = next(k for k in fim.ICON_TYPES if self.type_text(k) == self.type_label.get())
        if kind == self.comp.icon_type:
            return
        self.record()
        fim.convert_type(self.comp, kind)
        self.sync_all()
        self.fit_view()
        spec = fim.icon_type(kind)
        self._note(f"{spec.label}: {spec.size[0]}×{spec.size[1]} px, saved under {spec.root}, sprites in {spec.gfx}"
                   + (f" named {spec.prefix}<name>{spec.suffix}." if spec.prefix or spec.suffix else "."))

    def background_circle(self):
        w, h = self.canvas_size()
        if self.comp.background:
            try:
                return fim.medallion_circle(self.renderer.image(self.comp.background))
            except (OSError, ValueError, AttributeError):
                pass
        return w / 2, h / 2, min(w, h) * 0.38

    def insert_layer(self, layer):
        self.insert_layers([layer])

    def insert_layers(self, new):
        """Add layers above the selection and select them."""
        self.record()
        index = self.selection[-1] + 1 if self.selection else len(self.comp.layers)
        self.comp.layers[index:index] = new
        self.selection = list(range(index, index + len(new)))
        self.layers_edited()

    def layers_edited(self):
        self.fill_tree()
        self.build_props()
        self.update_batch()
        self.schedule_render()
        self.record()

    def add_text(self):
        font = layer_art.default_font()
        if not font:
            messagebox.showerror("Text", "No installed TrueType or OpenType fonts were found.", parent=self)
            return
        w, h = self.canvas_size()
        layer = fim.Layer("text", text="Text", font=font, font_size=max(8, round(h * 0.3)), color="#ffffff")
        fim.place_centre(layer, w / 2, h / 2, self.renderer.geometry)
        self.mask_mode.set(False)
        self.insert_layer(layer)
        self.text_box.focus_set()
        self.text_box.tag_add("sel", "1.0", "end-1c")

    def add_drawing(self):
        self.mask_mode.set(False)
        self.draw_mode.set(True)
        self.insert_layer(fim.Layer("draw", color="#ffffff", line_width=3.0, outline=False))
        self._note("Draw in the preview. Untick 'Draw in the preview' to move or resize the drawing.")

    def picture_size(self, path):
        image = self.renderer.image(path) if self.renderer is not None else fim.load_rgba(path)
        return image.shape[1], image.shape[0]

    def add_image(self):
        """Imported pictures are shrunk to fit the icon and centred."""
        def use(path):
            try:
                scale, x, y = fim.fit_inside(self.picture_size(path), self.canvas_size())
            except (OSError, ValueError) as exc:
                messagebox.showerror("Image", str(exc), parent=self)
                return
            self.insert_layer(fim.Layer("image", name=Path(path).stem, image=path, outline=False,
                                        scale=scale, x=x, y=y))
        self.choose_asset("images", use)

    def add_flag(self):
        names = fim.template_names()
        if not names:
            messagebox.showerror("Flag templates", "No flag templates found in flag_templates.", parent=self)
            return
        t = fim.flag_template(names[-1] if "Flag Waving" not in names else "Flag Waving")
        scale, x, y = fim.fit_inside(t.size, self.canvas_size())
        self.insert_layer(fim.Layer("flag", template=t.name, scale=scale, x=x, y=y))

    def add_shape(self):
        x, y, r = self.background_circle()
        self.insert_layer(fim.Layer("shape", x=x, y=y, radius=r))

    def _fit_dynamic_rule(self, layer):
        """Make a layer fixed if adding it would give a batch two dynamic layers of one kind;
        it takes the tag shown in the preview so it renders straight away."""
        if layer.dynamic and self.comp.dynamic_layers(layer.kind):
            layer.dynamic = False
            if not layer.tag and not layer.states:
                layer.tag = self.current_tag() or ""
            return (f"The new layer is fixed{' to ' + layer.tag if layer.tag else ''}: "
                    f"a batch allows only one dynamic {layer.kind} layer.")
        return ""

    def _note(self, text):
        """Show a note after the preview has written its own status."""
        if text:
            self.after(150, lambda: self.status.set(text))

    def duplicate_layer(self):
        if not self.selection:
            return
        twins = [copy.deepcopy(l) for l in self.selected_layers()]
        notes = [self._fit_dynamic_rule(t) for t in twins]
        self.insert_layers(twins)
        self._note(next(filter(None, notes), "") or ("Layer duplicated (placed above the original)."
                   if len(twins) == 1 else f"{len(twins)} layers duplicated (placed above the originals)."))

    def save_shape(self):
        layer = self.layer()
        name = simpledialog.askstring("Save shape", "Shape name (letters, digits, underscores):",
                                      initialvalue=layer.name or "", parent=self)
        if not name:
            return
        try:
            name = fim.check_name(name)
            if name in fim.saved_shape_names() and not messagebox.askyesno(
                    "Save shape", f"Replace the saved shape '{name}'?", parent=self):
                return
            path = fim.save_shape(layer, name)
        except (ValueError, OSError) as exc:
            messagebox.showerror("Save shape", str(exc), parent=self)
            return
        layer.name = name
        self.layer_changed()
        self.status.set(f"Shape saved to {path.relative_to(fim.HERE.parent)}")

    def add_saved_shape(self):
        names = fim.saved_shape_names()
        if not names:
            messagebox.showinfo("Saved shapes", "No saved shapes yet. Select a shape layer and use Save shape….",
                                parent=self)
            return
        self.choose_from_list("Add saved shape", names, self._insert_saved_shape)

    def _insert_saved_shape(self, name):
        try:
            layer = fim.load_shape(name)
        except (ValueError, OSError, KeyError, TypeError) as exc:
            messagebox.showerror("Saved shapes", str(exc), parent=self)
            return
        note = self._fit_dynamic_rule(layer)
        self.insert_layer(layer)
        self._note(note or f"Added saved shape {name}.")

    def choose_from_list(self, title, names, callback):
        dialog = tk.Toplevel(self)
        dialog.title(title)
        dialog.transient(self.winfo_toplevel())
        lb = tk.Listbox(dialog, height=min(14, len(names)), width=40)
        lb.pack(fill="both", expand=True, padx=8, pady=8)
        for n in names:
            lb.insert("end", n)
        lb.selection_set(0)

        def choose(event=None):
            if lb.curselection():
                name = names[lb.curselection()[0]]
                dialog.destroy()
                callback(name)
        lb.bind("<Double-1>", choose)
        lb.bind("<Return>", choose)
        ttk.Button(dialog, text="Add", command=choose).pack(pady=(0, 8))
        dialog.grab_set()

    def remove_layer(self):
        if not self.selection:
            return
        self.record()
        gone, first = set(self.selection), self.selection[0]
        self.comp.layers = [l for i, l in enumerate(self.comp.layers) if i not in gone]
        self.selection = [min(first, len(self.comp.layers) - 1)] if self.comp.layers else []
        self.layers_edited()

    def move_layer(self, delta):
        """Move the selected layers one place, keeping their order."""
        layers = self.comp.layers
        if not self.selection or not 0 <= self.selection[-1 if delta > 0 else 0] + delta < len(layers):
            return
        self.record()
        for i in sorted(self.selection, reverse=delta > 0):
            layers[i], layers[i + delta] = layers[i + delta], layers[i]
        self.selection = [i + delta for i in self.selection]
        self.layers_edited()

    def toggle_layer(self):
        if self.selection:
            self.record()
            show = not all(l.visible for l in self.selected_layers())
            for layer in self.selected_layers():
                layer.visible = show
            self.layer_changed(rebuild=True)
            self.record()

    # ------------------------------------------------------------ properties
    def build_props(self):
        for w in self.props.winfo_children():
            w.destroy()
        layer = self.layer()
        if layer is None:
            text = (f"{len(self.selection)} layers selected. They move, resize, stretch and rotate as one in the "
                    "preview. Select a single layer to edit its properties.") if self.selection else \
                "Select or add a layer."
            ttk.Label(self.props, text=text, wraplength=330).pack(anchor="w")
            return
        self._building_props = True
        try:
            if layer.kind == "image":
                self.entry_row("Name", "name")
                ttk.Button(self.props, text="Replace image…", command=self.replace_image).pack(anchor="w", pady=2)
                self.transform_rows()
                self.check_row("Mirror", "mirror")
                self.outline_rows()
            elif layer.kind == "text":
                self.entry_row("Name", "name")
                self.text_rows(layer)
                self.transform_rows()
                self.check_row("Mirror", "mirror")
                self.outline_rows()
            elif layer.kind == "draw":
                self.entry_row("Name", "name")
                self.draw_rows()
                self.transform_rows()
                self.check_row("Mirror", "mirror")
                self.outline_rows()
            elif layer.kind == "flag":
                self.dynamic_row(layer)
                self.tag_row(layer)
                self.ideology_row()
                self.choice_row("Template", "template", fim.template_names())
                self.transform_rows()
                self.check_row("Mirror (pole on the other side)", "mirror")
                self.check_row("Mirror the flag artwork too", "mirror_artwork")
                self.outline_rows()
            else:
                self.dynamic_row(layer)
                if not layer.dynamic:
                    self.tag_row(layer)
                    r = ttk.Frame(self.props)
                    r.pack(fill="x", pady=2)
                    ttk.Button(r, text="Pick states on map…", command=self.pick_states).pack(side="left")
                    if layer.states:
                        ttk.Label(r, text=f"{len(layer.states)} states").pack(side="left", padx=6)
                        ttk.Button(r, text="Clear", command=self.clear_states).pack(side="left")
                self.fill_row(layer)
                self.number_row("Centre X", "x", -500, 500, 0.5)
                self.number_row("Centre Y", "y", -500, 500, 0.5)
                self.number_row("Radius", "radius", 2, 500, 0.5)
                self.number_row("Flow-out (share of radius)", "flow_out", 0, 2, 0.05)
                self.check_row("Auto fit (largest that fits the circle)", "auto_fit", rebuild=True)
                self.number_row("Rotation (°)", "rotation", -180, 180, 1)
                if layer.auto_fit:
                    self.number_row("Allowed rotation ± (°)", "max_rotation", 0, 90, 2, int)
                else:
                    self.number_row("Scale", "scale", 0.05, 8, 0.05, positive)
                self.stretch_rows()
                self.check_row("Mirror", "mirror")
                self.outline_rows()
                self.check_row("Grime", "grime")
                self.number_row("Grime opacity", "grime_opacity", 0, 1, 0.05)
                self.check_row("Shading", "shading")
                self.number_row("Shading strength", "shading_strength", 0, 2, 0.1)
                ttk.Button(self.props, text="Fit circle to the background's disc",
                           command=self.circle_to_background).pack(anchor="w", pady=(4, 0))
                ttk.Button(self.props, text="Save shape…", command=self.save_shape).pack(anchor="w", pady=(4, 0))
            self.colour_rows()
            self.mask_rows()
            self.number_row("Opacity", "opacity", 0, 1, 0.05)
            self.check_row("Visible", "visible")
        finally:
            self._building_props = False

    def _bind_var(self, var, attr, conv, rebuild=False):
        def write(*_):
            if self._building_props:
                return
            layer = self.layer()
            try:
                value = conv(var.get())
            except (ValueError, tk.TclError):
                return
            if getattr(layer, attr) != value:
                geo = self.geometry(layer) if attr in ("font", "font_size", "stretch_x", "stretch_y") else None
                setattr(layer, attr, value)
                if geo is not None and self.geometry(layer) is not None:        # these keep the centre
                    fim.place_centre(layer, *geo[:2], self.renderer.geometry)
                    self.sync_vars(layer, ["x", "y"])
                self.layer_changed(rebuild=rebuild)
        var.trace_add("write", write)

    def row(self, label):
        r = ttk.Frame(self.props)
        r.pack(fill="x", pady=1)
        ttk.Label(r, text=label, width=24).pack(side="left")
        return r

    def entry_row(self, label, attr):
        var = tk.StringVar(value=getattr(self.layer(), attr))
        ttk.Entry(self.row(label), textvariable=var).pack(side="left", fill="x", expand=True)
        self._bind_var(var, attr, str)

    def number_row(self, label, attr, lo, hi, step, conv=float):
        var = tk.StringVar(value=f"{getattr(self.layer(), attr):g}")
        ttk.Spinbox(self.row(label), from_=lo, to=hi, increment=step, textvariable=var, width=9).pack(side="left")
        self._bind_var(var, attr, conv)
        setattr(self, f"_var_{attr}", var)

    def transform_rows(self):
        self.number_row("X", "x", -500, 500, 1)
        self.number_row("Y", "y", -500, 500, 1)
        self.number_row("Scale", "scale", 0.05, 8, 0.05, positive)
        self.stretch_rows()
        self.number_row("Angle (°)", "angle", -180, 180, 1)

    def stretch_rows(self):
        self.number_row("Stretch width", "stretch_x", 0.05, 8, 0.05, positive)
        self.number_row("Stretch height", "stretch_y", 0.05, 8, 0.05, positive)
        self.number_row("Skew", "skew", -4, 4, 0.05)

    def text_rows(self, layer):
        ttk.Label(self.props, text="Text (Enter starts a new line)").pack(anchor="w")
        box = self.text_box = tk.Text(self.props, height=3, width=30, wrap="none", font=("Segoe UI", 10))
        box.insert("1.0", layer.text)
        box.pack(fill="x", pady=(0, 3))

        def write(event=None):
            if not box.edit_modified():
                return
            box.edit_modified(False)
            if box.get("1.0", "end-1c") != layer.text:
                self.set_text(layer, box.get("1.0", "end-1c"))
        box.edit_modified(False)
        box.bind("<<Modified>>", write)
        names = layer_art.fonts()
        var = tk.StringVar(value=layer.font)
        ChoiceBox(self.row("Font"), values=list(names), textvariable=var, width=22).pack(
            side="left", fill="x", expand=True)

        def installed(name):
            if name not in names:
                raise ValueError(name)
            return name
        self._bind_var(var, "font", installed)
        self.number_row("Font size (px)", "font_size", 4, 200, 1, positive)
        self.colour_row("Text colour", "color")
        self.choice_row("Align lines", "align", ("left", "center", "right"))

    def set_text(self, layer, text):
        """Change the text, holding its top and the edge (or centre) the lines are aligned to."""
        old = self.geometry(layer)
        layer.text = text
        new = self.geometry(layer)
        if old is not None and new is not None:
            grown = new[2] - old[2], new[3] - old[3]
            shift = fim.frame_matrix(layer, old) @ (
                grown[0] * {"left": 0.5, "right": -0.5}.get(layer.align, 0), grown[1] / 2)
            fim.place_centre(layer, old[0] + shift[0], old[1] + shift[1], self.renderer.geometry)
            self.sync_vars(layer, ["x", "y"])
        self.layer_changed()

    def draw_rows(self):
        ttk.Checkbutton(self.props, text="Draw in the preview (Shift: straight, right-click: remove)",
                        variable=self.draw_mode, command=self.draw_toggled).pack(anchor="w")
        self.colour_row("Pen colour", "color")
        self.number_row("Pen width (px)", "line_width", 0.25, 60, 0.5, positive)
        r = ttk.Frame(self.props)
        r.pack(fill="x", pady=2)
        ttk.Button(r, text="Use pen for all lines", command=self.restyle_drawing).pack(side="left")
        ttk.Button(r, text="Clear lines", command=self.clear_drawing).pack(side="left", padx=4)

    def draw_toggled(self):
        if self.draw_mode.get():
            self.mask_mode.set(False)
        self.schedule_render()

    def mask_toggled(self):
        if self.mask_mode.get():
            self.draw_mode.set(False)
        self.schedule_render()

    def restyle_drawing(self):
        w, h = self.canvas_size()
        self.record()
        fim.restyle_strokes(self.layer(), (h, w), self.renderer.geometry)
        self.layer_changed(rebuild=True)
        self.record()

    def clear_drawing(self):
        self.record()
        self.layer().strokes = []
        self.layer_changed(rebuild=True)
        self.record()

    def mask_rows(self):
        box = ttk.LabelFrame(self.props, text="Mask (hide parts without erasing)", padding=4)
        box.pack(fill="x", pady=(6, 2))
        ttk.Checkbutton(box, text="Paint mask in the preview (left hides, right reveals)", variable=self.mask_mode,
                        command=self.mask_toggled).pack(anchor="w")
        r = ttk.Frame(box)
        r.pack(fill="x", pady=1)
        ttk.Label(r, text="Brush size (px)", width=22).pack(side="left")
        ttk.Spinbox(r, from_=0.5, to=60, increment=0.5, textvariable=self.brush, width=7).pack(side="left")
        r = ttk.Frame(box)
        r.pack(fill="x", pady=2)
        ttk.Button(r, text="Clear mask", command=self.clear_mask).pack(side="left")
        ttk.Button(r, text="Invert mask", command=self.invert_mask).pack(side="left", padx=4)
        layer = self.layer()
        follow = tk.BooleanVar(value=layer.mask_relative)
        r = ttk.Frame(box)
        r.pack(fill="x", pady=1)
        ttk.Label(r, text="Mask follows").pack(side="left")
        for value, text in ((True, "the layer"), (False, "the background")):
            ttk.Radiobutton(r, text=text, value=value, variable=follow,
                            command=lambda: self.mask_follow(follow.get())).pack(side="left", padx=(6, 0))
        for attr, text in (("mask_outline", "Outline the cut edge (off: clean cut)"),
                           ("mask_soft", "Soft (anti-aliased) cut edge")):
            var = tk.BooleanVar(value=getattr(layer, attr))
            ttk.Checkbutton(box, text=text, variable=var).pack(anchor="w")
            self._bind_var(var, attr, bool)

    def clear_mask(self):
        layer = self.layer()
        if layer is not None and layer.mask:
            layer.mask = ""
            self.layer_changed()

    def mask_follow(self, relative):
        """Relative: the mask moves and resizes with the layer. Fixed: it stays on the background."""
        layer = self.layer()
        if layer is None or layer.mask_relative == relative:
            return
        w, h = self.canvas_size()
        try:
            fim.set_mask_relative(layer, relative, (h, w), self.geometry(layer))
        except ValueError as exc:
            messagebox.showerror("Mask", str(exc), parent=self)
            self.build_props()
            return
        self.layer_changed()

    def invert_mask(self):
        layer = self.layer()
        if layer is None:
            return
        w, h = self.canvas_size()
        try:
            fim.invert_mask(layer, (h, w), self.geometry(layer))
        except ValueError as exc:
            messagebox.showerror("Mask", str(exc), parent=self)
            return
        self.layer_changed()

    def outline_rows(self):
        self.check_row("Outline", "outline")
        self.number_row("Outline width (px)", "outline_width", 0.25, 8, 0.25)
        self.number_row("Outline strength", "outline_strength", 0, 2, 0.05)
        self.check_row("Cast shadow", "shadow", rebuild=True)
        if self.layer().shadow:
            self.number_row("Shadow offset X (px)", "shadow_x", -50, 50, 0.5)
            self.number_row("Shadow offset Y (px)", "shadow_y", -50, 50, 0.5)
            self.number_row("Shadow blur (px)", "shadow_blur", 0, 20, 0.25)
            self.number_row("Shadow opacity", "shadow_opacity", 0, 1, 0.05)
            self.colour_row("Shadow colour", "shadow_color")

    def colour_rows(self):
        box = ttk.LabelFrame(self.props, text="Colour", padding=4)
        box.pack(fill="x", pady=(6, 2))
        parent, self.props = self.props, box
        try:
            self.number_row("Hue shift (°)", "hue", -180, 180, 5)
            self.colour_row("Tint colour", "tint_color")
            self.number_row("Tint strength", "tint_strength", 0, 1, 0.05)
        finally:
            self.props = parent

    def colour_row(self, label, attr):
        layer = self.layer()
        r = self.row(label)
        swatch = tk.Label(r, width=4, background=getattr(layer, attr), relief="groove")
        swatch.pack(side="left")

        def choose():
            rgb = colorchooser.askcolor(getattr(layer, attr), parent=self, title=label)[1]
            if rgb:
                setattr(layer, attr, rgb)
                swatch.configure(background=rgb)
                self.layer_changed()
        ttk.Button(r, text="Pick…", command=choose).pack(side="left", padx=6)

    def check_row(self, label, attr, rebuild=False):
        var = tk.BooleanVar(value=getattr(self.layer(), attr))
        ttk.Checkbutton(self.props, text=label, variable=var).pack(anchor="w")
        self._bind_var(var, attr, bool, rebuild)

    def choice_row(self, label, attr, values):
        var = tk.StringVar(value=getattr(self.layer(), attr))
        ttk.Combobox(self.row(label), values=values, textvariable=var, state="readonly", width=20).pack(side="left")
        self._bind_var(var, attr, str)

    def dynamic_row(self, layer):
        if not self.batch_type():
            return
        var = tk.BooleanVar(value=layer.dynamic)

        def toggled():
            if var.get() and any(l is not layer for l in self.comp.dynamic_layers(layer.kind)):
                messagebox.showinfo("Dynamic layers", f"A batch can have only one dynamic {layer.kind} layer.", parent=self)
                var.set(False)
                return
            layer.dynamic = var.get()
            self.layer_changed(rebuild=True)
            self.update_batch()
        ttk.Checkbutton(self.props, text="Dynamic (filled in per tag in a batch)", variable=var,
                        command=toggled).pack(anchor="w")

    def tag_row(self, layer):
        var = tk.StringVar(value=layer.tag)
        box = ChoiceBox(self.row("Country"), values=self._tag_choices, textvariable=var, width=22)
        box.pack(side="left", fill="x", expand=True)
        box.configure(state="disabled" if layer.dynamic else "normal")

        def write(*_):
            if not self._building_props and var.get() in {c.code for c in self._tag_choices}:
                layer.tag = var.get()
                if layer.kind == "shape":
                    layer.states = []
                self.layer_changed()
        var.trace_add("write", write)

    def ideology_row(self):
        values = [Choice("ruling", "Starting ruling party")] + [Choice(i, i) for i in self.data.ideologies()]
        var = tk.StringVar(value=self.layer().ideology)
        ChoiceBox(self.row("Ideology"), values=values, textvariable=var, width=22).pack(side="left")
        self._bind_var(var, "ideology", str)

    def fill_row(self, layer):
        var = tk.StringVar(value=layer.fill)
        r = self.row("Fill")
        for value, text in (("country", "Country colour"), ("custom", "Custom"), ("flag", "Flag")):
            ttk.Radiobutton(r, text=text, value=value, variable=var).pack(side="left", padx=(0, 4))
        self._bind_var(var, "fill", str, rebuild=True)
        if layer.fill == "custom":
            r = self.row("Colour")
            swatch = tk.Label(r, width=4, background=layer.color, relief="groove")
            swatch.pack(side="left")

            def choose():
                rgb = colorchooser.askcolor(layer.color, parent=self, title="Shape colour")[1]
                if rgb:
                    layer.color = rgb
                    swatch.configure(background=rgb)
                    self.layer_changed()
            ttk.Button(r, text="Pick…", command=choose).pack(side="left", padx=6)
        if layer.fill == "flag":
            sources = [Choice("", "The shape's own country")]
            if self.batch_type():
                sources.append(Choice(fim.BATCH_TAG, "Batch tag (each generated tag)"))
            var = tk.StringVar(value=layer.fill_tag)
            ChoiceBox(self.row("Flag from"), values=sources + self._tag_choices, textvariable=var,
                      width=22).pack(side="left", fill="x", expand=True)

            def write(*_):
                if self._building_props:
                    return
                value = var.get()
                if value in ("", fim.BATCH_TAG) or value in {c.code for c in self._tag_choices}:
                    if layer.fill_tag != value:
                        layer.fill_tag = value
                        self.layer_changed()
                        self.update_batch()
            var.trace_add("write", write)
            self.ideology_row()

    def replace_image(self):
        layer = self.layer()

        def use(path):                               # same centre, shrunk to fit the icon
            geo = self.geometry(layer)
            try:
                size = self.picture_size(path)
            except (OSError, ValueError) as exc:
                messagebox.showerror("Image", str(exc), parent=self)
                return
            layer.image = path
            layer.scale, layer.x, layer.y = fim.fit_inside(size, self.canvas_size(), geo[:2] if geo else None)
            self.layer_changed(rebuild=True)
        self.choose_asset("images", use)

    def circle_to_background(self):
        layer = self.layer()
        layer.x, layer.y, layer.radius = self.background_circle()
        self.layer_changed(rebuild=True)

    # ------------------------------------------------------------ map picking
    def pick_states(self):
        layer = self.layer()

        def done(states):
            layer.states = sorted(states)
            if states:
                layer.tag = ""
            self.app.workspace.select(self.app.gfx_workspace)
            self.layer_changed(rebuild=True)
        self.app.begin_states_pick(layer.states, done)

    def clear_states(self):
        self.layer().states = []
        self.layer_changed(rebuild=True)

    # ------------------------------------------------------------ files and textures
    def refresh_folders(self, extra=()):
        kind = self.comp.icon_type
        spec = fim.icon_type(kind)
        folders = set(fim.goal_folders(self.world, kind)) if self.world else set()
        folders |= set(extra) | ({self.comp.output_folder} if self.comp.output_folder else set())
        self.folder_box.configure(values=["(root)"] + sorted(folders, key=str.casefold))
        self.output_folder.set(self.comp.output_folder or "(root)")
        self.out_frame.configure(text=f"Output folder (in {spec.root})")
        self.output_hint.set(("Icons go straight in it. " if not spec.batch else
                              "Bespoke icons go straight in it; a batch makes its group folder inside it. ")
                             + f"Sprites go to {spec.gfx}"
                             + (f", named {spec.prefix}<name>{spec.suffix}." if spec.prefix or spec.suffix else "."))

    def folder_changed(self):
        value = self.output_folder.get()
        self.comp.output_folder = "" if value == "(root)" else value
        self.record()
        self._note(f"Icons will go to {fim.output_dir(self.comp.output_folder, self.comp.icon_type)}/")

    def new_folder(self):
        name = simpledialog.askstring("New folder", f"Folder name inside {fim.icon_type(self.comp.icon_type).root} "
                                      "(letters, digits, underscores; e.g. a country tag):", parent=self)
        if not name:
            return
        try:
            name = fim.check_name(name)
        except ValueError as exc:
            messagebox.showerror("New folder", str(exc), parent=self)
            return
        self.comp.output_folder = name
        self.refresh_folders(extra=[name])
        self.record()
        self._note(f"Icons will go to {fim.output_dir(name, self.comp.icon_type)}/ "
                   "(the folder is created when you Save).")

    def choose_background(self):
        def use(path):
            self.record()
            self.comp.background = "" if path == EMPTY else path
            self.sync_all()
            self.fit_view()
        self.choose_asset(fim.icon_type(self.comp.icon_type).pool, use, allow_empty=True)

    def import_to_library(self, kind, path):
        """Reuse a library copy of the same picture, or offer to save it. Returns the path to use."""
        try:
            same = fim.library_duplicate(path)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Import", str(exc), parent=self)
            return None
        if same is not None:
            self._note(f"Already in the library as '{same.stem}' ({same.parent.name}); using that copy.")
            return str(same)
        answer = messagebox.askyesnocancel("Save to library", f"Save '{Path(path).name}' in the {kind} library "
                                           "so you can reuse it later?", parent=self)
        if answer is None:
            return None
        if not answer:
            return str(path)
        name = simpledialog.askstring("Save to library", "Name:", initialvalue=Path(path).stem, parent=self)
        if not name:
            return None
        try:
            return str(fim.library_add(kind, path, name))
        except FileExistsError:
            if messagebox.askyesno("Save to library", f"'{name}' already exists. Replace it?", parent=self):
                return str(fim.library_add(kind, path, name, replace=True))
            return None
        except (OSError, ValueError) as exc:
            messagebox.showerror("Save to library", str(exc), parent=self)
            return None

    def choose_asset(self, kind, callback, allow_empty=False):
        """Pick a library picture (thumbnails) or import a file; callback(path). Libraries are
        the folders in focus_icon_library; the window reopens on the library last used for
        this purpose (e.g. + Image remembers "characters")."""
        purpose = kind
        kinds = fim.library_kinds()
        last = self._last_library.get(purpose)
        win = tk.Toplevel(self)
        win.title("Choose " + ("a background" if kind.endswith("backgrounds") else "an image"))
        win.transient(self.winfo_toplevel())
        win.geometry("880x560")
        top = ttk.Frame(win, padding=8)
        top.pack(fill="x")
        shown = tk.StringVar(value=last if last in kinds else kind)
        query = tk.StringVar()
        ttk.Label(top, text="Library:").pack(side="left")
        libraries = ttk.Combobox(top, values=kinds, textvariable=shown, state="readonly", width=26,
                                 postcommand=lambda: libraries.configure(values=fim.library_kinds()))
        libraries.pack(side="left", padx=4)

        def new_library():
            name = simpledialog.askstring("New library", "Name of the new library (a folder in "
                                          "focus_icon_library), e.g. characters:", parent=win)
            if not name:
                return
            try:
                made = fim.new_library(name)
            except (OSError, ValueError) as exc:
                messagebox.showerror("New library", str(exc), parent=win)
                return
            libraries.configure(values=fim.library_kinds())
            shown.set(made)

        def open_folder():
            folder = fim.LIBRARY_DIR / shown.get()
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(folder)

        ttk.Button(top, text="New library…", command=new_library).pack(side="left", padx=(0, 4))
        ttk.Button(top, text="Open folder", command=open_folder).pack(side="left")
        ttk.Label(top, text="Search:").pack(side="left", padx=(12, 4))
        search = ttk.Entry(top, textvariable=query)
        search.pack(side="left", fill="x", expand=True)
        canvas = tk.Canvas(win, background="#2b2b2e", highlightthickness=0)
        bar = ttk.Scrollbar(win, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=bar.set)
        bottom = ttk.Frame(win, padding=8)
        bottom.pack(side="bottom", fill="x")
        bar.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)
        canvas.bind("<MouseWheel>", lambda e: canvas.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        state = {"chosen": None, "photos": [], "paths": {}}

        def finish(path):
            if path and path != EMPTY:
                self._last_library[purpose] = shown.get()
            win.destroy()
            if path:
                callback(path)

        def fill(*_):
            canvas.delete("all")
            state["photos"].clear()
            state["paths"].clear()
            state["chosen"] = None
            entries = [e for e in fim.library_entries(shown.get()) if query.get().casefold() in e[0].casefold()]
            cols, cw, ch = 6, 120, 120
            for i, (name, path) in enumerate(entries):
                x, y = (i % cols) * cw + 10, (i // cols) * ch + 10
                try:
                    img = fim.open_image(path)
                except (OSError, ValueError):
                    continue
                img.thumbnail((100, 88))
                tile = checker((104, 92))
                tile.alpha_composite(img, ((104 - img.width) // 2, (92 - img.height) // 2))
                photo = ImageTk.PhotoImage(tile)
                state["photos"].append(photo)
                item = canvas.create_image(x, y, anchor="nw", image=photo, tags=("tile", f"t{i}"))
                canvas.create_text(x + 52, y + 98, text=name[:18], fill="white", anchor="n", font=("Segoe UI", 8))
                state["paths"][item] = path
            canvas.configure(scrollregion=(0, 0, cols * cw + 20, (len(entries) // cols + 1) * ch + 20))

        def click(event, use=False):
            items = canvas.find_overlapping(canvas.canvasx(event.x), canvas.canvasy(event.y),
                                            canvas.canvasx(event.x), canvas.canvasy(event.y))
            hit = next((i for i in items if i in state["paths"]), None)
            if hit is None:
                return
            canvas.delete("pick")
            x0, y0, x1, y1 = canvas.bbox(hit)
            canvas.create_rectangle(x0 - 2, y0 - 2, x1 + 2, y1 + 2, outline="#ffd24d", width=2, tags="pick")
            state["chosen"] = state["paths"][hit]
            if use:
                finish(str(state["chosen"]))

        def import_file():
            path = filedialog.askopenfilename(parent=win, title="Import a picture", filetypes=IMAGE_FILES)
            if path:
                chosen = self.import_to_library(shown.get(), path)
                if chosen:
                    finish(chosen)

        canvas.bind("<Button-1>", click)
        canvas.bind("<Double-1>", lambda e: click(e, use=True))
        shown.trace_add("write", fill)
        query.trace_add("write", fill)
        ttk.Button(bottom, text="Import file…", command=import_file).pack(side="left")
        ttk.Button(bottom, text="Refresh", command=fill).pack(side="left", padx=(6, 0))
        if allow_empty:
            ttk.Button(bottom, text="Empty background", command=lambda: finish(EMPTY)).pack(side="left", padx=6)
        ttk.Button(bottom, text="Cancel", command=win.destroy).pack(side="right")
        ttk.Button(bottom, text="Use selected", command=lambda: finish(str(state["chosen"]) if state["chosen"] else None)).pack(side="right", padx=6)
        fill()
        win.grab_set()
        search.focus_set()

    def import_texture(self, kind):
        path = filedialog.askopenfilename(parent=self, title=f"Import {kind} texture", filetypes=IMAGE_FILES)
        if path:
            self.record()
            setattr(self.comp, f"{kind}_texture", path)
            self.sync_all()

    def new(self):
        if messagebox.askyesno("New composition", "Start over from the default composition?", parent=self):
            self.record()
            self.comp = fim.default_composition(self.comp.icon_type)
            self.selection = [0] if self.comp.layers else []
            self.setup_name = ""
            self.sync_all()

    def save_setup(self):
        name = simpledialog.askstring("Save setup", "Setup name (letters, digits, underscores):",
                                      initialvalue=self.setup_name, parent=self)
        if not name:
            return
        try:
            name = fim.check_name(name)
            if name in fim.setup_names() and not messagebox.askyesno("Save setup", f"Replace the setup '{name}'?", parent=self):
                return
            folder = fim.save_setup(self.comp, name)
        except (ValueError, OSError) as exc:
            messagebox.showerror("Save setup", str(exc), parent=self)
            return
        self.setup_name = name
        self.status.set(f"Setup saved to {folder.relative_to(fim.HERE.parent)}")

    def load_setup(self):
        """Lists only the setups made for the icon type being edited."""
        label = fim.icon_type(self.comp.icon_type).label
        names = fim.setup_names(self.comp.icon_type)
        if not names:
            messagebox.showinfo("Load setup", f"No saved {label.lower()} setups yet.", parent=self)
            return
        dialog = tk.Toplevel(self)
        dialog.title(f"Load setup ({label})")
        dialog.transient(self.winfo_toplevel())
        lb = tk.Listbox(dialog, height=min(12, len(names)), width=40)
        lb.pack(fill="both", expand=True, padx=8, pady=8)
        for n in names:
            lb.insert("end", n)
        lb.selection_set(0)

        def choose(event=None):
            if not lb.curselection():
                return
            name = names[lb.curselection()[0]]
            dialog.destroy()
            self.record()
            try:
                self.comp = fim.load_setup(fim.SETUP_DIR / name)
            except (ValueError, OSError, KeyError, TypeError) as exc:
                messagebox.showerror("Load setup", str(exc), parent=self)
                return
            self.setup_name = name
            self.selection = [len(self.comp.layers) - 1] if self.comp.layers else []
            self.sync_all()
            self.fit_view()
            self.status.set(f"Loaded setup {name}")
        lb.bind("<Double-1>", choose)
        ttk.Button(dialog, text="Load", command=choose).pack(pady=(0, 8))
        dialog.grab_set()

    # ------------------------------------------------------------ batch
    def filters_changed(self):
        for key, var in self.filters.items():
            setattr(self.comp, key, var.get())
        self.comp.exclude = [t.strip().upper() for t in self.exclude_text.get().replace(",", " ").split() if t.strip()]
        self.comp.include = [t.strip().upper() for t in self.include_text.get().replace(",", " ").split() if t.strip()]
        self.update_batch()
        self.schedule_render()

    def schedule_filters(self):
        if self._filter_job is not None:
            self.after_cancel(self._filter_job)
        self._filter_job = self.after(350, self._apply_typed_filters)

    def _apply_typed_filters(self):
        self._filter_job = None
        self.filters_changed()

    def update_batch(self):
        if self.data is None:
            return
        if not self.comp.is_batch:
            self._batch_tags, self._skipped = [], {}
            self.batch_info.set("No dynamic layer: Generate makes one bespoke icon.")
            self.tag_box.configure(values=self._tag_choices)
            return
        self._batch_tags, self._skipped = self.data.batch_tags(self.comp)
        reasons = {}
        for reason in self._skipped.values():
            reasons[reason] = reasons.get(reason, 0) + 1
        detail = ", ".join(f"{n} {r}" for r, n in sorted(reasons.items()))
        scope = " (only the listed tags)" if self.comp.include else ""
        self.batch_info.set(f"{len(self._batch_tags)} icons will be generated{scope}." + (f" Left out: {detail}." if detail else ""))
        choices = [c for c in self._tag_choices if c.code in set(self._batch_tags)]
        self.tag_box.configure(values=choices)
        if self.preview_tag.get() not in self._batch_tags and self._batch_tags:
            self.preview_tag.set(self._batch_tags[0])

    def step_tag(self, delta):
        tags = self._batch_tags or [c.code for c in self._tag_choices]
        if not tags:
            return
        current = self.preview_tag.get()
        i = tags.index(current) if current in tags else -1
        self.preview_tag.set(tags[(i + delta) % len(tags)])

    def current_tag(self):
        if not self.comp.is_batch:
            return None
        tag = self.preview_tag.get()
        return tag if tag in self._batch_tags else (self._batch_tags[0] if self._batch_tags else None)

    # ------------------------------------------------------------ preview
    def schedule_render(self):
        """Throttled, not debounced: while dragging, the preview keeps redrawing (about every
        frame) instead of waiting for the mouse to stop."""
        self.schedule_record()
        if self._render_job is None:
            self._render_job = self.after(RENDER_DELAY_MS, self.render_preview)

    def render_preview(self):
        self._render_job = None
        if self.renderer is None or not self.winfo_viewable():
            return
        if self.comp.background and not Path(self.comp.background).is_file():
            self.canvas.delete("all")
            self.status.set("The background file is missing; choose another (or Empty).")
            return
        if self.comp.is_batch and not self.current_tag():
            self.status.set("No tag passes the batch filters.")
            return
        try:
            img, _ = self.renderer.render(self.comp, self.current_tag())
        except (ValueError, OSError) as exc:
            self.status.set(f"Preview: {exc}")
            return
        z = self.z()
        layer = self.layer()
        if self.mask_mode.get() and layer is not None and layer.mask:
            try:
                hidden = fim.canvas_mask(layer, (img.height, img.width), self.geometry(layer))
                hidden = hidden.reshape(img.height, fim.SS, img.width, fim.SS).mean((1, 3))
                red = Image.new("RGBA", img.size, (230, 40, 40, 255))
                red.putalpha(Image.fromarray((hidden * 110).astype("uint8"), "L"))
                img = img.copy()
                img.alpha_composite(red)
            except ValueError:
                pass
        # Only the visible part (plus a margin for panning) is enlarged and sent to Tk.
        cw, ch = max(self.canvas.winfo_width(), 1), max(self.canvas.winfo_height(), 1)
        mx, my = cw * PAN_MARGIN, ch * PAN_MARGIN
        x0 = max(0, math.floor((-self.view[0] - mx) / z))
        y0 = max(0, math.floor((-self.view[1] - my) / z))
        x1 = min(img.width, math.ceil((cw + mx - self.view[0]) / z))
        y1 = min(img.height, math.ceil((ch + my - self.view[1]) / z))
        self.canvas.delete("all")
        if x0 < x1 and y0 < y1:
            left, top = self.view[0] + x0 * z, self.view[1] + y0 * z
            big = img.crop((x0, y0, x1, y1)).resize((max(1, round((x1 - x0) * z)), max(1, round((y1 - y0) * z))),
                                                     Image.NEAREST)
            view = checker(big.size, phase=(round(x0 * z), round(y0 * z)))
            view.alpha_composite(big)
            self._photo = ImageTk.PhotoImage(view)
            self.canvas.create_image(left, top, anchor="nw", image=self._photo)
        if not self.mask_mode.get() and not self.drawing():
            self.draw_handles()
        self.draw_stroke()
        problems = fim.problems(self.comp)
        single = "Bespoke icon" if self.batch_type() else fim.icon_type(self.comp.icon_type).label
        self.status.set(problems[0] if problems else (f"Previewing {self.current_tag()}" if self.comp.is_batch else single))

    # ------------------------------------------------------------ transform handles
    HANDLE = 5          # half size of a corner handle, screen pixels
    KNOB = 22           # rotation knob distance above the box, screen pixels

    def geometry(self, layer):
        try:
            return self.renderer.geometry(layer)
        except (OSError, ValueError, KeyError, AttributeError):
            return None

    def to_screen(self, point):
        z = self.z()
        return self.view[0] + point[0] * z, self.view[1] + point[1] * z

    def box(self, layer):
        """A layer's corners on the icon (clockwise from its top left), or None if it has none."""
        geo = None if layer_art.is_empty(layer) else self.geometry(layer)
        return None if geo is None else fim.layer_corners(layer, geo)

    def selection_box(self):
        """Corners round what is selected: a single layer's own box, or the box round a group
        (which turns and stretches with it during a drag)."""
        if self._drag is not None and len(self.selection) > 1:
            d = self._drag
            return d["about"] + (d["corners"] - d["about"]) @ d["matrix"].T + d.get("shift", (0, 0))
        boxes = [b for b in (self.box(l) for l in self.selected_layers() if l.visible) if b is not None]
        if not boxes or len(self.selection) == 1:
            return boxes[0] if boxes else None
        points = np.concatenate(boxes)
        (x0, y0), (x1, y1) = points.min(0), points.max(0)
        return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])

    def handles(self, box):
        """Screen points of a box's handles: corners, sides (top, right, bottom, left), knob."""
        corners = [np.array(self.to_screen(p)) for p in box]
        sides = [(corners[i] + corners[(i + 1) % 4]) / 2 for i in range(4)]
        edge = corners[1] - corners[0]
        edge = edge / max(np.hypot(*edge), 1e-6)
        return corners, sides, sides[0] + self.KNOB * np.array([edge[1], -edge[0]])

    def draw_handles(self):
        box = self.selection_box()
        if box is None:
            return
        colour = "#ffd24d"
        layer = self.layer()
        if layer is None:                               # thin boxes show what is in the group
            for other in self.selected_layers():
                inner = self.box(other) if other.visible else None
                if inner is not None:
                    self.canvas.create_polygon(*[c for p in inner for c in self.to_screen(p)], outline=colour,
                                               fill="", dash=(1, 4))
        corners, sides, knob = self.handles(box)
        self.canvas.create_polygon(*[c for p in corners for c in p], outline=colour, fill="",
                                   dash=(4, 3) if layer is None or layer.kind != "shape" else (1, 5))
        if layer is not None and layer.kind == "shape":
            centre, turns = box.mean(0), np.linspace(0, 2 * np.pi, 48, endpoint=False)
            right, down = (box[1] - box[0]) / 2, (box[3] - box[0]) / 2
            for k, dash in ((1, (4, 3)), (1 + layer.flow_out, (2, 4))):
                ring = centre + k * (np.cos(turns)[:, None] * right + np.sin(turns)[:, None] * down)
                self.canvas.create_polygon(*[c for p in ring for c in self.to_screen(p)], outline=colour, fill="",
                                           dash=dash)
            x, y = self.to_screen(centre)
            self.canvas.create_line(x - 8, y, x + 8, y, fill=colour)
            self.canvas.create_line(x, y - 8, x, y + 8, fill=colour)
        s = self.HANDLE
        self.canvas.create_line(*sides[0], *knob, fill=colour)
        self.canvas.create_oval(knob[0] - s, knob[1] - s, knob[0] + s, knob[1] + s, outline="#1d1d1f", fill=colour)
        for points, half in ((sides, s - 1), (corners, s)):
            for x, y in points:
                self.canvas.create_rectangle(x - half, y - half, x + half, y + half, outline="#1d1d1f", fill=colour)

    def covers(self, box, x, y, round_shape=False):
        """Whether a screen point is inside a box (or the ellipse in it)."""
        centre = box.mean(0)
        axes = np.column_stack([(box[1] - box[0]) / 2, (box[3] - box[0]) / 2])
        if abs(np.linalg.det(axes)) < 1e-9:
            return False
        u, v = np.linalg.solve(axes, np.array(self.icon_xy(x, y)) - centre)
        return bool(np.hypot(u, v) <= 1 if round_shape else max(abs(u), abs(v)) <= 1)

    def hit(self, x, y):
        """'rotate', 'corner<i>', 'side<i>', 'move' or None for a screen point on the selection."""
        box = self.selection_box()
        if box is None:
            return None
        corners, sides, knob = self.handles(box)
        full = self.HANDLE + 3
        if math.dist((x, y), knob) <= full:
            return "rotate"
        inside = self.covers(box, x, y)
        # small boxes keep room in the middle to grab them for moving
        reach = max(3, min(full, min(math.dist(corners[0], corners[1]), math.dist(corners[0], corners[3])) / 3)) \
            if inside else full
        parts = [(math.dist((x, y), p), f"{name}{i}") for name, points in (("corner", corners), ("side", sides))
                 for i, p in enumerate(points)]
        distance, part = min(parts)
        if distance <= reach:
            return part
        layer = self.layer()
        if layer is not None and layer.kind == "shape":
            inside = self.covers(box, x, y, round_shape=True)
        return "move" if inside else None

    def layer_at(self, x, y, among=None):
        """Index of the topmost visible layer under a screen point."""
        for index in reversed(range(len(self.comp.layers)) if among is None else sorted(among)):
            layer = self.comp.layers[index]
            box = self.box(layer) if layer.visible else None
            if box is not None and self.covers(box, x, y, layer.kind == "shape"):
                return index
        return None

    def z(self):
        try:
            return max(0.25, float(self.zoom.get()))
        except (tk.TclError, ValueError):
            return 4.0

    def zoom_to(self, new, at=None):
        """Zoom keeping the icon point under `at` (screen x, y; default: canvas centre) fixed."""
        old = self.z()
        if at is None:
            at = (self.canvas.winfo_width() / 2, self.canvas.winfo_height() / 2)
        self.view = [at[0] - (at[0] - self.view[0]) * new / old, at[1] - (at[1] - self.view[1]) * new / old]
        self.zoom.set(new)
        self.schedule_render()

    def fit_view(self):
        w, h = self.canvas_size()
        cw, chh = max(self.canvas.winfo_width(), 100), max(self.canvas.winfo_height(), 100)
        fitting = [z for z in ZOOMS if w * z <= cw - 24 and h * z <= chh - 24]
        z = fitting[-1] if fitting else ZOOMS[0]
        self.zoom.set(z)
        self.view = [(cw - w * z) / 2, (chh - h * z) / 2]
        self.schedule_render()

    def pan_start(self, event):
        self._pan = (event.x, event.y, *self.view)

    def pan_move(self, event):
        """Slide what is drawn (no re-render while dragging)."""
        if self._pan is None:
            return
        sx, sy, vx, vy = self._pan
        new = [vx + event.x - sx, vy + event.y - sy]
        self.canvas.move("all", new[0] - self.view[0], new[1] - self.view[1])
        self.view = new
        self.schedule_render()                       # fills in parts that come into view

    def release(self, event=None):
        drag, stroke = self._drag, self._stroke
        self._drag = self._pan = self._mask_last = self._stroke = None
        if stroke is not None:
            w, h = self.canvas_size()
            fim.add_stroke(self.layer(), stroke, (h, w), self.renderer.geometry)
            self.layer_changed(rebuild=True)
        elif drag is not None and drag["moved"]:
            self.schedule_render()                      # a group's box becomes upright again
        elif drag is not None and drag["part"] == "move" and len(self.selection) > 1:
            index = self.layer_at(event.x, event.y, self.selection)
            if index is not None:                       # a click without a drag picks one of the group
                self.select([index])
        self.record()

    def icon_xy(self, x, y):
        z = self.z()
        return (x - self.view[0]) / z, (y - self.view[1]) / z

    def icon_point(self, event):
        return self.icon_xy(event.x, event.y)

    # ------------------------------------------------------------ freehand lines
    def drawing(self):
        layer = self.layer()
        return self.draw_mode.get() and layer is not None and layer.kind == "draw" and layer.visible

    def stroke_motion(self, event):
        point = self.icon_point(event)
        if event.state & 1:                             # Shift: one straight line from the start
            self._stroke[1:] = [point]
        elif math.dist(point, self._stroke[-1]) * self.z() >= 1.5:
            self._stroke.append(point)
        self.draw_stroke()

    def draw_stroke(self):
        """The line being drawn, over the preview until the button is released."""
        self.canvas.delete("stroke")
        layer = self.layer()
        if self._stroke is None or layer is None:
            return
        points = self._stroke if len(self._stroke) > 1 else self._stroke * 2
        self.canvas.create_line(*[c for p in points for c in self.to_screen(p)], fill=layer.color, tags="stroke",
                                width=max(1, layer.line_width * self.z()), capstyle="round", joinstyle="round")

    def right_press(self, event):
        if not self.drawing():
            self.mask_press(event, hide=False)
            return
        w, h = self.canvas_size()
        self.record()
        if self._stroke is None and fim.remove_stroke(self.layer(), *self.icon_point(event), 3 / self.z(), (h, w),
                                                      self.renderer.geometry):
            self.layer_changed(rebuild=True)
            self.record()

    def mask_press(self, event, hide=True):
        if not self.mask_mode.get() or self.layer() is None:
            return False
        self.record()
        self._mask_last = None
        self.mask_stroke(event, hide)
        return True

    def mask_stroke(self, event, hide=True):
        layer = self.layer()
        if not self.mask_mode.get() or layer is None:
            return
        x, y = self.icon_point(event)
        w, h = self.canvas_size()
        try:
            radius = max(0.25, float(self.brush.get()) / 2)
        except (tk.TclError, ValueError):
            radius = 2
        try:
            fim.paint_mask(layer, (h, w), x, y, radius, hide, self._mask_last, self.geometry(layer))
        except ValueError as exc:
            self.status.set(str(exc))
            return
        self._mask_last = (x, y)
        self.draw_brush(event)
        self.schedule_render()

    def draw_brush(self, event):
        self.canvas.delete("brush")
        try:
            size = self.layer().line_width if self.drawing() else float(self.brush.get())
        except (tk.TclError, ValueError):
            return
        r = size / 2 * self.z()
        self.canvas.create_oval(event.x - r, event.y - r, event.x + r, event.y + r, outline="#ff6060", tags="brush")

    def press(self, event):
        self.canvas.focus_set()
        if self.mask_press(event, hide=True):
            return
        self.record()
        if self.drawing():
            self._stroke = [self.icon_point(event)]
            self.draw_stroke()
            return
        part = self.hit(event.x, event.y)
        if event.state & 0x5 and part in (None, "move"):    # Shift or Ctrl: add or remove a layer
            index = self.layer_at(event.x, event.y)
            if index is not None:
                self.select(set(self.selection) ^ {index})
            return
        if part is None:                               # click selects the topmost layer under the cursor
            index = self.layer_at(event.x, event.y)
            if index is not None:
                self.select([index])
                part = "move"
        if part is None:                               # empty space: pan the view
            self._drag = None
            self.pan_start(event)
            return
        self._drag = self.grab(part, self.icon_point(event), (event.x, event.y))

    def grab(self, part, point=(0, 0), screen=(0, 0)):
        """What a drag starts from; every step is worked out from here, so nothing drifts."""
        corners = self.selection_box()
        layers = [(l, copy.deepcopy(l), self.geometry(l)) for l in self.selected_layers()]
        return {"part": part, "point": np.array(point), "screen": screen, "moved": False, "corners": corners,
                "layers": [row for row in layers if row[2] is not None],
                "about": corners.mean(0), "matrix": np.eye(2)}

    def motion(self, event):
        if self.mask_mode.get():
            self.mask_stroke(event, hide=True)
            return
        if self._stroke is not None:
            self.stroke_motion(event)
            return
        if self._pan is not None:
            self.pan_move(event)
            return
        d = self._drag
        if d is None:
            return
        if not d["moved"] and math.dist((event.x, event.y), d["screen"]) < 3:
            return                                     # still a click
        d["moved"] = True
        point = np.array(self.icon_point(event))
        if len(self.selection) == 1:
            self.drag_layer(d, point, bool(event.state & 1))
        else:
            self.drag_group(d, point, bool(event.state & 1))
        self.schedule_render()

    @staticmethod
    def pull(d, point, about):
        """How far the grabbed corner or side is pulled away from `about` (1 = not at all)."""
        i, corners = int(d["part"][-1]), d["corners"]
        handle = corners[i] if d["part"].startswith("corner") else (corners[i] + corners[(i + 1) % 4]) / 2
        arm = handle - about
        return max(0.01, float((handle + point - d["point"] - about) @ arm / max(arm @ arm, 1e-9)))

    @staticmethod
    def opposite(d):
        i, corners = (int(d["part"][-1]) + 2) % 4, d["corners"]
        return corners[i] if d["part"].startswith("corner") else (corners[i] + corners[(i + 1) % 4]) / 2

    @staticmethod
    def turned(d, point):
        centre = d["corners"].mean(0)
        a, b = d["point"] - centre, point - centre
        return math.degrees(math.atan2(-b[1], b[0]) - math.atan2(-a[1], a[0]))

    def drag_layer(self, d, point, shift):
        """One layer: corners keep the proportions, sides stretch along the layer's own axes.
        The opposite corner or side stays put; a shape stays centred on its circle."""
        layer, start, geo = d["layers"][0]
        part, shape = d["part"], layer.kind == "shape"
        centre = np.array(geo[:2])
        if part == "move":
            step = 0.5 if shape else 1
            layer.x = round((start.x + point[0] - d["point"][0]) / step) * step
            layer.y = round((start.y + point[1] - d["point"][1]) / step) * step
        elif part == "rotate":
            attr = "rotation" if shape else "angle"
            new = (getattr(start, attr) + self.turned(d, point) + 180) % 360 - 180
            setattr(layer, attr, round(new / 15) * 15 if shift else round(new, 1))
        else:
            about = centre if shape else self.opposite(d)
            factor = self.pull(d, point, about)
            if part.startswith("side"):
                attr = "stretch_y" if part[-1] in "02" else "stretch_x"
                new = max(0.02, round(getattr(start, attr) * factor, 3))
            elif shape:
                attr, new = "radius", max(2.0, round(start.radius * factor * 2) / 2)
            else:
                attr, new = "scale", max(0.02, round(start.scale * factor, 3))
            setattr(layer, attr, new)
            fim.place_centre(layer, *(about + (centre - about) * new / getattr(start, attr)), self.renderer.geometry)
        self.sync_vars(layer, ["x", "y", "scale", "radius", "stretch_x", "stretch_y", "angle", "rotation"])

    def drag_group(self, d, point, shift):
        """Several layers change as one picture: positions, sizes, outlines and shadows together."""
        part = d["part"]
        if part == "move":
            dx, dy = (round(float(v)) for v in point - d["point"])
            for layer, start, _ in d["layers"]:
                layer.x, layer.y = start.x + dx, start.y + dy
            d["about"], d["matrix"] = d["corners"].mean(0), np.eye(2)
            d["shift"] = (dx, dy)
            return
        if part == "rotate":
            turn = self.turned(d, point)
            self.transform_group(d, fim.turn_matrix(round(turn / 15) * 15 if shift else turn), d["corners"].mean(0))
            return
        about = self.opposite(d)
        factor = max(self.pull(d, point, about), self.smallest(d))
        if part.startswith("corner"):
            self.transform_group(d, np.eye(2) * factor, about, factor)
        else:
            self.transform_group(d, np.diag((1, factor) if part[-1] in "02" else (factor, 1)), about)

    @staticmethod
    def smallest(d):
        """Smallest resize factor that leaves every layer of the group usable."""
        return min(1.0, max([0.05] + [2 / s.radius if s.kind == "shape" else 0.02 / s.scale
                                      for _, s, _ in d["layers"]]))

    def transform_group(self, d, matrix, about, uniform=1.0):
        d["matrix"], d["about"] = matrix, about
        for layer, start, geo in d["layers"]:
            fim.transform_layer(layer, start, geo, matrix, about, self.renderer.geometry, uniform)

    def sync_vars(self, layer, attrs):
        self._building_props = True
        for attr in attrs:
            var = getattr(self, f"_var_{attr}", None)
            if var is not None:
                try:
                    var.set(f"{getattr(layer, attr):g}")
                except tk.TclError:
                    pass
        self._building_props = False

    def hover(self, event):
        if self.mask_mode.get() or self.drawing():
            self.draw_brush(event)
            if str(self.canvas.cget("cursor")) != "crosshair":
                self.canvas.configure(cursor="crosshair")
            return
        self.canvas.delete("brush")
        part = self.hit(event.x, event.y)
        cursor = {"move": "fleur", "rotate": "exchange", None: ""}.get(part, "sizing")
        if part and part.startswith("side"):
            (x0, y0), (x1, y1) = self.opposite({"part": part, "corners": self.selection_box()}), \
                self.opposite({"part": f"side{(int(part[-1]) + 2) % 4}", "corners": self.selection_box()})
            cursor = "sb_h_double_arrow" if abs(x1 - x0) >= abs(y1 - y0) else "sb_v_double_arrow"
        if str(self.canvas.cget("cursor")) != cursor:
            self.canvas.configure(cursor=cursor)

    def wheel(self, event):
        up = event.delta > 0
        if not event.state & 0x5:                      # plain wheel: zoom about the cursor
            levels = list(ZOOMS)
            z = self.z()
            new = next((l for l in levels if l > z + 1e-6), levels[-1]) if up else \
                next((l for l in reversed(levels) if l < z - 1e-6), levels[0])
            if new != z:
                self.zoom_to(new, (event.x, event.y))
            return
        layer = self.layer()
        if self.mid_drag():
            return
        if len(self.selection) > 1:
            if self.selection_box() is not None:
                d = self.grab("wheel")
                if event.state & 1:
                    self.transform_group(d, fim.turn_matrix(2 if up else -2), d["about"])
                else:
                    factor = max(1.05 if up else 1 / 1.05, self.smallest(d))
                    self.transform_group(d, np.eye(2) * factor, d["about"], factor)
                self.schedule_render()
            return
        if layer is None or layer.kind == "image" and not layer.image:
            return
        if event.state & 1:
            attr = "rotation" if layer.kind == "shape" else "angle"
            setattr(layer, attr, max(-180, min(180, getattr(layer, attr) + (2 if up else -2))))
        elif layer.kind == "shape":
            layer.radius = max(2, layer.radius + (0.5 if up else -0.5))
            attr = "radius"
        else:
            layer.scale = max(0.05, round(layer.scale + (0.05 if up else -0.05), 2))
            attr = "scale"
        self.sync_vars(layer, [attr])
        self.schedule_render()

    # ------------------------------------------------------------ contact sheet
    def contact_sheet(self):
        if not self.comp.is_batch or not self._batch_tags:
            messagebox.showinfo("Contact sheet", "Add a dynamic layer to see a batch.", parent=self)
            return
        win = tk.Toplevel(self)
        win.title(f"Contact sheet: {len(self._batch_tags)} icons")
        win.geometry("1100x760")
        canvas = tk.Canvas(win, background="#2b2b2e", highlightthickness=0)
        bar = ttk.Scrollbar(win, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)
        canvas.bind("<MouseWheel>", lambda e: canvas.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        photos = []
        win._photos = photos
        tags = list(self._batch_tags)
        cell_w, cell_h, cols = 130, 118, 8

        def step(i=0):
            if i >= len(tags) or not win.winfo_exists():
                return
            tag = tags[i]
            try:
                img, _ = self.renderer.render(self.comp, tag)
            except (ValueError, OSError):
                img = Image.new("RGBA", (100, 88), (90, 30, 30, 255))
            photo = ImageTk.PhotoImage(img)
            photos.append(photo)
            x, y = (i % cols) * cell_w + 10, (i // cols) * cell_h + 10
            item = canvas.create_image(x, y + 14, anchor="nw", image=photo)
            canvas.create_text(x, y, anchor="nw", text=tag, fill="white")
            canvas.tag_bind(item, "<Button-1>", lambda e, t=tag: self.preview_tag.set(t))
            canvas.configure(scrollregion=(0, 0, cols * cell_w + 20, (i // cols + 1) * cell_h + 20))
            win.after(1, step, i + 1)
        step()

    # ------------------------------------------------------------ generation
    def generate(self, outside=False):
        """Into the mod (drafts written by Save) or, with outside, into
        legacy_of_kattail_painter/painter_data/generated_icons/<name>/ (written immediately)."""
        if self.renderer is None:
            return
        problems = fim.problems(self.comp)
        if problems:
            messagebox.showerror("Generate", "\n".join(problems), parent=self)
            return
        if self.comp.icon_type == "portrait":
            self.generate_portrait(outside)
        elif self.comp.is_batch:
            self.generate_batch(outside)
        else:
            self.generate_bespoke(outside)

    def _confirm_outside(self, sprites):
        docs = self.world.docs
        used = fim.sprite_collisions(self.world, sprites)
        gfx = fim.icon_type(self.comp.icon_type).gfx
        used |= {n for n in sprites if n.lower() in {m.lower() for m in fim.sprite_names(docs.text(gfx))}}
        return not used or messagebox.askyesno(
            "Generate outside the mod", f"{len(used)} of these sprite names already exist in the mod; copying the "
            "result in would replace them. Continue?", parent=self)

    def _confirm_replacement(self, items, stale_prefix=""):
        """Ask before replacing existing sprites/icons. Returns None (cancel) or whether to
        also remove the group's sprites for tags not in this batch."""
        sprites = [(s, p) for s, p in items]
        spec = fim.icon_type(self.comp.icon_type)
        plan = fim.plan_replacement(self.world, sprites, stale_prefix, spec.gfx, spec.shine)
        drop_stale = False
        if plan["stale"]:
            shown = ", ".join(plan["stale"][:12]) + (" …" if len(plan["stale"]) > 12 else "")
            drop_stale = messagebox.askyesno(
                "Generate", f"This group already has {len(plan['stale'])} icons for tags that are not in this batch:\n"
                f"{shown}\n\nRemove them too (sprites and icon files)?", parent=self)
            if not drop_stale:
                plan = fim.plan_replacement(self.world, sprites, "", spec.gfx, spec.shine)
        lines = []
        if plan["replaced"]:
            names = ", ".join(plan["replaced"][:12]) + (" …" if len(plan["replaced"]) > 12 else "")
            lines.append(f"{len(plan['replaced'])} existing icon(s) with these names will be replaced:\n{names}")
        for path, names in plan["elsewhere"].items():
            lines.append(f"Their old definitions in {path} will be removed: " + ", ".join(names[:12]))
        if plan["deletes"]:
            files = "\n".join(plan["deletes"][:10]) + ("\n…" if len(plan["deletes"]) > 10 else "")
            lines.append(f"{len(plan['deletes'])} old icon file(s) nothing uses any more will be deleted:\n{files}")
        if lines and not messagebox.askyesno(
                "Replace existing icons?", "\n\n".join(lines) + "\n\nNothing is written until Save (with backups); "
                "Undo reverts it.", parent=self):
            return None
        return drop_stale

    def _deliver(self, items, outside, name, stale_prefix="", assign=None):
        """items: (sprite, texture path, image); assign: code of an existing focus / idea /
        decision / category to point at the (single) sprite. Returns where they went."""
        if outside:
            folder = fim.write_outside(items, name, self.comp.icon_type)
            return f"Wrote {len(items)} icons and their .gfx to {folder.relative_to(fim.HERE.parent)}"
        docs = self.world.docs
        spec = fim.icon_type(self.comp.icon_type)
        plan = fim.plan_replacement(self.world, [(s, p) for s, p, _ in items], stale_prefix, spec.gfx, spec.shine)
        script = fim.assign_icon(self.world, self.comp.icon_type, assign, items[0][0]) if assign else None
        with docs.grouped():                        # one undo step; written by Save
            for _, path, image in items:
                docs.stage_bytes(path, fim.tga_bytes(image))
            for path, text in plan["other_text"].items():
                docs.replace(path, text)
            docs.replace(spec.gfx, plan["own_text"])
            for path in plan["deletes"]:
                docs.stage_bytes(path, None)
            if script:
                docs.replace(script[0], script[1])
        extra = []
        if script:
            thing = fim.ASSIGN_THING[self.comp.icon_type]
            self._assigned_note = (f"Assigned to {thing} {assign} in {script[0]} "
                                   f"(was {script[2] or 'none'}; the old sprite is kept)")
            extra.append(f"assigned to {assign}")
        if plan["replaced"]:
            extra.append(f"{len(plan['replaced'])} replaced")
        if plan["deletes"]:
            extra.append(f"{len(plan['deletes'])} old icon files removed")
        self.app._status(f"Staged {len(items)} focus icons" + (f" ({', '.join(extra)})" if extra else "")
                         + "; Save writes them.")
        return f"Staged {len(items)} icons" + (f" ({', '.join(extra)})" if extra else "") + " (press Save to write them)"

    @staticmethod
    def _dump(folder: Path, name: str, image: Image.Image):
        folder.mkdir(parents=True, exist_ok=True)
        image.save(folder / f"{name}.png")
        (folder / f"{name}.dds").write_bytes(fim.dds_bytes(image))

    def generate_bespoke(self, outside=False):
        spec = fim.icon_type(self.comp.icon_type)
        title = f"Bespoke {spec.label.lower()} icon" + (" (outside the mod)" if outside else "")
        prompt = ("Sprite name (e.g. LOK_develop_chalsace):" if not spec.prefix else
                  f"Technology name (e.g. lok_fusion_reactor); the sprite becomes {spec.prefix}<name>{spec.suffix}:"
                  if self.comp.icon_type == "tech" else
                  f"Name (e.g. KUS_new_spirit); the sprite becomes {spec.prefix}<name>{spec.suffix}:")
        initial = "LOK_" if not spec.prefix else ""
        assign = None
        if outside:
            name = simpledialog.askstring(title, prompt, initialvalue=initial, parent=self)
        else:
            answer = self.ask_bespoke(title, prompt, initial)
            name, assign = answer if answer else (None, None)
        if not name:
            return
        named = assign if self.comp.icon_type in fim.NAMED_TARGETS else None
        if named:                                   # the sprite name already applies it
            name, assign = named, None
        try:
            sprite, path = fim.bespoke_output(name, self.comp.output_folder, self.comp.icon_type)
            if outside:
                if not self._confirm_outside([sprite]):
                    return
            elif self._confirm_replacement([(sprite, path)]) is None:
                return
            img, shapes = self.renderer.render(self.comp, None, dumps=True)
            where = self._deliver([(sprite, path, img)], outside, sprite, assign=assign)
        except (ValueError, OSError) as exc:
            messagebox.showerror("Generate", str(exc), parent=self)
            return
        for index, shape in shapes.items():
            suffix = "" if len(shapes) == 1 else f"_layer{index + 1}"
            self._dump(fim.SHAPE_DUMP_DIR / sprite, sprite + suffix, shape)
        note = (f"Now the icon of {fim.ASSIGN_THING[self.comp.icon_type]} {named}" if named else
                self._assigned_note if assign else self.usage_hint(sprite))
        self.status.set(where + ". " + note)

    def generate_portrait(self, outside=False):
        """A portrait pair (large icon + generated small one) through the character store, or,
        outside the mod, both images and their sprites in generated_icons/<name>/."""
        try:
            img, _ = self.renderer.render(self.comp, None)
        except (ValueError, OSError) as exc:
            messagebox.showerror("Generate portrait", str(exc), parent=self)
            return
        if outside:
            name = simpledialog.askstring(
                "Portrait (outside the mod)", "Name (e.g. KUS_Mira_Volkova); the sprites become "
                "GFX_portrait_<name> and GFX_portrait_<name>_Small:", parent=self)
            if not name:
                return
            try:
                (large, large_path), (small, small_path) = fim.portrait_outputs(name)
                if not self._confirm_outside([large, small]):
                    return
                folder = fim.write_outside([(large, large_path, img),
                                            (small, small_path, generate_small_portrait(img))], name, "portrait")
            except (ValueError, OSError) as exc:
                messagebox.showerror("Generate portrait", str(exc), parent=self)
                return
            self.status.set(f"Wrote the portrait pair and its .gfx to {folder.relative_to(fim.HERE.parent)}")
            return
        store = self.app.character_store
        key = PortraitTargetDialog(self, store).ask()
        if key is None:
            return
        dialog = PortraitDialog(self, store, key=key or None, large_image=img, art_source=fim.PORTRAIT_CREDIT)
        self.wait_window(dialog)
        if dialog.result:
            what = "replaced" if key else "created"
            self.status.set(f"Portrait pair {dialog.result} {what} (Save writes it).")
            self.app._status(f"Portrait pair {dialog.result} {what}; Save writes it.")

    def ask_bespoke(self, title, prompt, initial):
        """(name, code of the thing to assign it to or None), or None on Cancel."""
        kind = self.comp.icon_type
        return BespokeDialog(self, title, prompt, initial, kind, fim.assignment_targets(self.world, kind)).ask()

    def usage_hint(self, sprite):
        """How the game refers to the sprite for this icon type."""
        kind = self.comp.icon_type
        spec = fim.icon_type(kind)
        base = sprite[len(spec.prefix):len(sprite) - len(spec.suffix)]
        return {"tech": f"The game uses it for the technology {base} (any one with that name)",
                "focus": f"In the focus: icon = {sprite}",
                "idea": f"In the idea: picture = {base}",
                "decision": f"In the decision: icon = {base}",
                "decision_category": f"In the category: icon = {base}"}[kind]

    def generate_batch(self, outside=False):
        title = f"Batch {fim.icon_type(self.comp.icon_type).label.lower()} icons" + (" (outside the mod)" if outside else "")
        group = simpledialog.askstring(title, "Group name (folder and sprite prefix, e.g. invade_1, attack_2, diplo):",
                                       initialvalue="attack_1", parent=self)
        if not group:
            return
        try:
            outputs = fim.batch_outputs(group, self._batch_tags, self.comp.output_folder, self.comp.icon_type)
        except ValueError as exc:
            messagebox.showerror("Generate", str(exc), parent=self)
            return
        if not outputs:
            messagebox.showerror("Generate", "No tag passes the batch filters.", parent=self)
            return
        stale_prefix = ""
        if outside:
            if not self._confirm_outside([s for _, s, _ in outputs]):
                return
        else:
            prefix = fim.icon_type(self.comp.icon_type).prefix + f"LOK_{group}_"
            drop = self._confirm_replacement([(s, p) for _, s, p in outputs], prefix)
            if drop is None:
                return
            stale_prefix = prefix if drop else ""
        dynamic_shape = next((i for i, l in enumerate(self.comp.layers) if l.kind == "shape" and l.dynamic), None)
        win = tk.Toplevel(self)
        win.title(f"Generating {group}")
        win.transient(self.winfo_toplevel())
        label = tk.StringVar(value="Starting…")
        ttk.Label(win, textvariable=label, width=50).pack(padx=12, pady=(12, 4))
        bar = ttk.Progressbar(win, maximum=len(outputs), length=360)
        bar.pack(padx=12, pady=4)
        cancelled = []
        ttk.Button(win, text="Cancel", command=lambda: cancelled.append(True)).pack(pady=(4, 12))
        made, failed, dumps = [], [], {}

        def step(i=0):
            if cancelled or not win.winfo_exists():
                if win.winfo_exists():
                    win.destroy()
                self.status.set("Generation cancelled; nothing was written.")
                return
            if i < len(outputs):
                tag, sprite, path = outputs[i]
                label.set(f"{tag} ({i + 1}/{len(outputs)})")
                bar["value"] = i + 1
                try:
                    img, shapes = self.renderer.render(self.comp, tag, dumps=dynamic_shape is not None)
                    made.append((sprite, path, img))
                    if dynamic_shape is not None and dynamic_shape in shapes:
                        dumps[tag] = shapes[dynamic_shape]
                except (ValueError, OSError) as exc:
                    failed.append(f"{tag}: {exc}")
                win.after(1, step, i + 1)
                return
            win.destroy()
            where = "Nothing generated."
            if made:
                try:
                    where = self._deliver(made, outside, group, stale_prefix)
                except (ValueError, OSError) as exc:
                    messagebox.showerror("Generate", str(exc), parent=self)
                    return
                for tag, shape in dumps.items():
                    self._dump(fim.SHAPE_DUMP_DIR / group, tag, shape)
            message = where + "."
            if failed:
                message += f"\n\n{len(failed)} failed:\n" + "\n".join(failed[:15])
            messagebox.showinfo(title, message, parent=self)
            self.status.set(where)
        win.after(1, step)
