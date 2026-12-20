"""State setup > Localized names: the selected state's default names and every name list's
version of them, plus the Name lists dialog. The model is state_names_model.py."""
from __future__ import annotations

import re
import tkinter as tk
from tkinter import ttk, messagebox

import state_names_model as snm

GREY = "#8a8a8a"


def shown(text):
    """Loc text for display (colour codes stripped, escaped quotes plain)."""
    return re.sub("[§\x15].", "", text).replace('\\"', '"')


class HintEntry(ttk.Frame):
    """An entry whose empty state shows a grey hint (what the game shows instead)."""

    def __init__(self, master, value="", hint="", width=28):
        super().__init__(master)
        self.var = tk.StringVar(value=value)
        self.hint = hint
        self.entry = tk.Entry(self, width=width, relief="solid", borderwidth=1)
        self.entry.pack(fill="x", expand=True)
        self._normal = self.entry.cget("foreground")
        self._hinting = False
        self.entry.bind("<FocusIn>", self._focus_in)
        self.entry.bind("<FocusOut>", self._focus_out)
        self._show()

    def _show(self):
        self.entry.delete(0, "end")
        if self.var.get() or not self.hint:
            self._hinting = False
            self.entry.configure(foreground=self._normal)
            self.entry.insert(0, self.var.get())
        else:
            self._hinting = True
            self.entry.configure(foreground=GREY)
            self.entry.insert(0, self.hint)

    def _focus_in(self, _=None):
        if self._hinting:
            self._hinting = False
            self.entry.delete(0, "end")
            self.entry.configure(foreground=self._normal)

    def _focus_out(self, _=None):
        self.var.set(self.entry.get().strip())
        self._show()

    def get(self):
        return self.var.get() if self._hinting else self.entry.get().strip()

    def set(self, value):
        self.var.set(value)
        self._show()


class LocalizedNamesPanel(ttk.Frame):
    """Shown under the state title in State setup while "Localized names" is ticked."""

    def __init__(self, master, app, names: snm.StateNames, wrap=380):
        super().__init__(master)
        self.app, self.names, self.wrap = app, names, wrap
        self.sid = None
        self.fields = {}            # (box id, key) -> (HintEntry, original text)
        self.body = ttk.Frame(self)
        self.body.pack(fill="x")
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(6, 0))
        ttk.Button(bar, text="Apply names", command=self.apply).pack(side="left", fill="x", expand=True)
        ttk.Button(bar, text="Name lists…", command=self.open_lists).pack(side="left", padx=(6, 0))
        ttk.Label(self, text="An empty field shows the grey text in game: the default name, or the list's "
                             "pattern. Copies follow default names automatically. Apply stages the loc and "
                             "the regenerated rename effects (one Undo step); Save writes them.",
                  foreground="#555", wraplength=wrap).pack(anchor="w", pady=(4, 0))

    def show(self, sid):
        self.sid = sid
        for w in self.body.winfo_children():
            w.destroy()
        self.fields.clear()
        if sid is None:
            ttk.Label(self.body, text="Click a state on the map.").pack(anchor="w")
            return
        try:
            groups = self.names.rows(sid)
        except (ValueError, OSError) as exc:
            ttk.Label(self.body, text=f"Cannot read the name lists: {exc}", foreground="#a00",
                      wraplength=self.wrap).pack(anchor="w")
            return
        if len(groups) == 1:
            ttk.Label(self.body, text="No name lists yet: use Name lists… to make one.",
                      foreground="#555").pack(anchor="w")
        for lst, rows in groups:
            if lst == "Default":
                box_id, title = "Default", "Default names"
            else:
                box_id = lst.id
                title = f"{lst.label} ({lst.id})" + (" · pattern" if lst.state_pattern or lst.vp_pattern else "")
            frame = ttk.LabelFrame(self.body, text=title, padding=(6, 2))
            frame.pack(fill="x", pady=(0, 6))
            frame.columnconfigure(1, weight=1)
            for r, row in enumerate(rows):
                ttk.Label(frame, text=row.label).grid(row=r, column=0, sticky="w", padx=(0, 6), pady=1)
                if lst == "Default":
                    entry = HintEntry(frame, shown(row.value), "")
                    original = shown(row.value)
                else:
                    value = shown(row.value) if row.explicit else ""
                    hint = (shown(row.pattern) + "  (pattern)") if row.pattern else (shown(row.default) + "  (default)")
                    entry = HintEntry(frame, value, hint)
                    original = value
                entry.grid(row=r, column=1, sticky="ew", pady=1)
                self.fields[(box_id, row.key)] = (entry, original)

    def refresh(self):
        if self.sid is not None and self.winfo_ismapped():
            self.show(self.sid)

    def changes(self):
        out = {}
        for (box, key), (entry, original) in self.fields.items():
            text = entry.get()
            if text != original:
                out.setdefault(box, {})[key] = text.replace('"', '\\"').replace('\\\\"', '\\"')
        return out

    def apply(self):
        if self.sid is None:
            return
        self.focus_set()                     # commits the field being typed in
        changes = self.changes()
        if not changes:
            self.app._status("No name changed.")
            return
        try:
            self.names.set_names(self.sid, changes)
        except (ValueError, OSError) as exc:
            messagebox.showerror("Localized names", str(exc), parent=self)
            return
        count = sum(len(v) for v in changes.values())
        self.app._sync()
        self.show(self.sid)
        self.app._status(f"Staged {count} name change{'s' if count != 1 else ''} for state {self.sid} "
                         "and regenerated the rename effects; Save writes them.")

    def open_lists(self):
        dialog = NameListsDialog(self, self.names)
        self.wait_window(dialog)
        self.app._sync()
        self.show(self.sid)


