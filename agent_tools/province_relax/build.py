"""Write the changed map files for reshaped map Q.npy into a staging folder. Never writes to map/.
    python build.py STAGE_DIR"""
from common import *
import pickle,sys,shutil,collections
S=sys.argv[1].rstrip("/\\")+"/"; os.makedirs(S+"map",exist_ok=True); H,W=3072,4096
O,typ,ter=load(); Q=np.load("Q.npy"); assert (O==np.load("P.npy")).all(),"provinces.bmp changed since the run"
e=pickle.load(open("extra.pkl","rb")); n=max(typ)+1; landp=np.array([typ.get(i)=='land' and i>0 for i in range(n)]); sea=np.array([typ.get(i)=='sea' for i in range(n)])
st=groups("../history/states/*.txt"); hm=np.array(Image.open(M+"heightmap.bmp")); log=collections.Counter()
rd=lambda f:open(f,encoding="utf-8",newline="").read()
def wr(f,s): open(S+f,"w",encoding="utf-8",newline="").write(s)
# provinces.bmp: same header, only changed pixels differ
raw=bytearray(open(BASE+"provinces.bmp","rb").read()); off=int.from_bytes(raw[10:14],"little"); bh=int.from_bytes(raw[22:26],"little",signed=True); assert bh==H
rows=rd(BASE+"definition.csv").split("\r\n"); col=np.zeros((n,3),np.uint8)
for r in rows:
    v=r.split(";")
    if len(v)>6: col[int(v[0])]=[int(v[3]),int(v[2]),int(v[1])]
px=np.frombuffer(raw,np.uint8,offset=off,count=H*W*3).reshape(H,W,3); ch=O!=Q; px[::-1][ch]=col[Q[ch]]; open(S+"map/provinces.bmp","wb").write(raw)
adj=pairs(Q); adjO=pairs(O)
def coast(a):
    o={}
    for p in a:
        for x,y in(p,p[::-1]):
            if landp[x] and sea[y]: o.setdefault(x,set()).add(y)
    return o
c0,c1=coast(adjO),coast(adj); dry,new=set(c0)-set(c1),set(c1)-set(c0)
sea1={y for s in c1.values() for y in s}
for i,r in enumerate(rows):
    v=r.split(";")
    if len(v)<7: continue
    p=int(v[0]); w="true" if p in c1 or p in sea1 else "false"
    if v[5]!=w: v[5]=w; rows[i]=";".join(v); log["coastal flags"]+=1
wr("map/definition.csv","\r\n".join(rows))
L=rd(BASE+"railways.txt").split("\r\n")
for i,l in enumerate(L):
    v=l.split()
    if len(v)<4: continue
    p=list(map(int,v[2:])); out=[p[0]]
    for x,y in zip(p,p[1:]):
        w=e["reroute"].get((min(x,y),max(x,y)))
        if w: w=w if w[0]==x else w[::-1]; out+=w[1:]
        else: out.append(y)
    # a detour may pass a province the line already uses: cut the loop
    k=[]
    for q in out:
        if q in k and q!=out[0]: k=k[:k.index(q)]
        k.append(q)
    if k!=p: L[i]=" ".join(map(str,[v[0],len(k)]+k))+(" " if l.endswith(" ") else ""); log["railways"]+=1
wr("map/railways.txt","\r\n".join(L))
f="../agent_configuration/province_adjacencies.csv"; nb=collections.defaultdict(set)
for x,y in adj: nb[x].add(y); nb[y].add(x)
A=rd(M+f).split("\r\n")
for i,l in enumerate(A):
    if l.strip(): p=int(l.split(";")[0]); A[i]=";".join(map(str,[p]+sorted(nb[p])))
