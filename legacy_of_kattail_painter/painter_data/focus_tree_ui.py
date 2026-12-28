"""National focus workspace. All changes go through Documents."""
import tkinter as tk
from tkinter import ttk, simpledialog, messagebox
from PIL import ImageTk
import re
from model import parse, scalar, value, walk
from select_ui import Choice, ChoiceBox
from file_layout import country_loc, tag_of
from focus_tree_model import Graph, trees, splice, fields


def button(parent,label,fn):
    def run():
        try:
            fn()
        except Exception as exc:
            messagebox.showerror('Focus Trees',str(exc),parent=parent)
    ttk.Button(parent,text=label,command=run).pack(side='left')


def box(parent,label,initial='',options=None):
    row=ttk.Frame(parent)
    row.pack(fill='x',pady=2)
    ttk.Label(row,text=label,width=21).pack(side='left')
    if options is None:
        w=ttk.Entry(row)
        w.insert(0,initial)
    else:
        w=ChoiceBox(row,values=options,allow_custom=True)
        w.set(initial)
    w.pack(fill='x',expand=True)
    return w


def area(parent,label,s,height):
    ttk.Label(parent,text=label).pack(anchor='w')
    w=tk.Text(parent,height=height,width=68,undo=True,wrap='word')
    w.insert('1.0',s)
    w.pack(fill='both',expand=True)
    return lambda:w.get('1.0','end-1c')


def identifier(k):
    if not re.fullmatch('[A-Za-z0-9_]+',k):
        raise ValueError('Expected script ID: '+k)
    return k


