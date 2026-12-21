"""Substates sidebar and modal editors."""
import re
import tkinter as tk
from tkinter import ttk, messagebox, colorchooser
from copy import deepcopy
from collections import Counter
import substates as sub
from model import colour

MODE = 'Substates'


def label(s):
    return re.sub(r'\u00a7.', '', s)


def form(parent, title, fields, apply):
    win = tk.Toplevel(parent)
    win.title(title)
    win.transient(parent)
    variables = {}
    win.columnconfigure(1, weight=1)
    for row, (key, initial, options) in enumerate(fields):
        ttk.Label(win, text=key).grid(row=row, column=0, sticky='w', padx=8, pady=5)
        v = variables[key] = tk.StringVar(win, initial)
        if options == 'color':
            def choose(v=v):
                result = colorchooser.askcolor(v.get(), parent=win)[1]
                if result:
                    v.set(result)
            widget = ttk.Button(win, textvariable=v, command=choose)
        elif options:
            widget = ttk.Combobox(win, textvariable=v, values=options, state='readonly', width=42)
        else:
            widget = ttk.Entry(win, textvariable=v, width=48)
        widget.grid(row=row, column=1, padx=8, pady=5, sticky='ew')

    def accept():
        try:
            apply(*(v.get().strip() for v in variables.values()))
        except (ValueError, KeyError) as exc:
            messagebox.showerror(title, str(exc), parent=win)
            return
        win.destroy()
    ttk.Button(win, text='Apply to draft', command=accept).grid(column=1, pady=10)
    win.bind('<Escape>', lambda e:win.destroy())
    win.grab_set()
    win.wait_window()