wr("province_adjacencies.csv","\r\n".join(A))
# positions
box=nd.find_objects(Q); cache={}
def spots(p,shore=None):
    """pixels of p: inner ones, or with shore the ones touching that sea"""
    k=(p,shore)
    if k not in cache:
        b=box[p-1]; y0,x0=max(0,b[0].start-1),max(0,b[1].start-1); z=Q[y0:b[0].stop+1,x0:b[1].stop+1]; m=z==p
        if shore is None:
            d=nd.distance_transform_edt(np.pad(m,1))[1:-1,1:-1]; g=m&(d>=min(2,d.max()))
        else: g=m&nd.binary_dilation(z==shore)
        cache[k]=np.argwhere(g)+[y0,x0]
    return cache[k]
def near(pts,x,y): return pts[np.hypot(pts[:,0]-y,pts[:,1]-x).argmin()]
at=lambda Z,v,i:int(Z[min(H-1,max(0,H-1-round(float(v[i+2])))),round(float(v[i]))%W])
ht=lambda y,x:max(9.5,hm[y,x]/10)
stp=collections.defaultdict(list)
for p,i in st.items():
    if landp[p]: stp[i].append(p)
def put(v,i,yx): v[i],v[i+1],v[i+2]=f"{yx[1]:.2f}",f"{ht(*yx):.2f}",f"{H-1-yx[0]:.2f}"
B=rd(BASE+"buildings.txt").split("\r\n"); out=[]; PP={"supply_node","special_project_facility_spawn","bunker"}; PORT={"naval_base","naval_base_spawn","coastal_bunker"}; rot={}; port={}
fl=[l.split(";") for l in B if ";floating_harbor;" in l]; print("harbour last field: sea",sum(sea[int(v[6])] for v in fl),"land",sum(landp[int(v[6])] for v in fl))
pv=[(float(v[2]),float(v[4]),v[5]) for v in (l.split(";") for l in B if ";naval_base;" in l)]; PV=np.array([a[:2] for a in pv])
for l in B:
    v=l.split(";")
    if len(v)!=7: out.append(l); continue
    t=v[1]; a,b=at(O,v,2),at(Q,v,2); x,y=float(v[2]),H-1-float(v[4])
    if t in PORT and landp[a]:
        if a in dry: log["removed "+t]+=1; continue
        s=int(v[6]) if t=="naval_base" else 0; moved=b!=a
        if t=="naval_base" and s and s not in c1.get(a,()): s=min(c1[a],key=lambda q:np.hypot(*(near(spots(a,q),x,y)-[y,x]))); v[6]=str(s); moved=True
        if moved: q=s or min(c1[a],key=lambda q:np.hypot(*(near(spots(a,q),x,y)-[y,x]))); put(v,2,near(spots(a,q),x,y)); log["moved "+t]+=1
        if t=="naval_base": port[a]=v
    elif t=="floating_harbor":
        if int(v[6]) in dry: log["removed "+t]+=1; continue
    elif a!=b and landp[a]:
        if t in PP: put(v,2,near(spots(a),x,y)); log["moved "+t]+=1
        elif st.get(b)!=int(v[0]):
            put(v,2,min((near(spots(p),x,y) for p in stp[int(v[0])]),key=lambda q:np.hypot(q[0]-y,q[1]-x))); log["moved state building"]+=1
    out.append(";".join(v))
