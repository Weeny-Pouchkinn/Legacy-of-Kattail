from common import *
import pickle
P,Q=np.load("P.npy"),np.load("Q.npy"); (tier,mn,k,area),landp,need,frozen=pickle.load(open("audit.pkl","rb")); n=len(landp)
t2,mn2,k2,a2,_=audit(Q,landp); EX=(17941,10506,11427,17051,17985,7079)
print('land',landp.sum(),'before',np.bincount(tier),'after',np.bincount(t2)); print('matrix',[[int(((tier==i)&(t2==j)).sum()) for j in range(4)] for i in range(4)])
print({p:(int(tier[p]),round(float(mn[p]),2),int(k[p]),'->',int(t2[p]),round(float(mn2[p]),2),int(k2[p]),int(area[p]),int(a2[p])) for p in EX})
c=P!=Q; print('changed px',c.sum(),'provs',len(np.unique(P[c])|0),'water changed',(c&~landp[P]).sum(),'frozen changed',(c&frozen).sum())
r=a2[landp]/area[landp]; print('area ratio pct 0,1,50,99,100',np.percentile(r,[0,1,50,99,100]).round(2),'lost>25%',(r<.75).sum())
a,b=pairs(P),pairs(Q); L=lambda s:{z for z in s if landp[z[0]] and landp[z[1]]}
la,lb=L(a),L(b); lost,new=la-lb,lb-la; print('land adj',len(la),'lost',len(lost),'of which contact<=3px',sum(a[z]<=3 for z in lost),'new',len(new)); print('sea adj lost/new',len((set(a)-la)-set(b)),len((set(b)-lb)-set(a)))
print('rail links lost',[z for z in need if z in a and z not in b][:20],len(need))
st,sr=groups("../history/states/*.txt"),groups("strategicregions/*.txt")
def comps(E,g):
    par={p:p for p in g}
    def f(x):
        while par[x]!=x: par[x]=par[par[x]]; x=par[x]
        return x
    for x,y in E:
        if x in g and y in g and g[x]==g[y]: par[f(x)]=f(y)
    o={}
    for p in g: 
        if landp[p]: o.setdefault(g[p],set()).add(f(p))
    return {i:len(s) for i,s in o.items()}
ca,cb=comps(a,st),comps(b,st); print('states newly split',[i for i in ca if cb[i]>ca[i]])
S=np.zeros(n,int); R=np.zeros(n,int)
for p,i in st.items(): S[p]=i
for p,i in sr.items(): R[p]=i
print('px changing state',(S[P]!=S[Q]).sum(),'region',(R[P]!=R[Q]).sum())
H,W=P.shape; d=dict(all=0,prov=0,state=0); ty={}
for l in open(BASE+"buildings.txt"):
    v=l.split(";"); x,y=int(float(v[2])),H-1-int(float(v[4]))
    if not(0<=x<W and 0<=y<H) or P[y,x]==Q[y,x]: continue
    d['prov']+=1
    if S[P[y,x]]!=S[Q[y,x]]: d['state']+=1; 
    ty[v[1]]=ty.get(v[1],0)+1
print('building points changing province/state',d,sorted(ty.items(),key=lambda z:-z[1])[:12])
u=0;up=set()
for l in open(BASE+"unitstacks.txt"):
    v=l.split(";"); x,y=int(float(v[2])),H-1-int(float(v[4]))
    if 0<=x<W and 0<=y<H and P[y,x]!=Q[y,x]: u+=1; up.add(v[0])
print('unitstack rows',u,'provs',len(up))
ex={};
import collections; con={int(r[0]):r[7] for r in csv.reader(open(BASE+"definition.csv",encoding="latin-1"),delimiter=";") if r[0].isdigit()}
print('flagged by continent',{c:(sum(1 for p in con if con[p]==c and tier[p]==1),sum(1 for p in con if con[p]==c and tier[p]==2),sum(1 for p in con if con[p]==c and tier[p]==3),sum(1 for p in con if con[p]==c and landp[p])) for c in sorted(set(con.values()),key=int)})
from view import render,sheet
sheet([render(Z,p) for Z in(P,Q) for p in EX[:3]],3,"ba1.png"); sheet([render(Z,p) for Z in(P,Q) for p in EX[3:]],3,"ba2.png")
