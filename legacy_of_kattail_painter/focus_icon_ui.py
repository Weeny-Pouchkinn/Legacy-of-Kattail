"""GFX workspace and its Focus Icon Generator (see focus_icon_model for the rules)."""
from __future__ import annotations

import copy
import math
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog, colorchooser

from PIL import Image, ImageDraw, ImageTk

import focus_icon_model as fim
from select_ui import Choice, ChoiceBox

PREVIEW_PAD = 16


def checker(size: tuple[int, int], cell: int = 8) -> Image.Image:
    img = Image.new("RGBA", size, (58, 58, 62, 255))
    draw = ImageDraw.Draw(img)
    for y in range(0, size[1], cell):
        for x in range(0, size[0], cell):
            if (x // cell + y // cell) % 2:
                draw.rectangle([x, y, x + cell - 1, y + cell - 1], fill=(72, 72, 77, 255))
    return img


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


class FocusIconGenerator(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=8)
        self.pack(fill="both", expand=True)
        self.app, self.world = app, app.world
        self.data = self.renderer = None
        self.comp = fim.default_composition()
        self.selected = 0 if self.comp.layers else None
        self.setup_name = ""
        self.preview_tag = tk.StringVar()
        self.zoom = tk.IntVar(value=4)
        self.status = tk.StringVar(value="Open this tab to load the map.")
        self.batch_info = tk.StringVar()
        self.bg_name = tk.StringVar()
        self.texture_names = {"grime": tk.StringVar(), "shading": tk.StringVar()}
        self.filters = {k: tk.BooleanVar(value=getattr(self.comp, k))
                        for k in ("exclude_space", "exclude_elongated", "land_only")}
        self.exclude_text = tk.StringVar(value=" ".join(self.comp.exclude))
        self.include_text = tk.StringVar(value=" ".join(self.comp.include))
        self._render_job = None
        self._filter_job = None
        self._photo = None
        self._drag = None
        self._batch_tags, self._skipped = [], {}
        self._tag_choices = []
        self._building_props = False
        self._build()
        self.bind("<Map>", lambda e: self.after_idle(self.refresh))

    # ------------------------------------------------------------ layout
    def _build(self):
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 6))
        for text, command in [("New", self.new), ("Load setup…", self.load_setup), ("Save setup…", self.save_setup)]:
            ttk.Button(bar, text=text, command=command).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="Generate…", command=self.generate).pack(side="left", padx=(12, 6))
        ttk.Button(bar, text="Generate outside mod…", command=lambda: self.generate(outside=True)).pack(side="left", padx=(0, 6))
        for text, command in [("Save", self.app.save), ("Undo", self.app.undo), ("Redo", self.app.redo),
                              ("Discard drafts", self.app.discard)]:
            ttk.Button(bar, text=text, command=command).pack(side="left", padx=(0, 6))
        ttk.Label(bar, textvariable=self.status, foreground="#555").pack(side="left", padx=12)

        split = ttk.Panedwindow(self, orient="horizontal")
        split.pack(fill="both", expand=True)
        scroll = ScrollFrame(split)
        split.add(scroll, weight=0)
        left = scroll.inner
        right = ttk.Frame(split, padding=(10, 0, 0, 0))
        split.add(right, weight=1)

        bg = ttk.LabelFrame(left, text="Background", padding=6)
        bg.pack(fill="x", pady=(0, 6))
        ttk.Label(bg, textvariable=self.bg_name, wraplength=330).pack(anchor="w")
        ttk.Button(bg, text="Import…", command=self.import_background).pack(anchor="w", pady=(4, 0))

        layers = ttk.LabelFrame(left, text="Layers (top first)", padding=6)
        layers.pack(fill="x", pady=(0, 6))
        self.tree = ttk.Treeview(layers, columns=("mode", "shown"), show="tree headings", height=7, selectmode="browse")
        self.tree.heading("#0", text="Layer")
        self.tree.heading("mode", text="Mode")
        self.tree.heading("shown", text="Shown")
        self.tree.column("#0", width=190)
        self.tree.column("mode", width=70, anchor="center")
        self.tree.column("shown", width=50, anchor="center")
        self.tree.pack(fill="x")
        self.tree.bind("<<TreeviewSelect>>", self.tree_selected)
        row = ttk.Frame(layers)
        row.pack(fill="x", pady=(4, 0))
        for text, command in [("+ Image…", self.add_image), ("+ Flag", self.add_flag), ("+ Shape", self.add_shape),
                              ("+ Saved shape…", self.add_saved_shape)]:
            ttk.Button(row, text=text, command=command).pack(side="left", padx=(0, 4))
        row = ttk.Frame(layers)
        row.pack(fill="x", pady=(4, 0))
        for text, command in [("Duplicate", self.duplicate_layer), ("Remove", self.remove_layer),
                              ("Up", lambda: self.move_layer(1)),
                              ("Down", lambda: self.move_layer(-1)), ("Show/Hide", self.toggle_layer)]:
            ttk.Button(row, text=text, command=command).pack(side="left", padx=(0, 4))

        self.props = ttk.LabelFrame(left, text="Layer properties", padding=6)
        self.props.pack(fill="x", pady=(0, 6))

        tex = ttk.LabelFrame(left, text="Shape textures", padding=6)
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
        zoom = ttk.Combobox(nav, values=(2, 3, 4, 5, 6, 8), textvariable=self.zoom, width=4, state="readonly")
        zoom.pack(side="left")
        zoom.bind("<<ComboboxSelected>>", lambda e: self.schedule_render())
        self.preview_tag.trace_add("write", lambda *a: self.schedule_render())

        self.canvas = tk.Canvas(right, background="#2b2b2e", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.motion)
        self.canvas.bind("<ButtonRelease-1>", lambda e: setattr(self, "_drag", None))
        self.canvas.bind("<MouseWheel>", self.wheel)
        self.canvas.bind("<Motion>", self.hover)
        ttk.Label(right, text="Click a layer to select it. Drag inside to move, a corner to resize, the round knob to "
                              "rotate (Shift snaps to 15°); a shape's square handle sets its radius. "
                              "Wheel: radius / scale, Shift+wheel: rotation.", foreground="#555",
                  wraplength=700).pack(anchor="w", pady=(4, 0))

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
        loc = self.app.character_store.localisations()
        self._tag_choices = [Choice(t, self.app.character_store.neutral_name(t, loc)) for t in self.data.all_tags()]
        self.sync_all()

    def sync_all(self):
        self.bg_name.set(Path(self.comp.background).name if self.comp.background else "No background")
        for kind in ("grime", "shading"):
            path = getattr(self.comp, f"{kind}_texture")
            self.texture_names[kind].set(Path(path).name if path else "none")
        for key, var in self.filters.items():
            var.set(getattr(self.comp, key))
        self.exclude_text.set(" ".join(self.comp.exclude))
        self.include_text.set(" ".join(self.comp.include))
        self.fill_tree()
        self.build_props()
        self.update_batch()
        self.schedule_render()

    def layer(self):
        if self.selected is None or not (0 <= self.selected < len(self.comp.layers)):
            return None
        return self.comp.layers[self.selected]

    def fill_tree(self):
        self.tree.delete(*self.tree.get_children())
        for index in reversed(range(len(self.comp.layers))):
            layer = self.comp.layers[index]
            mode = "-" if layer.kind == "image" else ("dynamic" if layer.dynamic else "fixed")
            self.tree.insert("", "end", iid=str(index), text=layer.label(),
                             values=(mode, "yes" if layer.visible else "no"))
        if self.layer() is not None:
            self.tree.selection_set(str(self.selected))

    def tree_selected(self, event=None):
        sel = self.tree.selection()
        new = int(sel[0]) if sel else None
        if new != self.selected:
            self.selected = new
            self.build_props()
            self.schedule_render()

    def layer_changed(self, rebuild=False):
        layer = self.layer()
        if layer is not None and self.tree.exists(str(self.selected)):
            mode = "-" if layer.kind == "image" else ("dynamic" if layer.dynamic else "fixed")
            self.tree.item(str(self.selected), text=layer.label(), values=(mode, "yes" if layer.visible else "no"))
        if rebuild:
            self.build_props()
        self.schedule_render()

    # ------------------------------------------------------------ layers
    def canvas_size(self):
        try:
            bg = self.renderer.image(self.comp.background) if self.renderer else fim.load_rgba(self.comp.background)
            return bg.shape[1], bg.shape[0]
        except (OSError, ValueError):
            return 100, 88

    def insert_layer(self, layer):
        index = (self.selected + 1) if self.layer() is not None else len(self.comp.layers)
        self.comp.layers.insert(index, layer)
        self.selected = index
        self.fill_tree()
        self.build_props()
        self.update_batch()
        self.schedule_render()

    def add_image(self):
        path = filedialog.askopenfilename(parent=self, title="Import layer image",
                                          filetypes=[("Images", "*.png *.dds *.tga *.jpg"), ("All files", "*.*")])
        if path:
            self.insert_layer(fim.Layer("image", name=Path(path).stem, image=path, outline=False))

    def add_flag(self):
        names = fim.template_names()
        if not names:
            messagebox.showerror("Flag templates", "No flag templates found in flag_templates.", parent=self)
            return
        w, h = self.canvas_size()
        t = fim.flag_template(names[-1] if "Flag Waving" not in names else "Flag Waving")
        self.insert_layer(fim.Layer("flag", template=t.name, x=(w - t.size[0]) // 2, y=(h - t.size[1]) // 2))

    def add_shape(self):
        w, h = self.canvas_size()
        try:
            x, y, r = fim.medallion_circle(self.renderer.image(self.comp.background))
        except (OSError, ValueError, AttributeError):
            x, y, r = w / 2, h / 2, min(w, h) * 0.3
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
        layer = self.layer()
        if layer is None:
            return
        twin = copy.deepcopy(layer)
        note = self._fit_dynamic_rule(twin)
        self.insert_layer(twin)
        self._note(note or "Layer duplicated (placed above the original).")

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
        if self.layer() is None:
            return
        del self.comp.layers[self.selected]
        self.selected = min(self.selected, len(self.comp.layers) - 1) if self.comp.layers else None
        self.fill_tree()
        self.build_props()
        self.update_batch()
        self.schedule_render()

    def move_layer(self, delta):
        i = self.selected
        if self.layer() is None or not (0 <= i + delta < len(self.comp.layers)):
            return
        layers = self.comp.layers
        layers[i], layers[i + delta] = layers[i + delta], layers[i]
        self.selected = i + delta
        self.fill_tree()
        self.schedule_render()

    def toggle_layer(self):
        layer = self.layer()
        if layer is not None:
            layer.visible = not layer.visible
            self.layer_changed(rebuild=True)

    # ------------------------------------------------------------ properties
    def build_props(self):
        for w in self.props.winfo_children():
            w.destroy()
        layer = self.layer()
        if layer is None:
            ttk.Label(self.props, text="Select or add a layer.").pack(anchor="w")
            return
        self._building_props = True
        try:
            if layer.kind == "image":
                self.entry_row("Name", "name")
                ttk.Button(self.props, text="Replace image…", command=self.replace_image).pack(anchor="w", pady=2)
                self.number_row("X", "x", -500, 500, 1)
                self.number_row("Y", "y", -500, 500, 1)
                self.number_row("Scale", "scale", 0.05, 8, 0.05)
                self.number_row("Angle (°)", "angle", -180, 180, 1)
                self.check_row("Mirror", "mirror")
                self.outline_rows()
            elif layer.kind == "flag":
                self.dynamic_row(layer)
                self.tag_row(layer)
                self.ideology_row()
                self.choice_row("Template", "template", fim.template_names())
                self.number_row("X", "x", -500, 500, 1)
                self.number_row("Y", "y", -500, 500, 1)
                self.number_row("Scale", "scale", 0.05, 8, 0.05)
                self.number_row("Angle (°)", "angle", -180, 180, 1)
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
                    self.number_row("Scale", "scale", 0.05, 8, 0.05)
                self.check_row("Mirror", "mirror")
                self.outline_rows()
                self.check_row("Grime", "grime")
                self.number_row("Grime opacity", "grime_opacity", 0, 1, 0.05)
                self.check_row("Shading", "shading")
                self.number_row("Shading strength", "shading_strength", 0, 2, 0.1)
                ttk.Button(self.props, text="Fit circle to the background's disc",
                           command=self.circle_to_background).pack(anchor="w", pady=(4, 0))
                ttk.Button(self.props, text="Save shape…", command=self.save_shape).pack(anchor="w", pady=(4, 0))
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
                setattr(layer, attr, value)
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

    def outline_rows(self):
        self.check_row("Outline and shadow", "outline")
        self.number_row("Outline width (px)", "outline_width", 0.25, 8, 0.25)
        self.number_row("Outline strength", "outline_strength", 0, 2, 0.05)

    def check_row(self, label, attr, rebuild=False):
        var = tk.BooleanVar(value=getattr(self.layer(), attr))
        ttk.Checkbutton(self.props, text=label, variable=var).pack(anchor="w")
        self._bind_var(var, attr, bool, rebuild)

    def choice_row(self, label, attr, values):
        var = tk.StringVar(value=getattr(self.layer(), attr))
        ttk.Combobox(self.row(label), values=values, textvariable=var, state="readonly", width=20).pack(side="left")
        self._bind_var(var, attr, str)

    def dynamic_row(self, layer):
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
            sources = [Choice("", "The shape's own country"), Choice(fim.BATCH_TAG, "Batch tag (each generated tag)")]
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
        path = filedialog.askopenfilename(parent=self, title="Replace layer image",
                                          filetypes=[("Images", "*.png *.dds *.tga *.jpg"), ("All files", "*.*")])
        if path:
            self.layer().image = path
            self.layer_changed()

    def circle_to_background(self):
        layer = self.layer()
        layer.x, layer.y, layer.radius = fim.medallion_circle(self.renderer.image(self.comp.background))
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
    def import_background(self):
        path = filedialog.askopenfilename(parent=self, title="Import focus background",
                                          filetypes=[("Images", "*.png *.dds *.tga"), ("All files", "*.*")])
        if path:
            self.comp.background = path
            self.sync_all()

    def import_texture(self, kind):
        path = filedialog.askopenfilename(parent=self, title=f"Import {kind} texture",
                                          filetypes=[("Images", "*.png *.dds *.tga"), ("All files", "*.*")])
        if path:
            setattr(self.comp, f"{kind}_texture", path)
            self.sync_all()

    def new(self):
        if messagebox.askyesno("New composition", "Start over from the default composition?", parent=self):
            self.comp = fim.default_composition()
            self.selected = 0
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
        names = fim.setup_names()
        if not names:
            messagebox.showinfo("Load setup", "No saved setups yet.", parent=self)
            return
        dialog = tk.Toplevel(self)
        dialog.title("Load setup")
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
            try:
                self.comp = fim.load_setup(fim.SETUP_DIR / name)
            except (ValueError, OSError, KeyError, TypeError) as exc:
                messagebox.showerror("Load setup", str(exc), parent=self)
                return
            self.setup_name = name
            self.selected = len(self.comp.layers) - 1 if self.comp.layers else None
            self.sync_all()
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
        if self._render_job is not None:
            self.after_cancel(self._render_job)
        self._render_job = self.after(40, self.render_preview)

    def render_preview(self):
        self._render_job = None
        if self.renderer is None or not self.winfo_viewable():
            return
        if not self.comp.background or not Path(self.comp.background).is_file():
            self.canvas.delete("all")
            self.status.set("Import a background.")
            return
        if self.comp.is_batch and not self.current_tag():
            self.status.set("No tag passes the batch filters.")
            return
        try:
            img, _ = self.renderer.render(self.comp, self.current_tag())
        except (ValueError, OSError) as exc:
            self.status.set(f"Preview: {exc}")
            return
        z = int(self.zoom.get())
        big = img.resize((img.width * z, img.height * z), Image.NEAREST)
        view = checker(big.size)
        view.alpha_composite(big)
        self._photo = ImageTk.PhotoImage(view)
        self.canvas.delete("all")
        self.canvas.create_image(PREVIEW_PAD, PREVIEW_PAD, anchor="nw", image=self._photo)
        self.draw_handles(z)
        problems = fim.problems(self.comp)
        self.status.set(problems[0] if problems else (f"Previewing {self.current_tag()}" if self.comp.is_batch else "Bespoke icon"))

    # ------------------------------------------------------------ transform handles
    HANDLE = 5          # half size of a corner handle, screen pixels
    KNOB = 22           # rotation knob distance above the box, screen pixels

    def geometry(self, layer):
        try:
            return self.renderer.geometry(layer)
        except (OSError, ValueError, KeyError, AttributeError):
            return None

    def to_screen(self, cx, cy, dx, dy, angle):
        """Screen point of offset (dx, dy) from the centre, rotated counter-clockwise."""
        z = int(self.zoom.get())
        t = math.radians(angle)
        x = dx * math.cos(t) + dy * math.sin(t)
        y = -dx * math.sin(t) + dy * math.cos(t)
        return PREVIEW_PAD + (cx + x) * z, PREVIEW_PAD + (cy + y) * z

    def handles(self, layer):
        """Screen positions: centre, four corners (or the radius handle) and the rotation knob."""
        geo = self.geometry(layer)
        if geo is None:
            return None
        cx, cy, w, h, angle = geo
        z = int(self.zoom.get())
        centre = self.to_screen(cx, cy, 0, 0, angle)
        if layer.kind == "shape":
            corners = [self.to_screen(cx, cy, w / 2, 0, angle)]           # radius handle on the edge
        else:
            corners = [self.to_screen(cx, cy, sx * w / 2, sy * h / 2, angle)
                       for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        knob = self.to_screen(cx, cy, 0, -h / 2 - self.KNOB / z, angle)
        top = self.to_screen(cx, cy, 0, -h / 2, angle)
        return centre, corners, knob, top, geo

    def draw_handles(self, z):
        layer = self.layer()
        if layer is None or not layer.visible:
            return
        found = self.handles(layer)
        if found is None:
            return
        centre, corners, knob, top, (cx, cy, w, h, angle) = found
        colour = "#ffd24d"
        if layer.kind == "shape":
            for r, dash in ((layer.radius, (4, 3)), (layer.radius * (1 + layer.flow_out), (2, 4))):
                self.canvas.create_oval(PREVIEW_PAD + (cx - r) * z, PREVIEW_PAD + (cy - r) * z,
                                        PREVIEW_PAD + (cx + r) * z, PREVIEW_PAD + (cy + r) * z,
                                        outline=colour, dash=dash)
            self.canvas.create_line(centre[0] - 8, centre[1], centre[0] + 8, centre[1], fill=colour)
            self.canvas.create_line(centre[0], centre[1] - 8, centre[0], centre[1] + 8, fill=colour)
        else:
            self.canvas.create_polygon(*[c for p in corners for c in p], outline=colour, fill="", dash=(4, 3))
        s = self.HANDLE
        for x, y in corners:
            self.canvas.create_rectangle(x - s, y - s, x + s, y + s, outline="#1d1d1f", fill=colour)
        self.canvas.create_line(*top, *knob, fill=colour)
        self.canvas.create_oval(knob[0] - s, knob[1] - s, knob[0] + s, knob[1] + s, outline="#1d1d1f", fill=colour)

    def hit(self, layer, x, y):
        """'rotate', 'corner<i>', 'move' or None for a screen point on the layer's handles/box."""
        found = self.handles(layer)
        if found is None:
            return None
        centre, corners, knob, _, (cx, cy, w, h, angle) = found
        reach = self.HANDLE + 3
        if math.dist((x, y), knob) <= reach:
            return "rotate"
        for i, c in enumerate(corners):
            if math.dist((x, y), c) <= reach:
                return f"corner{i}"
        z = int(self.zoom.get())
        if layer.kind == "shape":
            return "move" if math.dist((x, y), centre) <= layer.radius * z else None
        t = math.radians(angle)                       # into the layer's unrotated frame
        dx, dy = (x - centre[0]) / z, (y - centre[1]) / z
        ux = dx * math.cos(t) - dy * math.sin(t)
        uy = dx * math.sin(t) + dy * math.cos(t)
        return "move" if abs(ux) <= w / 2 and abs(uy) <= h / 2 else None

    def press(self, event):
        layer = self.layer()
        part = self.hit(layer, event.x, event.y) if layer is not None and layer.visible else None
        if part is None:                               # click selects the topmost layer under the cursor
            for index in reversed(range(len(self.comp.layers))):
                other = self.comp.layers[index]
                if other.visible and self.hit(other, event.x, event.y) == "move":
                    self.selected = index
                    self.fill_tree()
                    self.build_props()
                    self.schedule_render()
                    layer, part = other, "move"
                    break
        if part is None:
            self._drag = None
            return
        geo = self.geometry(layer)
        self._drag = {"part": part, "start": (event.x, event.y), "layer": layer, "geo": geo,
                      "x": layer.x, "y": layer.y, "scale": layer.scale, "radius": layer.radius,
                      "angle": layer.rotation if layer.kind == "shape" else layer.angle,
                      "corners": self.handles(layer)[1]}

    def motion(self, event):
        d = self._drag
        if d is None or d["layer"] is not self.layer():
            return
        layer = d["layer"]
        z = int(self.zoom.get())
        cx, cy, w, h, angle = d["geo"]
        sx, sy = d["start"]
        part = d["part"]
        changed = []
        if part == "move":
            step = 0.5 if layer.kind == "shape" else 1
            layer.x = round((d["x"] + (event.x - sx) / z) / step) * step
            layer.y = round((d["y"] + (event.y - sy) / z) / step) * step
            changed = ["x", "y"]
        elif part == "rotate":
            centre = self.to_screen(cx, cy, 0, 0, angle)
            a0 = math.degrees(math.atan2(-(sy - centre[1]), sx - centre[0]))
            a1 = math.degrees(math.atan2(-(event.y - centre[1]), event.x - centre[0]))
            new = d["angle"] + (a1 - a0)
            new = (new + 180) % 360 - 180
            new = round(new / 15) * 15 if event.state & 1 else round(new, 1)
            if layer.kind == "shape":
                layer.rotation = new
                changed = ["rotation"]
            else:
                layer.angle = new
                changed = ["angle"]
        elif layer.kind == "shape":                    # radius handle
            centre = self.to_screen(cx, cy, 0, 0, angle)
            layer.radius = max(2.0, round(math.dist((event.x, event.y), centre) / z * 2) / 2)
            changed = ["radius"]
        else:                                          # corner: uniform scale, opposite corner fixed
            i = int(part[-1])
            anchor = d["corners"][(i + 2) % 4]
            grab = d["corners"][i]
            vx, vy = grab[0] - anchor[0], grab[1] - anchor[1]
            length2 = vx * vx + vy * vy or 1
            s = max(0.05, ((event.x - anchor[0]) * vx + (event.y - anchor[1]) * vy) / length2)
            layer.scale = max(0.05, round(d["scale"] * s, 3))
            nw, nh = w / d["scale"] * layer.scale, h / d["scale"] * layer.scale
            # new centre: midpoint of the fixed corner and the moved one, back in icon pixels
            mx = anchor[0] + vx * s / 2
            my = anchor[1] + vy * s / 2
            ncx, ncy = (mx - PREVIEW_PAD) / z, (my - PREVIEW_PAD) / z
            layer.x, layer.y = round(ncx - nw / 2, 1), round(ncy - nh / 2, 1)
            changed = ["scale", "x", "y"]
        self.sync_vars(layer, changed)
        self.schedule_render()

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
        layer = self.layer()
        part = self.hit(layer, event.x, event.y) if layer is not None and layer.visible else None
        cursor = {"move": "fleur", "rotate": "exchange"}.get(part, "sizing" if part else "")
        if str(self.canvas.cget("cursor")) != cursor:
            self.canvas.configure(cursor=cursor)

    def wheel(self, event):
        layer = self.layer()
        if layer is None or layer.kind == "image" and not layer.image:
            return
        up = event.delta > 0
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
        legacy_of_kattail_painter/generated_icons/<name>/ (written immediately)."""
        if self.renderer is None:
            return
        problems = fim.problems(self.comp)
        if problems:
            messagebox.showerror("Generate", "\n".join(problems), parent=self)
            return
        if self.comp.is_batch:
            self.generate_batch(outside)
        else:
            self.generate_bespoke(outside)

    def _confirm_names(self, sprites, outside=False):
        docs = self.world.docs
        clash = fim.sprite_collisions(self.world, sprites)
        if clash and not outside:
            messagebox.showerror("Generate", "These sprite names are already used in another .gfx file:\n"
                                 + ", ".join(sorted(clash)[:20]), parent=self)
            return False
        existing = set(fim.sprite_names(docs.text(fim.GFX_FILE))) & set(sprites)
        if outside:
            used = clash | existing
            if used and not messagebox.askyesno(
                    "Generate outside the mod", f"{len(used)} of these sprite names already exist in the mod; "
                    "copying the result in would replace or clash with them. Continue?", parent=self):
                return False
            return True
        if existing and not messagebox.askyesno(
                "Generate", f"{len(existing)} of these sprites already exist in {fim.GFX_FILE}. Replace them?", parent=self):
            return False
        return True

    def _deliver(self, items, outside, name):
        """items: (sprite, texture path, image). Returns a short description of where they went."""
        if outside:
            folder = fim.write_outside(items, name)
            return f"Wrote {len(items)} icons and their .gfx to {folder.relative_to(fim.HERE.parent)}"
        docs = self.world.docs
        with docs.grouped():                        # one undo step; written by Save
            for _, path, image in items:
                docs.stage_bytes(path, fim.tga_bytes(image))
            docs.replace(fim.GFX_FILE, fim.merge_sprites(docs.text(fim.GFX_FILE), [(s, p) for s, p, _ in items]))
        self.app._status(f"Staged {len(items)} focus icons; Save writes them.")
        return f"Staged {len(items)} icons (press Save to write them)"

    @staticmethod
    def _dump(folder: Path, name: str, image: Image.Image):
        folder.mkdir(parents=True, exist_ok=True)
        image.save(folder / f"{name}.png")
        (folder / f"{name}.dds").write_bytes(fim.dds_bytes(image))

    def generate_bespoke(self, outside=False):
        title = "Bespoke focus icon" + (" (outside the mod)" if outside else "")
        name = simpledialog.askstring(title, "Sprite name (e.g. LOK_develop_chalsace):", initialvalue="LOK_", parent=self)
        if not name:
            return
        try:
            sprite, path = fim.bespoke_output(name)
            if not self._confirm_names([sprite], outside):
                return
            img, shapes = self.renderer.render(self.comp, None, dumps=True)
            where = self._deliver([(sprite, path, img)], outside, sprite)
        except (ValueError, OSError) as exc:
            messagebox.showerror("Generate", str(exc), parent=self)
            return
        for index, shape in shapes.items():
            suffix = "" if len(shapes) == 1 else f"_layer{index + 1}"
            self._dump(fim.SHAPE_DUMP_DIR / sprite, sprite + suffix, shape)
        self.status.set(where)

    def generate_batch(self, outside=False):
        title = "Batch focus icons" + (" (outside the mod)" if outside else "")
        group = simpledialog.askstring(title, "Group name (folder and sprite prefix, e.g. invade_1, attack_2, diplo):",
                                       initialvalue="attack_1", parent=self)
        if not group:
            return
        try:
            outputs = fim.batch_outputs(group, self._batch_tags)
        except ValueError as exc:
            messagebox.showerror("Generate", str(exc), parent=self)
            return
        if not outputs:
            messagebox.showerror("Generate", "No tag passes the batch filters.", parent=self)
            return
        if not self._confirm_names([s for _, s, _ in outputs], outside):
            return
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
                    where = self._deliver(made, outside, group)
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