tail=[]
while out and not out[-1].strip(): tail.append(out.pop())
for p in sorted(new):
    if p not in st: continue
    q=max(c1[p],key=lambda q:len(spots(p,q))); s=spots(p,q); yx=s[len(s)//2]; r=pv[np.hypot(PV[:,0]-yx[1],PV[:,1]-(H-1-yx[0])).argmin()][2]
    for t in("naval_base","naval_base_spawn","coastal_bunker"):
        v=[str(st[p]),t,"","","",r,str(q) if t=="naval_base" else "0"]; put(v,2,yx); out.append(";".join(v)); log["added "+t]+=1
        if t=="naval_base": port[p]=v
    m=next((yx[0]+a,yx[1]+b) for a,b in((0,1),(1,0),(0,-1),(-1,0)) if Q[yx[0]+a,(yx[1]+b)%W]==q); v=[str(st[p]),"floating_harbor","","","",r,str(p)]; put(v,2,m); out.append(";".join(v)); log["added floating_harbor"]+=1
wr("map/buildings.txt","\r\n".join(out+tail))
U=rd(BASE+"unitstacks.txt").split("\r\n"); out=[]; have=set()
for l in U:
    v=l.split(";")
    if len(v)!=7: out.append(l); continue
    p,t=int(v[0]),int(v[1])
    if t in(19,20) and p in dry: log["removed docked ship"]+=1; continue
    if t==19 and p in port and at(Q,v,2)!=p: v[2:5]=port[p][2:5]; log["moved docked ship"]+=1
    elif t not in(19,20) and at(O,v,2)==p and at(Q,v,2)!=p: put(v,2,near(spots(p),float(v[2]),H-1-float(v[4]))); log["moved unit"]+=1
    if t==19: have.add(p)
    out.append(";".join(v))
    if t==18 or t==10: pass
ins=[f"{p};{t};{port[p][2]};{port[p][3]};{port[p][4]};{port[p][5]};0.28" for p in sorted(new) if p in port and p not in have for t in(19,20)]; log["added docked ship"]=len(ins)
k=len(out)
while k and not out[k-1].strip(): k-=1
wr("map/unitstacks.txt","\r\n".join(out[:k]+ins+out[k:]))
# own check of every moved row
bad=collections.Counter()
for l in rd(S+"map/buildings.txt").split("\r\n"):
    v=l.split(";")
    if len(v)==7 and v[1]!="floating_harbor" and st.get(at(Q,v,2))!=int(v[0]): bad[v[1]]+=1
cnt=collections.Counter((v[1],at(Q,v,2)) for v in (l.split(";") for l in rd(S+"map/buildings.txt").split("\r\n")) if len(v)==7)
print("buildings in wrong state",dict(bad)); b0=collections.Counter((v[1],at(O,v,2)) for v in (l.split(";") for l in B) if len(v)==7); print("before: without exactly one",{t:sum(b0[t,p]!=1 for p in st if landp[p]) for t in PP},"got worse",{t:[p for p in st if landp[p] and b0[t,p]==1 and cnt[t,p]!=1][:8] for t in PP})
ow={i:(re.search(r"owner\s*=\s*(\w+)",open(f,encoding="utf-8-sig",errors="replace").read()) or [0,0])[1] for f in glob.glob(M+"../history/states/*.txt") for i in[int(re.match(r"\d+",os.path.basename(f))[0])]}
print("detours through a third country",[w for w in e["reroute"].values() if {ow[st[p]] for p in w[1:-1]}-{ow[st[w[0]]],ow[st[w[-1]]]}])
print("provinces without exactly one",{t:sum(cnt[t,p]!=1 for p in st if landp[p]) for t in PP},"ports off",[(p,cnt['naval_base',p]) for p in c1 if cnt['naval_base',p]!=1][:9])
u=collections.Counter(); 
for l in rd(S+"map/unitstacks.txt").split("\r\n"):
    v=l.split(";")
    if len(v)==7 and int(v[1]) not in(19,20) and at(Q,v,2)!=int(v[0]): u['off']+=1; u['off before']+=at(O,v,2)!=int(v[0])
print("unit rows off province",dict(u)); print("dry",len(dry),"new coast",len(new),sorted(new)); print(dict(log))
for w in("weatherpositions.txt",):
    sr=groups("strategicregions/*.txt"); print("weather points whose region changes",[l for l in rd(M+w).split("\r\n") if l and (lambda v:sr.get(int(O[H-1-int(float(v[3])),int(float(v[1]))]))!=sr.get(int(Q[H-1-int(float(v[3])),int(float(v[1]))])))(l.split(";"))])
for d in("map/strategicregions","history/states"): shutil.copytree(M+"../"+d,S+d,dirs_exist_ok=True)
shutil.copy(M+"supply_nodes.txt",S+"map/")
import pathlib; sys.path.insert(0,M+"../agent_tools"); import validate_map as V; V.ROOT=pathlib.Path(S); print("validator exit",V.main())