class NameListsDialog(tk.Toplevel):
    COLUMNS = (("label", "Name", 110), ("id", "Suffix", 80), ("effect", "Effect", 180),
               ("flag", "Flag", 160), ("vps", "VPs", 40), ("pattern", "Pattern", 220), ("count", "Names", 60))

    def __init__(self, master, names: snm.StateNames):
        super().__init__(master)
        self.names = names
        self.title("Name lists")
        self.transient(master.winfo_toplevel())
        self.geometry("920x360")
        body = ttk.Frame(self, padding=10)
        body.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(body, columns=[c for c, _, _ in self.COLUMNS[1:]], show="tree headings",
                                 selectmode="browse", height=8)
        self.tree.heading("#0", text=self.COLUMNS[0][1])
        self.tree.column("#0", width=self.COLUMNS[0][2])
        for key, text, width in self.COLUMNS[1:]:
            self.tree.heading(key, text=text)
            self.tree.column(key, width=width, stretch=key == "pattern")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda e: self.edit())
        bar = ttk.Frame(body)
        bar.pack(fill="x", pady=(8, 0))
        for text, command in (("New list…", self.new), ("Edit…", self.edit), ("Move up", lambda: self.move(-1)),
                              ("Move down", lambda: self.move(1)), ("Delete…", self.delete)):
            ttk.Button(bar, text=text, command=command).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="Close", command=self.destroy).pack(side="right")
        ttk.Label(body, text="Each list has separate state and VP files in localisation/english/geography/"
                             "<folder>/ and one rename effect in "
                             "LOK_rename_state_effects.txt. Changes are staged; Save writes them.",
                  foreground="#555", wraplength=880).pack(anchor="w", pady=(6, 0))
        self.fill()

    def fill(self, select=None):
        self.tree.delete(*self.tree.get_children())
        facts = self.names.facts()
        for lst in self.names.lists():
            count = len(self.names.resolve(lst, None, facts))
            pattern = " / ".join(p for p in (lst.state_pattern, lst.vp_pattern) if p)
            self.tree.insert("", "end", iid=lst.id, text=lst.label,
                             values=(lst.id, lst.effect, lst.flag, "yes" if lst.vps else "no", pattern, count))
        if select and self.tree.exists(select):
            self.tree.selection_set(select)

    def selected(self):
        sel = self.tree.selection()
        return self.names.get(sel[0]) if sel else None

    def _run(self, action, select=None):
        try:
            action()
        except (ValueError, OSError) as exc:
            messagebox.showerror("Name lists", str(exc), parent=self)
            return False
        self.fill(select)
        return True

    def new(self):
        form = ListForm(self, None)
        self.wait_window(form)
        if form.result:
            self._run(lambda: self.names.add_list(form.result), form.result.id)

    def edit(self):
        lst = self.selected()
        if lst is None:
            return
        form = ListForm(self, lst)
        self.wait_window(form)
        if form.result:
            if form.result.effect != lst.effect:
                refs = self.names.references(lst.effect)
                if refs and not messagebox.askyesno(
                        "Rename effect", f"{lst.effect} is called in:\n" + "\n".join(refs[:12])
                        + "\n\nThose calls are not renamed. Rename the effect anyway?", parent=self):
                    return
            self._run(lambda: self.names.update_list(lst.id, form.result), lst.id)

    def move(self, offset):
        lst = self.selected()
        if lst is not None:
            self._run(lambda: self.names.move_list(lst.id, offset), lst.id)

    def delete(self):
        lst = self.selected()
        if lst is None:
            return
        refs = self.names.references(lst.effect)
        warn = (f"\n\n{lst.effect} is still called in:\n" + "\n".join(refs[:12]) +
                "\nThose calls would break.") if refs else ""
        if messagebox.askyesno("Delete name list", f"Delete {lst.label}: its files {lst.state_path} and {lst.vp_path} and its effect "
                               f"{lst.effect}?{warn}\n\nStaged until Save (with backups); Undo reverts it.",
                               parent=self):
            self._run(lambda: self.names.delete_list(lst.id))