class FocusWorkspace(ttk.Frame):
    def __init__(self,parent,app):
        super().__init__(parent)
        self.app=app
        self.cs=app.character_store
        self.docs=app.world.docs
        self.current=None
        self.rev=-1
        self.images={}
        self.sel=set()
        self.zoom=1
        self.drag=None
        self.views={}
        top=ttk.Frame(self)
        top.pack(fill='x')
        self.tree=ChoiceBox(top,width=32)
        self.tree.pack(side='left')
        button(top,'Open',self.open)
        button(top,'New tree',self.newtree)
        self.find=ChoiceBox(top,width=32)
        self.find.pack(side='left')
        button(top,'Locate',lambda:self.locate(self.find.get()))
        button(top,'AI tasks',self.tasks)
        button(top,'Normalise anchors',self.normalise)
        bar=ttk.Frame(self)
        bar.pack(fill='x')
        button(bar,'Edit focus',self.edit)
        button(bar,'Duplicate',self.duplicate)
        button(bar,'Delete',self.delete)
        button(bar,'New child',lambda:self.create(None))
        self.source=ChoiceBox(bar,width=26)
        self.source.pack(side='left')
        for mode in ('AND','OR','Exclusive'):
            button(bar,mode,lambda m=mode:self.link(m))
        button(bar,'100%',lambda:self.scale(1))
        button(bar,'Fit',self.fit)
        self.layer=ChoiceBox(bar,width=16)
        self.layer.pack(side='left')
        button(bar,'Filter',self.draw)
        footer=ttk.Frame(self)
        footer.pack(side='bottom',fill='x')
        button(footer,'Undo',lambda:app.undo())
        button(footer,'Redo',lambda:app.redo())
        button(footer,'Save all drafts',self.save)
        self.info=ttk.Label(footer,text='Double-click to edit or create. Shift moves descendants. Middle drag pans.')
        self.info.pack(side='bottom',fill='x')
        c=self.c=tk.Canvas(self,bg='#192326',highlightthickness=0)
        c.pack(fill='both',expand=True)
        c.bind('<Button-1>',self.press)
        c.bind('<B1-Motion>',self.motion)
        c.bind('<ButtonRelease-1>',self.release)
        c.bind('<Double-1>',self.double)
        c.bind('<Button-2>',lambda e:c.scan_mark(e.x,e.y))
        c.bind('<B2-Motion>',lambda e:c.scan_dragto(e.x,e.y,gain=1))
        c.bind('<MouseWheel>',lambda e:self.scale(self.zoom*(1.2 if e.delta>0 else 1/1.2),e.x,e.y))
        c.bind('<Escape>',lambda e:self.draw())

    def save(self):
        paths=self.docs.changed
        if not paths:
            messagebox.showinfo('Save','No changed files.',parent=self)
        elif messagebox.askyesno('Save all Painter drafts','Write these drafts through Painter Save?\n\n'+'\n'.join(paths[:20])+('\n... and more' if len(paths)>20 else ''),parent=self):
            self.app.save()

    def refresh(self):
        if self.rev==self.docs.revision:
            return
        self.loc=self.cs.localisations()
        self.images.clear()
        self.index={}
        self.ids=set()
        for path in self.cs.files('common/national_focus','.txt'):
            t=self.docs.text(path)
            for i,n in enumerate(trees(t)):
                name=scalar(t,n.children,'id')
                nodes=[f for f in n.children if f.key.lower()=='focus' and f.children]
                self.ids.update(value(t,a).strip('"') for f in nodes for a in f.children if a.key.lower()=='id')
                self.index[name+' / '+path.split('/')[-1]+' #'+str(i+1)]=(path,i,len(nodes))
        self.tree.configure(values=[Choice(k,str(v[2])+' focuses') for k,v in self.index.items()])
        if self.index:
            self.tree.set(self.current if self.current in self.index else next(iter(self.index)))
            self.open()
        self.rev=self.docs.revision

    def open(self):
        name=self.tree.get()
        path,i,_=self.index[name]
        graph=Graph(self.docs.text(path),i)
        if self.current:
            self.views[self.current]=(self.zoom,self.c.canvasx(0),self.c.canvasy(0),self.sel.copy())
        self.g,self.path,self.current=graph,path,name
        choices=[Choice(k,self.loc.get(k,'')) for k in graph.nodes]
        for w in (self.find,self.source):
            w.configure(values=choices)
            w.set('')
        self.layers={k:' '.join(value(graph.text,n).split()) for k,f in graph.nodes.items()
                     for n in f.children if n.key=='allow_branch'}
        self.layer.configure(values=[Choice(k,'') for k in sorted(set(self.layers.values()))])
        if name not in self.views or self.layer.get() not in self.layers.values():
            self.layer.set('')
        self.zoom,x,y,self.sel=self.views.get(name,(1,0,0,set()))
        self.sel.intersection_update(graph.nodes)
        if name in self.views:
            self.origin(x,y)
            self.draw()
        else:
            self.draw()
            self.after_idle(self.fit)

    def origin(self,x,y):
        self.c.configure(scrollregion=(-100000,-100000,100000,100000))
        self.c.xview_moveto((x+100000)/200000)
        self.c.yview_moveto((y+100000)/200000)

    def scale(self,z,x=None,y=None):
        if x is None:
            x,y=self.c.winfo_width()/2,self.c.winfo_height()/2
        old=self.zoom
        self.zoom=max(.07,min(2,z))
        self.origin(self.c.canvasx(x)*self.zoom/old-x,self.c.canvasy(y)*self.zoom/old-y)
        self.draw()

    def fit(self):
        if not self.g.pos:
            self.origin(0,0)
            self.draw()
            return
        xs,ys=zip(*self.g.pos.values())
        w,h=self.c.winfo_width(),self.c.winfo_height()
        self.scale(min(1,w/((max(xs)-min(xs)+2)*96),h/((max(ys)-min(ys)+2)*130)))
        self.origin((min(xs)+max(xs))*48*self.zoom-w/2,(min(ys)+max(ys))*65*self.zoom-h/2)
        self.draw()

    def locate(self,k):
        x,y=self.g.pos[k]
        self.sel={k}
        self.zoom=1
        self.origin(x*96-self.c.winfo_width()/2,y*130-self.c.winfo_height()/2)
        self.layer.set('')
        self.draw()

    def draw(self):
        self.drag=None
        c,g,z=self.c,self.g,self.zoom
        c.delete('all')
        for x in range(int(c.canvasx(0)//(96*z)),int(c.canvasx(c.winfo_width())//(96*z))+1):
            c.create_line(x*96*z,c.canvasy(0)-2000,x*96*z,c.canvasy(0)+3000,fill='#223134')
        for y in range(int(c.canvasy(0)//(130*z)),int(c.canvasy(c.winfo_height())//(130*z))+1):
            c.create_line(c.canvasx(0)-2000,y*130*z,c.canvasx(0)+4000,y*130*z,fill='#223134')
        self.points={k:(x*96*z,y*130*z) for k,(x,y) in g.pos.items()
                     if not self.layer.get() or self.layers.get(k,self.layer.get())==self.layer.get()}
        for k,(x,y) in self.points.items():
            for kind in ('prerequisite','mutually_exclusive'):
                for group in g.links(k,kind):
                    for p in group:
                        if p not in self.points:
                            continue
                        a,b=self.points[p]
                        mid=(b+y)/2
                        color='#ea7668' if kind!='prerequisite' else '#efd072' if len(group)>1 else '#93aaa2'
                        c.create_line(a,b,a,mid,x,mid,x,y,fill=color,width=3 if self.sel.intersection((k,p)) else 1,
                                      dash=(5,3) if len(group)>1 else ())
        for k in sorted(self.points,key=lambda k:k in self.sel):
            x,y=self.points[k]
            tag=('node:'+k,)
            for offset in g.nodes[k].children:
                if offset.key=='offset' and offset.children:
                    ox=x+int(scalar(g.text,offset.children,'x','0'))*96*z
                    oy=y+int(scalar(g.text,offset.children,'y','0'))*130*z
                    c.create_rectangle(ox-80*z,oy-48*z,ox+80*z,oy+55*z,outline='#c599f4',dash=(4,4))
            c.create_rectangle(x-80*z,y-48*z,x+80*z,y+55*z,fill='#304448',
                               outline='#ffd16a' if k in self.sel else '#516568',tags=tag)
            icon=g.get(k,'icon')
            if z>.18:
                key=(icon,z)
                if key not in self.images:
                    if len(self.images)>1500:
                        self.images={a:b for a,b in self.images.items() if a[1]==z}
                    entries=self.cs.sprites().get(icon,[])
                    ref=entries[0]['texture'] if entries else icon
                    try:
                        im=self.cs.image(ref)
                        if im:
                            im=im.resize((max(1,int(im.width*z)),max(1,int(im.height*z))))
                        self.images[key]=ImageTk.PhotoImage(im) if im else None
                    except (OSError,ValueError):
                        self.images[key]=None
                if self.images[key]:
                    c.create_image(x,y-10*z,image=self.images[key],tags=tag)
                else:
                    c.create_text(x,y-10*z,text='?',fill='orange',tags=tag)
                title=self.loc.get(g.get(k,'text',k),k)
                c.create_text(x,y+38*z,text=title[:32],width=156*z,fill='white',tags=tag,
                              font=('Segoe UI',-max(5,int(12*z))),justify='center')
            if '# For AI Implementation' in value(g.text,g.nodes[k]):
                c.create_oval(x-6,y-6,x+6,y+6,fill='#b775ff',tags=tag)
        self.info.configure(text=f'{self.path}   {z:.0%}   '+', '.join(sorted(self.sel))+'    |    Double-click to edit/create. Ctrl selects. Shift moves branch. Middle drag pans.')

    def point(self,e):
        return round(self.c.canvasx(e.x)/(96*self.zoom)),round(self.c.canvasy(e.y)/(130*self.zoom))

    def hit(self):
        return next((t[5:] for t in self.c.gettags('current') if t.startswith('node:')),None)

    def press(self,e):
        self.c.focus_set()
        k=self.hit()
        if e.state&4 and k:
            self.sel.symmetric_difference_update({k})
        elif k not in self.sel:
            self.sel={k} if k else set()
        if e.state&1:
            while True:
                more={f for f,parents in self.g.parents.items() if self.sel.intersection(parents)}-self.sel
                if not more:
                    break
                self.sel.update(more)
        self.draw()
        self.drag=(e.x,e.y,0,0)
        self.rect=not k

    def motion(self,e):
        if self.drag:
            x,y,a,b=self.drag
            if self.rect:
                self.c.delete('rect')
                self.c.create_rectangle(self.c.canvasx(x),self.c.canvasy(y),self.c.canvasx(e.x),self.c.canvasy(e.y),outline='gold',tags='rect')
                return
            dx,dy=round((e.x-x)/(96*self.zoom)),round((e.y-y)/(130*self.zoom))
            for k in self.sel:
                self.c.move('node:'+k,(dx-a)*96*self.zoom,(dy-b)*130*self.zoom)
            self.drag=x,y,dx,dy

    def release(self,e):
        if not self.drag:
            return
        if self.rect:
            x,y,_,_=self.drag
            left,right=sorted([self.c.canvasx(x),self.c.canvasx(e.x)])
            top,bottom=sorted([self.c.canvasy(y),self.c.canvasy(e.y)])
            self.sel={k for k,(a,b) in self.points.items() if left<=a<=right and top<=b<=bottom}
            self.draw()
            return
        _,_,dx,dy=self.drag
        self.drag=None
        if self.sel and (dx or dy):
            try:
                moved={k:(x+dx,y+dy) for k,(x,y) in self.g.pos.items() if k in self.sel}
                if set(moved.values()).intersection(v for k,v in self.g.pos.items() if k not in moved):
                    if not messagebox.askyesno('Overlap','Stack focuses in the same position?',parent=self):
                        return
                self.commit(self.g.layout(moved))
            except Exception as exc:
                messagebox.showerror('Move',str(exc),parent=self)
            finally:
                self.draw()

    def double(self,e):
        self.drag=None
        hit=self.hit() or next(iter(self.sel),None)
        if hit:
            self.sel={hit}
            self.edit()
        else:
            self.create(self.point(e))

    def one(self):
        if len(self.sel)!=1:
            raise ValueError('Select one focus')
        return next(iter(self.sel))

    def link(self,mode):
        self.commit(self.g.connect(self.source.get(),self.one(),mode))

    def commit(self,text,locs=()):
        if self.docs.text(self.path)!=self.g.text:
            raise ValueError('Source changed. Reopen tree.')
        Graph(text,self.g.index)
        with self.docs.grouped():
            self.docs.replace(self.path,text)
            for path,key,s in locs:
                self.app.country_store.set_loc(path,key,s,'Focuses')
        self.app._status()
        if not locs and set(Graph(text,self.g.index).nodes)==set(self.g.nodes):
            self.rev=self.docs.revision
            self.open()
        else:
            self.refresh()

    def normalise(self):
        t=self.g.layout()
        if messagebox.askyesno('Normalise','Rewrite anchors for this tree? All base positions verified.',parent=self):
            self.commit(t)

    def newtree(self):
        name=simpledialog.askstring('New tree','Tree ID',parent=self)
        if not name:
            return
        identifier(name)
        tag=identifier(simpledialog.askstring('New tree','Country tag',parent=self) or '')
        country_loc(tag)
        if any(k.split()[0]==name for k in self.index):
            raise ValueError('Duplicate tree')
        path='common/national_focus/'+tag+'.txt'
        script=self.docs.text(path)+f'\nfocus_tree = {{\n\tid = {name}\n\tcountry = {{ factor = 0 modifier = {{ add = 10 tag = {tag} }} }}\n}}\n'
        self.docs.replace(path,script if self.docs.text(path) else script.lstrip().replace('\n','\r\n'))
        self.refresh()
        self.tree.set(next(k for k in self.index if k.split()[0]==name))
        self.open()
        self.app._status()

    def create(self,point):
        parent=self.one() if point is None else None
        name=simpledialog.askstring('New focus','Unique focus ID',parent=self)
        if not name:
            return
        identifier(name)
        if name in self.ids:
            raise ValueError('Duplicate focus ID')
        x,y=point or (0,1)
        extra=f'\n\t\tprerequisite = {{ focus = {parent} }}\n\t\trelative_position_id = {parent}' if parent else ''
        i=self.g.tree.end-1
        s=f'\n\tfocus = {{\n\t\tid = {name}\n\t\ticon = GFX_goal_generic_political_pressure\n\t\tx = {x}\n\t\ty = {y}{extra}\n\t\tcost = 5\n\t\tai_will_do = {{ factor = 1 }}\n\t}}\n'
        self.commit(splice(self.g.text,[(i,i,s)]))
        self.locate(name)
        self.edit()

    def duplicate(self):
        k=self.one()
        name=simpledialog.askstring('Duplicate','New ID (review shared effects and tooltip keys)',parent=self)
        if not name:
            return
        identifier(name)
        if name in self.ids:
            raise ValueError('Duplicate ID')
        g=self.g
        node=g.nodes[k]
        copy=value(g.text,node)
        begin=node.value_start
        changes=fields(g.text,node,{'id':name,'x':str(int(g.get(k,'x','0'))+2)})
        copy=splice(copy,[(a-begin,b-begin,v) for a,b,v in changes])
        text=splice(g.text,[(node.end,node.end,'\n\tfocus = '+copy)])
        new=Graph(text,g.index)
        if new.pos[name] in g.pos.values():
            raise ValueError('Make space two columns to the right first')
        self.commit(new.layout({name:new.pos[name]}))
        self.locate(name)
        self.edit()

    def delete(self):
        k=self.one()
        node=self.g.nodes[k]
        remaining=splice(self.g.text,[(node.start,node.end,'')])
        pattern=re.compile(r'(?<!\w)'+re.escape(k)+r'(?!\w)')
        for directory in ('common','events','history/countries'):
            for path in self.cs.files(directory,'.txt'):
                if pattern.search(remaining if path==self.path else self.docs.text(path)):
                    raise ValueError('Remove reference first: '+path)
        if messagebox.askyesno('Delete focus','Delete '+k+'? Localisation and sprites will remain.',parent=self):
            self.commit(remaining)

    def tasks(self):
        w=tk.Toplevel(self)
        w.title('For AI Implementation')
        for name,(path,i,_) in self.index.items():
            t=self.docs.text(path)
            if '# For AI Implementation' not in t:
                continue
            g=Graph(t,i)
            for k,n in g.nodes.items():
                if '# For AI Implementation' in value(t,n):
                    def jump(name=name,k=k):
                        self.tree.set(name)
                        self.open()
                        self.locate(k)
                        w.destroy()
                        self.edit()
                    ttk.Button(w,text=name+'   '+k,command=jump).pack(fill='x')

    def edit(self):
        k=self.one()
        g=self.g
        revision=self.docs.revision
        n=g.nodes[k]
        w=tk.Toplevel(self)
        w.title(k+'   |   '+self.path)
        w.transient(self.winfo_toplevel())
        w.grab_set()
        bottom=ttk.Frame(w)
        bottom.pack(side='bottom',fill='x')
        tabs=ttk.Notebook(w)
        tabs.pack(fill='both',expand=True)
        def page(title):
            f=ttk.Frame(tabs,padding=8)
            tabs.add(f,text=title)
            return f
        f=page('General')
        titlekey=g.get(k,'text',k)
        desc=g.get(k,'desc',k+'_desc')
        tag=tag_of(k) or tag_of(self.path.split('/')[-1].split('.')[0])
        home=box(f,'New localisation',tag or 'generic',[Choice(a,self.loc.get(a,'')) for a in self.app.world.country_paths]+[Choice('generic','Shared')])
        title=box(f,'Title / '+titlekey,self.loc.get(titlekey,''))
        description=area(f,'Description / '+desc,self.loc.get(desc,''),5)
        oldcost=g.get(k,'cost','10')
        days=box(f,'Duration in days',str(float(oldcost)*7))
        icons=[Choice(a,self.loc.get(a,'')) for a,v in self.cs.sprites().items() if 'goal' in v[0]['texture'].lower() or 'focus' in v[0]['path'].lower()]
        icon=box(f,'Icon',g.get(k,'icon'),icons)
        raw=page('Requirements')
        keys={'prerequisite','mutually_exclusive','available','allow_branch','bypass','ai_will_do','cancelable','cancel_if_invalid','available_if_capitulated','offset'}
        req=[a for a in n.children if a.key in keys]
        oldreq='\n'.join(g.text[a.start:a.end] for a in req)
        requirements=area(raw,'Native blocks (repeated prerequisites are AND, same block is OR)',oldreq,15)
        phases={}
        notes={}
        tips={}
        for label,key in [('Completion','completion_reward'),('Start','select_effect'),('Bypass','bypass_effect')]:
            f=page(label)
            blocks=[a for a in n.children if a.key==key]
            if len(blocks)>1:
                ttk.Label(f,text='Repeated blocks. Preserved verbatim.').pack()
                continue
            body=value(g.text,blocks[0])[1:-1] if blocks else ''
            if label=='Start':
                ttk.Label(f,text='Start effects prevent manual cancellation. Use completion preview for visible text.').pack()
            tools=ttk.Frame(f)
            tools.pack(fill='x')
            get=area(f,'Native effects in execution order',body,9)
            editor=f.winfo_children()[-1]
            phases[key]=(body,get)
            tipkeys=[value(body,a).strip('"') for _,a in walk(parse(body)) if a.key=='custom_effect_tooltip']
            tkid=next(iter(tipkeys),k+('_tt' if label=='Completion' else '_'+label.lower()+'_tt'))
            tip=box(f,'Tooltip key',tkid,[Choice(a,self.loc.get(a,'')) for a in tipkeys])
            tiptext=area(f,'Tooltip text (literal \\n for line breaks)',self.loc.get(tkid,''),3)
            tipwidget=f.winfo_children()[-1]
            tips[key]=(tip,tiptext)
            def loadtip(t=tip,b=tipwidget):
                b.delete('1.0','end')
                b.insert('1.0',self.loc.get(t.get(),''))
            button(tools,'Load tooltip',loadtip)
            button(tools,'Manage effects',lambda e=editor:self.rows(w,e))
            button(tools,'Insert effect',lambda e=editor,b=tipwidget,t=tip:self.effect(w,e,b,t))
            prefix='# For AI Implementation ['+key+'] '
            lines=[line.strip()[len(prefix):] for line in value(g.text,n).splitlines() if line.strip().startswith(prefix)]
            notes[prefix]=area(f,'For AI Implementation (saved as focus comments)','\n'.join(lines),3)

        def apply():
            if revision!=self.docs.revision or self.g is not g or self.docs.text(self.path)!=g.text:
                raise ValueError('Tree changed. Reopen focus.')
            destination='localisation/english/global/LOK_generic_l_english.yml' if home.get()=='generic' else country_loc(home.get())
            locs=[]
            def local(key,s):
                if s!=self.loc.get(key,''):
                    if key in self.loc and key not in (k,k+'_desc') and not key.startswith(k+'_'):
                        if not messagebox.askyesno('Shared localisation','Edit potentially shared '+key+'?',parent=w):
                            raise ValueError('Shared key left unchanged')
                    locs.append((destination,identifier(key),s.replace(r'\n','\n')))
            local(titlekey,title.get())
            local(desc,description())
            changes={}
            if days.get()!=str(float(oldcost)*7):
                length=float(days.get())
                if not 0<length<100000:
                    raise ValueError('Invalid days')
                changes['cost']=f'{length/7:.8g}'
            if icon.get()!=g.get(k,'icon'):
                changes['icon']=identifier(icon.get())
            bodies={key:get() for key,(_,get) in phases.items()}
            for key,(tip,get) in tips.items():
                s=get()
                if not s or s==self.loc.get(tip.get(),''):
                    continue
                tid=identifier(tip.get())
                local(tid,s.rstrip()+('' if s.rstrip().endswith(r'\n') else r'\n'))
                if not any(a.key=='custom_effect_tooltip' and value(b,a).strip('"')==tid for b in bodies.values() for _,a in walk(parse(b))):
                    if key!='completion_reward':
                        if not messagebox.askyesno('Visible preview','Add this text to the completion preview? Include the phase in your wording.',parent=w):
                            raise ValueError('Preview cancelled')
                    bodies['completion_reward']+='\n\t\t\tcustom_effect_tooltip = '+tid+'\n\t\t'
            for key,b in bodies.items():
                if b!=phases[key][0]:
                    if any(not a.op for a in parse(b)):
                        raise ValueError('Expected native effect assignments in '+key)
                    changes[key]='{'+b+'\n\t\t}' if b.strip() else ''
            edits=fields(g.text,n,changes)
            if requirements()!=oldreq:
                if any(a.key.lower() not in keys for a in parse(requirements())):
                    raise ValueError('Unexpected requirement key')
                edits.extend((a.start,a.end,'') for a in req)
                edits.append((n.end-1,n.end-1,'\n\t\t'+requirements().replace('\n','\n\t\t')+'\n\t'))
            text=splice(g.text,edits)
            graph=Graph(text,g.index)
            node=graph.nodes[k]
            block=value(text,node)
            for prefix,get in notes.items():
                pattern=r'(?m)^[ \t]*'+re.escape(prefix)+r'.*(?:\n|$)'
                existing=re.findall(pattern,block)
                if get()!='\n'.join(s.strip()[len(prefix):] for s in existing):
                    block=re.sub(pattern,'',block)
                    if get().strip():
                        block=block[:-1]+'\n'+''.join('\t\t'+prefix+line+'\n' for line in get().splitlines())+'\t}'
            text=splice(text,[(node.value_start,node.end,block)])
            if graph.parents[k]!=g.parents[k]:
                text=Graph(text,g.index).layout({k:g.pos[k]})
            self.commit(text,locs)
            w.destroy()
        button(bottom,'Apply to drafts',apply)
        button(bottom,'Cancel',w.destroy)
        ttk.Label(bottom,text='Use Painter Save to write files.').pack(side='right')

    def rows(self,parent,editor):
        original=editor.get('1.0','end-1c')
        nodes=parse(original)
        if not nodes:
            raise ValueError('Insert an effect first')
        w=tk.Toplevel(parent)
        w.title('Ordered effects')
        w.transient(parent)
        w.grab_set()
        listing=tk.Listbox(w,width=82,height=10,exportselection=False)
        listing.pack(fill='both',expand=True)
        source=tk.Text(w,width=82,height=12,undo=True)
        source.pack(fill='both',expand=True)
        row=ttk.Frame(w)
        row.pack(fill='x')
        items=[original[n.start:n.end] for n in nodes]
        separators=[original[a.end:b.start] for a,b in zip(nodes,nodes[1:])]
        active=0
        def select(i):
            nonlocal active
            active=i
            listing.delete(0,'end')
            for item in items:
                listing.insert('end',' '.join(item.split())[:90])
            listing.selection_set(i)
            listing.see(i)
            source.delete('1.0','end')
            if items:
                source.insert('1.0',items[i])
        def update():
            if items:
                items[active]=source.get('1.0','end-1c')
        def change(e):
            if listing.curselection():
                update()
                select(listing.curselection()[0])
        listing.bind('<<ListboxSelect>>',change)
        select(0)
        def move(delta):
            update()
            i=active+delta
            if 0<=i<len(items):
                items[i],items[active]=items[active],items[i]
                select(i)
        def duplicate():
            update()
            items.insert(active,items[active])
            separators.insert(active,'\n\t\t\t')
            select(active+1)
        def remove():
            if items:
                items[active]=''
                select(active)
        def close():
            w.destroy()
            parent.grab_set()
        def apply():
            update()
            result=original[:nodes[0].start]+''.join(a+b for a,b in zip(items,separators+['']))+original[nodes[-1].end:]
            parse(result)
            editor.delete('1.0','end')
            editor.insert('1.0',result)
            close()
        for label,fn in [('Up',lambda:move(-1)),('Down',lambda:move(1)),('Duplicate',duplicate),('Remove',remove),('Apply',apply),('Cancel',close)]:
            button(row,label,fn)
        w.protocol('WM_DELETE_WINDOW',close)

    def catalogue(self,folder,depth):
        out={}
        for path in self.cs.files('common/'+folder,'.txt'):
            t=self.docs.text(path)
            nodes=parse(t)
            for _ in range(depth):
                nodes=[a for n in nodes for a in n.children or []]
            for a in nodes:
                out[a.key]=(t,a)
        return out

    def effect(self,parent,editor,tooltip,tip):
        w=tk.Toplevel(parent)
        w.title('Insert native effect at cursor')
        w.transient(parent)
        w.grab_set()
        def close():
            w.destroy()
            parent.grab_set()
        w.protocol('WM_DELETE_WINDOW',close)
        kinds='add_political_power add_stability add_war_support add_manpower army_experience navy_experience air_experience add_research_slot set_technology add_ideas remove_ideas add_tech_bonus add_doctrine_cost_reduction add_building_construction add_dynamic_modifier remove_dynamic_modifier modify_dynamic_modifier set_country_flag clr_country_flag country_event scripted_effect'.split()
        def choices(keys):
            return [Choice(k,self.loc.get(k,k.replace('_',' ').title())) for k in sorted(keys)]
        kind=box(w,'Effect','add_political_power',choices(kinds))
        bar=ttk.Frame(w)
        bar.pack(fill='x')
        form=ttk.Frame(w)
        form.pack(fill='both',expand=True)
        def configure():
            for a in form.winfo_children():
                a.destroy()
            code=kind.get()
            if code not in kinds:
                raise ValueError('Choose an effect')
            def field(label,default='',values=None):
                return box(form,label,default,values)
            def number(widget):
                v=widget.get()
                if not re.fullmatch(r'[+-]?\d+(?:\.\d+)?',v):
                    raise ValueError('Enter a number')
                return v
            if code=='set_technology':
                tech=field('Technology','',choices(self.catalogue('technologies',1)))
                def generate():
                    return 'set_technology = { '+identifier(tech.get())+' = 1 }'
            elif code.endswith('ideas') or code=='scripted_effect':
                target=field('ID','',choices(self.catalogue('ideas',2) if code.endswith('ideas') else self.catalogue('scripted_effects',0)))
                def generate():
                    key=identifier(target.get())
                    return key+' = yes' if code=='scripted_effect' else code+' = '+key
            elif code in ('add_tech_bonus','add_doctrine_cost_reduction'):
                cat=field('Category','',choices(self.catalogue('technology_tags',1)))
                name=field('Bonus name key',self.one())
                amount=field('Percent','50')
                uses=field('Uses','1')
                def generate():
                    attr='bonus' if code=='add_tech_bonus' else 'cost_reduction'
                    if int(uses.get())<1:
                        raise ValueError('Uses must be positive')
                    return f'{code} = {{ name = {identifier(name.get())} {attr} = {float(number(amount))/100:g} uses = {int(uses.get())} category = {identifier(cat.get())} }}'
            elif code=='add_building_construction':
                building=field('Building','industrial_complex',choices(self.catalogue('buildings',1)))
                count=field('Levels','1')
                mode=field('Target','specific',choices(['specific','random_owned_state','random_controlled_state','capital_scope']))
                state=field('State','',[Choice(str(i),self.loc.get('STATE_'+str(i),'')) for i in self.app.world.states])
                limit=field('Random limit','is_controlled_by = ROOT')
                selected=field('Additional state IDs','')
                def pick():
                    app=self.app
                    def picked(ids=None):
                        app.workspace.select(app.focus_tabs)
                        if ids:
                            first,*rest=sorted(ids)
                            state.set(str(first))
                            selected.delete(0,'end')
                            selected.insert(0,' '.join(map(str,rest)))
                            mode.set('specific')
                        parent.deiconify()
                        w.deiconify()
                        w.grab_set()
                    initial=set(map(int,selected.get().split()))
                    if state.get():
                        initial.add(int(state.get()))
                    w.grab_release()
                    w.withdraw()
                    parent.withdraw()
                    app.begin_states_pick(initial,picked)
                    app.states_picker['cancel']=picked
                button(form,'Pick states on map',pick)
                def generate():
                    scope=mode.get()
                    condition=''
                    if scope=='specific':
                        scope=str(int(state.get()))
                    elif scope in ('random_owned_state','random_controlled_state'):
                        condition='limit = { '+limit.get()+' } '
                    elif scope!='capital_scope':
                        raise ValueError('Invalid target')
                    if int(count.get())<1:
                        raise ValueError('Levels must be positive')
                    targets=[scope]
                    if mode.get()=='specific':
                        targets+=list(map(str,map(int,selected.get().split())))
                        if any(int(i) not in self.app.world.states for i in targets):
                            raise ValueError('Unknown state')
                    return '\n'.join(f'{i} = {{ {condition}add_building_construction = {{ type = {identifier(building.get())} level = {int(count.get())} instant_build = yes }} }}' for i in dict.fromkeys(targets))
            elif code.endswith('dynamic_modifier'):
                mods=self.catalogue('dynamic_modifiers',0)
                mod=field('Modifier','',choices(mods))
                if code=='modify_dynamic_modifier':
                    stat=field('Attribute','',[])
                    amount=field('Signed change','5')
                    unit=field('Units','percent',choices(['percent','flat']))
                    polarity=field('Positive is','good',choices(['good','bad']))
                    def attrs():
                        t,n=mods[mod.get()]
                        return {a.key:value(t,a) for a in n.children if a.children is None and re.fullmatch('[A-Za-z_][A-Za-z_0-9]*',value(t,a)) and value(t,a) not in ('yes','no')}
                    def load():
                        stat.configure(values=[Choice(a,self.loc.get('modifier_'+a,a)) for a in attrs()])
                    button(form,'Load attributes',load)
                    def generate():
                        var=attrs()[stat.get()]
                        percent=unit.get()=='percent'
                        delta=float(number(amount))
                        color='G' if (delta>0)==(polarity.get()=='good') else 'R'
                        if not tooltip.get('1.0','end-1c').strip():
                            tooltip.insert('end','Modify \u00a7Y$'+mod.get()+'$\u00a7! by:\\n')
                        tooltip.insert('end',f'$modifier_{stat.get()}$: \u00a7{color}{delta:+g}'+('%' if percent else '')+'\u00a7!\\n')
                        return f'hidden_effect = {{ add_to_variable = {{ {var} = {delta/(100 if percent else 1):g} }} }}'
                else:
                    def generate():
                        return code+' = { modifier = '+identifier(mod.get())+' }'
            else:
                target=field('ID or raw amount','')
                def generate():
                    v=target.get()
                    if code=='country_event':
                        if not re.fullmatch(r'\w+\.\d+',v):
                            raise ValueError('Expected event ID')
                    elif code.endswith('_flag'):
                        identifier(v)
                    else:
                        number(target)
                    return code+' = '+v
            def insert():
                if kind.get()!=code:
                    raise ValueError('Load the selected effect first')
                s=generate()
                editor.insert('insert','\n\t\t\t'+s+'\n')
                close()
            button(form,'Insert',insert)
        button(bar,'Load effect fields',configure)
        configure()

