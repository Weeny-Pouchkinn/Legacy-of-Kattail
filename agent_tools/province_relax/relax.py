from noodle import *
from special import special
from multiprocessing import Pool
import pickle,time
SIG=2.6
def tile(a):
    k,s,mob,bias,ok,gl=a; u=np.unique(s); gp=gl[np.searchsorted(u,s)]; lab=[(l,h) for l,o,h in zip(u,ok,gl) if o]
    best=np.full(s.shape,-9,np.float32); out=s.copy()
    for l,h in lab:
        m=s==l; b=nd.find_objects(m)[0]; q=tuple(slice(max(0,z.start-7),z.stop+7) for z in b)
        g=nd.gaussian_filter(m[q].astype(np.float32),SIG,truncate=2.5)+bias[int(l)]
        g[g<bias[int(l)]+.02]=-9; w=(g>best[q])&(gp[q]==h); best[q][w]=g[w]; out[q][w]=l
    return k,np.where(mob,out,s)[24:-24,24:-24]
def main():
    t0=time.time(); P,typ,ter=load(); n=max(typ)+1; H,W=P.shape
    landp=np.array([typ.get(i)=='land' and i>0 for i in range(n)]); A=audit(P,landp); area0=A[3]
    st=groups('../history/states/*.txt'); txt={int(re.match(r"\d+",os.path.basename(f))[0]):open(f,encoding="utf-8-sig",errors="replace").read() for f in glob.glob(M+"../history/states/*.txt")}
    imp={i for i,x in txt.items() if re.search(r"^\s*impassable\s*=\s*yes",x,re.M)}
    ports={int(p) for x in txt.values() for p,b in re.findall(r"(\d+)\s*=\s*\{([^{}]*)\}",x) if "naval_base" in b}
    for r in csv.reader(open(M+"adjacencies.csv",encoding="latin-1"),delimiter=";"):
        if r[0].isdigit(): ports|={int(r[0]),int(r[1])}
    O=P; adjO=pairs(O); grp=owner_groups(n)
    def states(E):
        par={p:p for p in st}
        def f(x):
            while par[x]!=x: x=par[x]
            return x
        for x,y in E:
            if st.get(x) and st.get(x)==st.get(y): par[f(x)]=f(y)
        o={}
        for p in st:
            if landp[p]: o.setdefault(st[p],set()).add(f(p))
        return {i:len(v) for i,v in o.items()}
    sea=lambda a:{x for z in a for x,y in(z,z[::-1]) if landp[x] and not landp[y]}
    cO=states(adjO); why,srail=special(); SP={p for p in why if p<n and landp[p]}; keep=set(SP); ok=landp.copy(); ok[list(SP)]=0; srail={z for z in srail if z in adjO}; print('special land provinces',len(SP),'script rail links',len(srail))
    for _ in range(3):
        P,ninfo,_s,thinall=strip(O,landp,keep,ok,grp); P=fatten(P,landp,thinall-keep,ok=ok,grp=grp); P,_i,_s,_t=strip(P,landp,keep,ok,grp); adjS=pairs(P)
        cS=states(adjS); sp={i for i in cO if cS[i]>cO[i]}; dry=sea(adjO)-sea(adjS)
        more={p for z in adjO if z not in adjS and st.get(z[0]) in sp and st.get(z[0])==st.get(z[1]) for p in z}|(dry&ports)|{p for z in srail if z not in adjS for p in z}
        print('strip: split',sp,'keep',more)
        if more<=keep: break
        keep|=more
    print('noodle provinces',len(ninfo),'kept for port/bridge',len(keep),'thin all over',len(thinall),'lose the sea',len(dry),round(time.time()-t0))
    _,_,_,area,thin=audit(P,landp); thin|=(nd.maximum_filter(P!=O,3))
    riv=np.array(Image.open(M+"rivers.bmp")); river=riv<12
    print('river idx',np.unique(riv)); 
    edge=nd.maximum_filter(P,3)!=nd.minimum_filter(P,3); water=~landp[P]
    frozen=water|nd.binary_dilation(water,np.ones((3,3)))
    rb=nd.binary_dilation(river&edge,np.ones((3,3))); tipz=nd.distance_transform_edt(~thin)<=6; frozen|=rb&~tipz
    print('river-border px',(river&edge).sum(),'unpinned near tips',(river&edge&tipz).sum())
    frozen|=(area<60)[P]&landp[P]; base_frozen=frozen
    adj0=adjS; rails=[list(map(int,l.split())) for l in open(BASE+"railways.txt") if l.strip()]; nb={}; reroute={}
    for (x,y),c in adjS.items():
        if landp[x] and landp[y] and c>=3 and st.get(x) not in imp and st.get(y) not in imp: nb.setdefault(x,[]).append(y); nb.setdefault(y,[]).append(x)
    def path(a,b):
        q=collections.deque([(a,)]); seen={a}
        while q:
            p=q.popleft()
            if p[-1]==b: return p
            if len(p)<5:
                for z in sorted(nb.get(p[-1],[]),key=lambda z:st.get(z) not in(st.get(a),st.get(b))):
                    if z not in seen: seen.add(z); q.append(p+(z,))
    need={z for z in srail}
    for r in rails:
        for x,y in zip(r[2:],r[3:]):
            z=tuple(sorted((x,y)))
            if z in adjO and z not in adjS and z not in reroute: reroute[z]=path(*z)
            w=reroute.get(z) or z; need|={tuple(sorted(e)) for e in zip(w,w[1:])}
    print('rail links rerouted',len(reroute),'no route',[z for z in reroute if not reroute[z]],'hops',collections.Counter(len(v)-2 for v in reroute.values() if v))
    near_r=nd.maximum_filter(river,3)
    def rshare(Z):
        o=np.zeros(0,np.int64); g=np.zeros(0)
        for dy,dx in((0,1),(1,0)):
            a,b=Z[:H-dy,:W-dx],Z[dy:,dx:]; w=(a!=b)&landp[a]&landp[b]; u,v=a[w].astype(np.int64),b[w]
            o=np.concatenate([o,np.minimum(u,v)*100000+np.maximum(u,v)]); g=np.concatenate([g,(near_r[:H-dy,:W-dx]&near_r[dy:,dx:])[w]])
        c,i=np.unique(o,return_inverse=True); return dict(zip([(int(q//100000),int(q%100000)) for q in c],np.bincount(i,g)/np.bincount(i)))
    rs0=rshare(O); rivp=[z for z in rs0 if rs0[z]>=.6 and adjO[z]>=4 and z in adjS]; print('river pairs',len(rivp))
    bxP=nd.find_objects(P)
    def contact(Z,z,r,bx):
        """box and mask within r px of the border shared by pair z"""
        b=bx[z[0]-1]; q=(slice(max(0,b[0].start-r-1),b[0].stop+r+1),slice(max(0,b[1].start-r-1),b[1].stop+r+1)); m=Z[q]
        c=nd.binary_dilation(m==z[0])&(m==z[1]); return q,nd.distance_transform_edt(~c)<=r
    pairlock=np.zeros(P.shape,bool); tried=set(); locked=set(SP)
    def relax(Q,thin,frozen):
        near=nd.distance_transform_edt(~thin)<=9; mob=near&~frozen; print('audit',round(time.time()-t0),'mobile px',mob.sum())
        T=128; pad=24
        tiles=[(y,x) for y in range(0,H,T) for x in range(0,W,T) if mob[y:y+T,x:x+T].any()]; mp=np.pad(mob,pad)
        if 1:
            for it in range(9):
                cur=np.bincount(Q.ravel(),minlength=n); bias=np.clip(.25*(area-cur)/np.maximum(area,1),-.06,.06)
                q=np.pad(Q,pad,mode='edge'); jobs=[]
                for y,x in tiles:
                    s=q[y:y+T+2*pad,x:x+T+2*pad]; u=np.unique(s); jobs.append(((y,x),s,mp[y:y+T+2*pad,x:x+T+2*pad],{int(i):float(bias[i]) for i in u},ok[u],grp[u]))
                N=Q.copy()
                for (y,x),o in pool.imap_unordered(tile,jobs,chunksize=8): N[y:y+T,x:x+T]=o
                ch=(N!=Q).sum(); Q=N; print(it,ch,round(time.time()-t0),flush=True)
                if ch<400: break
        # detached pieces go to the neighbour they touch most
        for _ in range(4):
            fixed=0
            for i,b in enumerate(nd.find_objects(Q+1)):
                i-=0
                if b is None or not landp[i]: continue
                m=Q[b]==i; L,c=nd.label(m)
                if c<2 or nd.label(P[b]==i)[1]>1: continue
                big=1+np.argmax(np.bincount(L.ravel())[1:])
                for j in range(1,c+1):
                    if j==big: continue
                    g=np.zeros((m.shape[0]+2,m.shape[1]+2),bool); g[1:-1,1:-1]=L==j; r=nd.binary_dilation(g)&~g
                    ys,xs=np.where(r); v=Q[np.clip(ys+b[0].start-1,0,H-1),(xs+b[1].start-1)%W]; v=v[ok[v]&(v!=i)&(grp[v]==grp[i])]
                    if len(v): Q[b][L==j]=np.bincount(v).argmax(); fixed+=1
            if not fixed: break
        def xc(P):
            a,c=P[:-1],P[1:]; b,d=np.roll(a,-1,1),np.roll(c,-1,1)
            return np.argwhere((a!=b)&(a!=c)&(a!=d)&(b!=c)&(b!=d)&(c!=d))
        for _ in range(20):
            X=xc(Q)
            if not len(X): break
            for y,x in X:
                cells=[(y,x),(y,(x+1)%W),(y+1,x),(y+1,(x+1)%W)]
                for e,f in((0,1),(1,0),(2,3),(3,2),(0,2),(2,0),(1,3),(3,1)):
                    c,d=cells[e],cells[f]
                    if frozen[c] or not ok[Q[d]] or not ok[Q[c]] or grp[Q[c]]!=grp[Q[d]]: continue
                    i=Q[c]; w=(slice(max(0,c[0]-25),c[0]+26),slice(max(0,c[1]-25),c[1]+26)); z=nd.label(Q[w]==i)[1]
                    Q[c]=Q[d]
                    if nd.label(Q[w]==i)[1]<=z: break
                    Q[c]=i
        print('pieces/x done',round(time.time()-t0),'xcross before/after',len(xc(P)),len(xc(Q)))
        return Q

    def states(E):
        par={p:p for p in st}
        def f(x):
            while par[x]!=x: x=par[x]
            return x
        for x,y in E:
            if st.get(x) and st.get(x)==st.get(y):
                u,v=f(x),f(y)
                if u!=v: par[u]=v
        o={}
        for p in st:
            if landp[p]: o.setdefault(st[p],set()).add(f(p))
        return {i:len(v) for i,v in o.items()}
    c0=states(adj0); cz=nd.binary_dilation(water,np.ones((3,3)))
    with Pool(8) as pool:
        for rnd in range(4):
            lk=np.zeros(n,bool); lk[list(locked)]=1; hold=lk[P]|pairlock; fz=base_frozen|hold
            if rnd==0: Q=relax(P.copy(),thin,fz)
            else: Q=np.where(hold|lk[Q],P,Q); Q=relax(Q,(Q!=Q0)|(audit(Q,landp)[4] if rnd==1 else False),fz)
            Q0=Q.copy(); adj=pairs(Q); cnt=np.bincount(Q.ravel(),minlength=n); c1=states(adj); rs=rshare(Q)
            r=[z for z in need if z not in adj]; sp={i for i in c0 if c1[i]>c0[i]}; sh={i for i in range(1,n) if landp[i] and cnt[i]<.75*area[i]}
            se=[z for z in adj0 if landp[z[0]]!=landp[z[1]] and z not in adj]
            s2=[z for z in adj0 if z not in adj and st.get(z[0]) in sp and st.get(z[0])==st.get(z[1])]
            rv=[z for z in rivp if rs.get(z,0)<.6]; I=lambda p:st.get(p) in imp; ti={}
            for x,y in adjO:
                if landp[x] and landp[y] and I(x)!=I(y): ti.setdefault(y if I(x) else x,set()).add(x if I(x) else y)
            gap=[z for z in adj if z not in adjO and z[0] in ti and z[1] in ti and ti[z[0]]&ti[z[1]]]
            print('ROUND',rnd,'rail',len(r),'sea',len(se),'split',len(sp),'shrunk',len(sh),'river',len(rv),'wall gaps',len(gap),round(time.time()-t0),flush=True)
            bP,bQ=nd.find_objects(P),nd.find_objects(Q); loose={i for i,b in enumerate(bQ,1) if b and landp[i] and nd.label(Q[b]==i)[1]>nd.label(P[bP[i-1]]==i)[1]}
            print('detached',len(loose),'border px moved',(grp[Q]!=grp[O]).sum())
            hard=set(sh)|loose|{p for z in se for p in z}
            soft=[z for z in r+s2+rv if z in adjS]
            for z in soft:
                if z in tried: hard|=set(z) if z not in rivp or rnd<3 else set()
                else: q,m=contact(P,z,3,bxP); pairlock[q]|=m; tried.add(z)
            for z in gap:
                if z in tried: hard|=set(z)
                q,m=contact(Q,z,6,nd.find_objects(Q)); pairlock[q]|=m; tried.add(z)
            hard={p for p in hard if landp[p]}
            if not(r or se or sp or sh or gap or loose) and (len(rv)<30 or rnd>=2): break
            locked|=hard
    print('locked',len(locked)); frozen=base_frozen
    np.save("Q.npy",Q); np.save("P.npy",P); np.save("P.npy",O); pickle.dump((A[:4],landp,need,frozen),open("audit.pkl","wb")); pickle.dump(dict(why=why,SP=SP,ok=ok,reroute=reroute,dry=dry,keep=keep,thinall=thinall,ninfo=ninfo,locked=locked,river=rv),open("extra.pkl","wb"))
if __name__=="__main__": main()