class ListForm(tk.Toplevel):
    """New / edit one name list. result: NameList or None."""

    def __init__(self, master, lst: snm.NameList | None):
        super().__init__(master)
        self.title("New name list" if lst is None else f"Edit {lst.label}")
        self.transient(master)
        self.resizable(False, False)
        self.result = None
        self.new = lst is None
        lst = lst or snm.NameList("", "", "", "")
        self.vars = {k: tk.StringVar(value=getattr(lst, k)) for k in ("label", "id", "effect", "flag",
                                                                      "state_pattern", "vp_pattern")}
        self.vps = tk.BooleanVar(value=lst.vps)
        body = ttk.Frame(self, padding=10)
        body.pack(fill="both")
        labels = (("label", "Name (shown in the painter)"), ("id", "Loc suffix (e.g. KTZ)"),
                  ("effect", "Rename effect"), ("flag", "State flag"),
                  ("state_pattern", "State pattern (optional)"), ("vp_pattern", "VP pattern (optional)"))
        for r, (key, text) in enumerate(labels):
            ttk.Label(body, text=text).grid(row=r, column=0, sticky="w", pady=2)
            e = ttk.Entry(body, textvariable=self.vars[key], width=36)
            e.grid(row=r, column=1, sticky="ew", pady=2, padx=(8, 0))
            if key == "id" and not self.new:
                e.configure(state="disabled")
            if key == "label":
                e.focus_set()
        ttk.Checkbutton(body, text="Names victory points too", variable=self.vps).grid(
            row=len(labels), column=1, sticky="w", pady=4, padx=(8, 0))
        ttk.Label(body, text="Patterns fill every state/VP without a name of its own, including ones added "
                             "later: {id}, {hex3}, {hex4} (id in hex), {name} (default name), {name:KTZ} (that "
                             "list's name). E.g. Sector #{hex3}.", foreground="#555", wraplength=420).grid(
            row=len(labels) + 1, column=0, columnspan=2, sticky="w", pady=(4, 0))
        bar = ttk.Frame(body)
        bar.grid(row=len(labels) + 2, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(bar, text="Cancel", command=self.destroy).pack(side="right")
        ttk.Button(bar, text="OK", command=self.ok).pack(side="right", padx=6)
        if self.new:
            self.vars["label"].trace_add("write", self._suggest)
        self.bind("<Escape>", lambda e: self.destroy())
        self.bind("<Return>", lambda e: self.ok())
        self.grab_set()

    def _suggest(self, *_):
        slug = re.sub(r"[^a-z0-9]+", "_", self.vars["label"].get().lower()).strip("_")
        if slug:
            self.vars["effect"].set(f"rename_state_{slug}")
            self.vars["flag"].set(f"state_name_{slug}")
            if not self.vars["id"].get() or self.vars["id"].get() == getattr(self, "_auto_id", ""):
                self._auto_id = slug.upper()[:12]
                self.vars["id"].set(self._auto_id)

    def ok(self):
        v = {k: var.get().strip() for k, var in self.vars.items()}
        lst = snm.NameList(v["id"], v["label"], v["effect"], v["flag"], self.vps.get(),
                           v["state_pattern"], v["vp_pattern"])
        try:
            snm.check_list(lst)
        except ValueError as exc:
            messagebox.showerror("Name list", str(exc), parent=self)
            return
        self.result = lst
        self.destroy()
