"""Span-based national focus graph operations on native script."""
from model import parse, scalar, value
import re


def splice(text, edits):
    for a,b,s in sorted(edits, reverse=True):
        text = text[:a]+s+text[b:]
    return text


def fields(text,node,changes):
    edits=[]
    extra=[]
    for key,v in changes.items():
        found=[n for n in node.children if n.key==key]
        if len(found)>1:
            raise ValueError('Repeated field, edit source instead: '+key)
        if found:
            n=found[0]
            edits.append((n.value_start,n.end,v) if v else (n.start,n.end,''))
        elif v:
            extra.append(f'{key} = {v}')
    if extra:
        edits.append((node.end-1,node.end-1,'\n\t\t'+'\n\t\t'.join(extra)+'\n\t'))
    return edits


def trees(text):
    return [n for n in parse(text) if n.key=='focus_tree' and n.children is not None]


class Graph:
    def __init__(self,text,index):
        self.text,self.index=text,index
        self.tree=trees(text)[index]
        self.nodes={}
        for n in self.tree.children:
            if n.key.lower()=='focus' and n.children is not None:
                for field in n.children:
                    field.key=field.key.lower()
                k=scalar(text,n.children,'id')
                if not k or k in self.nodes:
                    raise ValueError('Missing or duplicate focus ID '+k)
                self.nodes[k]=n
        self.pos={}
        self.parents={k:[p for group in self.links(k) for p in group] for k in self.nodes}
        for k in self.nodes:
            self.resolve(k,set())

    def get(self,k,key,default=''):
        return scalar(self.text,self.nodes[k].children,key,default)

    def links(self,k,key='prerequisite'):
        return [[value(self.text,c).strip('"') for c in n.children if c.key=='focus']
                for n in self.nodes[k].children if n.key==key and n.children]

    def resolve(self,k,seen):
        if k in self.pos:
            return self.pos[k]
        if k in seen or k not in self.nodes:
            raise ValueError('Cyclic or missing placement anchor: '+k)
        anchor=self.get(k,'relative_position_id')
        x,y=self.resolve(anchor,seen|{k}) if anchor else (0,0)
        self.pos[k]=(x+int(self.get(k,'x','0')),y+int(self.get(k,'y','0')))
        return self.pos[k]

    def layout(self,moved=None):
        target={**self.pos,**(moved or {})}
        edits=[]
        for k,n in self.nodes.items():
            parents=self.parents[k]
            old=self.get(k,'relative_position_id')
            if moved is not None and not any(p in moved for p in [k,old,*parents]):
                continue
            x,y=target[k]
            def distance(p):
                if p not in target:
                    raise ValueError('Unknown prerequisite '+p)
                a,b=target[p]
                return ((96*(x-a))**2+(130*(y-b))**2,a)
            anchor=min(parents,key=distance,default='')
            a,b=target.get(anchor,(0,0))
            changes={'relative_position_id':anchor,'x':str(x-a),'y':str(y-b)}
            edits.extend(fields(self.text,n,{f:v for f,v in changes.items() if self.get(k,f)!=v}))
        result=splice(self.text,edits)
        if Graph(result,self.index).pos!=target:
            raise ValueError('Unexpected layout change')
        return result

    def connect(self,parent,k,mode):
        if k==parent:
            raise ValueError('Cannot link to self')
        edits=[]
        def add(src,dst,key,merge):
            if any(src in group for group in self.links(dst,key)):
                raise ValueError('Already connected')
            n=self.nodes[dst]
            groups=[g for g in n.children if g.key==key and g.children]
            if merge and groups:
                at=groups[-1].end-1
                edits.append((at,at,' focus = '+src+' '))
            else:
                edits.append((n.end-1,n.end-1,'\n\t\t'+key+' = { focus = '+src+' }\n\t'))
        if mode=='Exclusive':
            add(parent,k,'mutually_exclusive',True)
            add(k,parent,'mutually_exclusive',True)
        else:
            todo=[parent]
            seen=set()
            while todo:
                p=todo.pop()
                if p==k:
                    raise ValueError('Prerequisite cycle')
                if p not in seen:
                    seen.add(p)
                    todo.extend(self.parents[p])
            add(parent,k,'prerequisite',mode=='OR')
        graph=Graph(splice(self.text,edits),self.index)
        return graph.layout({k:self.pos[k]})