class Controls(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app, self.world = app, app.world
        self.view = tk.StringVar(self, MODE)
        self.tag = tk.StringVar(self)
        self.event = tk.StringVar(self, 'Acquisition')
        self.flags = tk.StringVar(self)
        self.group = tk.StringVar(self, 'All families')
        self.kind = tk.StringVar(self, 'All types')
        self.foreign = tk.BooleanVar(self)
        self.world.sub_view = (MODE, '', 'Acquisition', '')
        for col in range(2):
            self.columnconfigure(col, weight=1)
        def combo(row, col, var, opts):
            box = ttk.Combobox(self, values=opts, width=15, textvariable=var, state='readonly')
            box.grid(row=row,column=col,sticky='ew',pady=2)
            box.bind('<<ComboboxSelected>>', self.change)
            return box
        combo(0,0,self.view,[MODE,'Families','Types','Expansion','Scripted'])
        self.country = combo(0,1,self.tag,['']+sorted(app.world.countries))
        self.groups = combo(1,0,self.group,[])
        self.kinds = combo(1,1,self.kind,[])
        for n,(name,fn) in enumerate([('Families',self.families),('Types',self.types),
                                       ('Expansion rules',self.rules),('New procedural',lambda:self.definition(True,True))]):
            ttk.Button(self,text=name,command=fn).grid(row=2+n//2,column=n%2,sticky='ew')
        self.preview = combo(4,0,self.event,['Acquisition','Control'])
        self.flagbox = ttk.Entry(self,textvariable=self.flags,width=15)
        self.flagbox.grid(row=4,column=1,sticky='ew')
        self.flagbox.bind('<Return>',self.change)
        self.allow = ttk.Checkbutton(self,text='Allow foreign states',variable=self.foreign)
        self.allow.grid(row=5,column=0,sticky='w')
        ttk.Button(self,text='Retire ID',command=self.retire).grid(row=5,column=1,sticky='ew')
        self.note = ttk.Label(self,wraplength=275)
        self.note.grid(row=6,column=0,columnspan=2,sticky='ew')

    def change(self, event=None):
        self.world.sub_view = self.view.get(), self.tag.get(), self.event.get(), self.flags.get()
        self.app.refresh_palette()
        self.app.refresh_map()
        self.app._status()

    def entries(self):
        data,names,types,colors,loc,_ = sub.read(self.world)
        groups = ['All families']+[f"{int(k)*100:03d} {v['name']}" for k,v in data['families'].items()]
        kinds = ['All types']+sorted(set(types.values()))
        for box,var,opts in [(self.groups,self.group,groups),(self.kinds,self.kind,kinds)]:
            box.configure(values=opts)
            if var.get() not in opts:
                var.set(opts[0])
        expansion = self.view.get() == 'Expansion'
        for widget in (self.preview,self.flagbox):
            widget.grid() if expansion else widget.grid_remove()
        self.allow.grid_remove() if expansion or self.view.get()=='Scripted' else self.allow.grid()
        self.note.configure(text=('Choose a country, then paint its future plan. Activation requires a scripted effect.' if self.view.get()=='Scripted' else 'Choose acquiring country. Enter simulated flags separated by spaces, press Enter. Click to inspect.'
                                  if expansion else 'Left paints, right clears, Shift samples. Blank country shows all.'))
        counts = Counter(v[0] for v in sub.assignments(self.world).values())
        rows = [(-1,'Restore automatic', (70,75,85)),(0,'Direct administration',(135,135,135))]
        for i,name in sorted(names.items()):
            family = sub.family(data,i)
            tags = family['tags']
            if i in data['retired'] or (self.tag.get() and tags and self.tag.get() not in tags):
                continue
            if self.group.get()!=groups[0] and self.group.get().split(' ',1)[1]!=family['name']:
                continue
            if self.kind.get()!=kinds[0] and self.kind.get()!=types.get(i):
                continue
            status = ' [estate]' if 100<=i<200 else ''
            if i not in types or i>=100 and i not in colors:
                status += ' [incomplete]'
            rows.append((i,f'{label(name)} ({counts[i]}){status}',colors.get(i,colour(i))))
        if self.app.paint_selection.get(MODE) not in {row[0] for row in rows}:
            self.app.paint_selection.pop(MODE,None)
        return rows

    def retire(self):
        i = self.app.paint_selection.get(MODE)
        data, names, *_ = sub.read(self.world)
        if i not in names or 100<=i<200:
            messagebox.showinfo(MODE,'Select a managed substate.',parent=self)
            return
        if not messagebox.askyesno(MODE,f'Retire {i} from painting? Its definition stays available to external scripts. The ID will remain reserved.',parent=self):
            return
        data = deepcopy(data)
        data['retired'].append(i)
        try:
            sub.save(self.world,data)
        except ValueError as exc:
            messagebox.showerror(MODE,'Check assignments and rules first. '+str(exc),parent=self)
            return
        self.change()

    def families(self):
        data = deepcopy(sub.read(self.world)[0])
        groups = data['families']
        choices = {f"{int(k)*100:03d}–{int(k)*100+99:03d} {v['name']}":k for k,v in groups.items()}
        def choose(item):
            block = choices.get(item,str(max(map(int,groups))+1))
            old = groups.get(block,dict(name='',tags=[]))
            def apply(name,tags):
                tags = tags.upper().split()
                if not name or not set(tags)<=self.world.countries.keys() or any(
                        v['name']==name for k,v in groups.items() if k!=block):
                    raise ValueError('Enter a unique name and valid space-separated tags.')
                groups[block] = dict(name=name,tags=tags)
                sub.save(self.world,data)
                self.change()
            form(self,'Family '+block+'00',[('Name',old['name'],None),('Countries (blank = any)',' '.join(old['tags']),None)],apply)
        form(self,'Families',[('ID block','New family',['New family',*choices])],choose)

    def types(self):
        loc = sub.read(self.world)[4]
        keys = sorted(k[14:] for k in loc if k.startswith('substate_type_') and not k.endswith(('_desc','fallback')))
        def choose(key):
            new = key=='New type'
            prefix = 'substate_type_'+key
            def apply(code,name,desc):
                if new and 'substate_type_'+code in loc:
                    raise ValueError('Type already exists.')
                sub.edit_type(self.world,code,name,desc)
                self.change()
            form(self,'Type',[('ID','' if new else key,None if new else [key]),
                              ('Name with colour codes',loc.get(prefix,''),None),
                              ('Description',loc.get(prefix+'_desc',''),None)],apply)
        form(self,'Types',[('Type','New type',['New type',*keys])],choose)

    def definition(self, create=False, procedural=False):
        data,names,types,colors,loc,_ = sub.read(self.world)
        i = self.app.paint_selection.get(MODE)
        if not create and (i not in names or 100<=i<200):
            messagebox.showinfo(MODE,'Select a managed substate. Noble estates are protected.',parent=self)
            return
        if not create:
            procedural = i<100
        groups = {f"{int(k)*100:03d} {v['name']}":int(k) for k,v in data['families'].items()
                  if k!='1' and (procedural or k!='0')}
        kinds = sorted(k[14:] for k in loc if k.startswith('substate_type_') and not k.endswith(('_desc','fallback')))
        if 'noble_family' in kinds:
            kinds.remove('noble_family')
        default = self.group.get() if create else next(k for k,b in groups.items()
                    if b==int(data['links'].get(str(i),i//100)))
        if default not in groups:
            default = next(iter(groups))
        if create:
            i = None
        fields = [('Family',default,list(groups) if create or procedural else [default]),
                  ('Type',types.get(i,kinds[0]),kinds),
                  ('Country override',' '.join(data['restrictions'].get(str(i),[])),None),
                  ('Description',loc.get('substate_id_desc_'+str(i),''),None)]
        if not procedural:
            fields += [('Name',names.get(i,''),None),('Colour','#%02x%02x%02x'%colors.get(i,colour(len(names))), 'color')]
        def apply(group,kind,tags,desc,name='',color='#808080'):
            block = groups[group]
            ident = i or sub.allocate(self.world,block,procedural)
            sub.edit(self.world,ident,block,kind,name,desc,tuple(bytes.fromhex(color[1:])),tags.upper().split())
            self.app.paint_selection[MODE] = ident
            self.group.set('All families')
            self.kind.set('All types')
            if self.view.get()!='Scripted': self.tag.set('')
            self.app.palette_search.set('')
            self.change()
        form(self,'Substate '+str(i or '(automatic ID)'),fields,apply)

    def rules(self):
        tag = self.tag.get()
        if not tag:
            messagebox.showinfo(MODE,'Select a country in the top right dropdown first.',parent=self)
            return
        data,names,*_ = sub.read(self.world)
        data = deepcopy(data)
        win = tk.Toplevel(self)
        win.title(tag+' · Ordered rules')
        event = tk.StringVar(win,'Control' if 'Control/'+tag in data['rules'] else 'Acquisition')
        box = ttk.Combobox(win,textvariable=event,values=list(sub.EVENTS),state='readonly')
        box.pack(fill='x')
        ttk.Label(win,text='First match wins. Acquisition runs after Control on owner change.').pack()
        listing = tk.Listbox(win,width=70,height=10,exportselection=False)
        listing.pack(fill='both',expand=True)
        targets = {f'{i} {label(name)}':i for i,name in sorted(names.items())
                   if not 100<=i<200 and i not in data['retired']}
        targets['0 Direct administration'] = 0
        def rules():
            return data['rules'].setdefault(event.get()+'/'+tag,[])
        def refresh(*args):
            listing.delete(0,'end')
            for kind,arg,i in rules():
                listing.insert('end',f'{kind} {arg} → {i} {label(names.get(i,"Direct administration"))}')
        def action(op):
            if not listing.curselection() and op!='Add':
                return
            items = rules()
            n = len(items) if op=='Add' else listing.curselection()[0]
            if op in ('Add','Edit'):
                kind,arg,i = items[n] if n<len(items) else ('Always','',0)
                def apply(kind,arg,target):
                    sub.condition(kind,arg,tag)
                    items[n:n+1] = [[kind,arg,targets[target]]]
                form(win,'Assignment',[('Condition',kind,['Always','Core','States','Flag','No flag']),
                     ('Tag, state IDs or flag',arg,None),('Target',next(k for k,v in targets.items() if v==i),list(targets))],apply)
                win.grab_set()
            elif op=='Remove':
                items.pop(n)
            else:
                j = n+(1 if op=='Down' else -1)
                if 0<=j<len(items):
                    items[n],items[j] = items[j],items[n]
                    n = j
            refresh()
            listing.selection_set(n)
        def commit():
            try:
                sub.save(self.world,data)
            except ValueError as exc:
                messagebox.showerror(MODE,str(exc),parent=win)
                return
            win.destroy()
            self.change()
        box.bind('<<ComboboxSelected>>',refresh)
        refresh()
        for op in ('Add','Edit','Up','Down','Remove'):
            ttk.Button(win,text=op,command=lambda op=op:action(op)).pack(side='left')
        ttk.Button(win,text='Apply',command=commit).pack(side='right')
        win.grab_set()

    def pick(self,pid,sid,event):
        app = self.app
        if app.pick_only or event.state & 1 or self.view.get()=='Expansion' or app.brush.get()=='Inspect':
            i,owner,why = sub.assignments(self.world)[sid]
            name = sub.read(self.world)[1].get(i,'Direct administration')
            if app.pick_only or event.state & 1:
                app.paint_selection[MODE] = i
                app.palette_search.set('')
                self.group.set('All families')
                self.kind.set('All types')
                app.refresh_palette()
            self.note.configure(text=f'{owner} · State {sid} · {i} {label(name)}\n{why}')
            app.drag_seen.add(sid)
            return
        target = 0 if app._building_delta < 0 else app.paint_selection.get(MODE)
        if target is None:
            app._status('Choose a substate first.')
            return
        try:
            states = self.world.paint_targets(pid,app.paint_scope.get())
        except ValueError as exc:
            app._status(str(exc))
            return
        self.pending = target
        app.drag_seen.update(states)
        app._status(f'{len(app.drag_seen)} states selected. Release to apply.')

    def finish(self):
        target = getattr(self,'pending',None)
        self.pending = None
        if target is None:
            return
        try:
            sub.paint(self.world,self.app.drag_seen,target,self.foreign.get())
            self.change()
        except ValueError as exc:
            self.app._status(str(exc))
