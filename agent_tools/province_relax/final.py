from noodle import *
import pickle
O,Q=np.load("P.npy"),np.load("Q.npy"); (t,mn,k,a),landp,need,fz=pickle.load(open("audit.pkl","rb")); H,W=O.shape
st=groups("../history/states/*.txt"); imp=set()
for f in glob.glob(M+"../history/states/*.txt"):
    if re.search(r"^\s*impassable\s*=\s*yes",open(f,encoding="utf-8-sig",errors="replace").read(),re.M): imp.add(int(re.match(r"\d+",os.path.basename(f))[0]))
I=lambda p:st.get(p) in imp
def gaps(Q):
    ti={}
    for x,y in A0:
        if landp[x] and landp[y] and I(x)!=I(y): ti.setdefault(y if I(x) else x,set()).add(x if I(x) else y)
    return [z for z in pairs(Q) if z not in A0 and z[0] in ti and z[1] in ti and ti[z[0]]&ti[z[1]]]
def xc(P):
    a,c=P[:-1],P[1:]; b,d=np.roll(a,-1,1),np.roll(c,-1,1)
    return np.argwhere((a!=b)&(a!=c)&(a!=d)&(b!=c)&(b!=d)&(c!=d))
def boxes(Z): return nd.find_objects(Z)
def parts(Z,i,w): return nd.label(Z[w]==i)[1]
def fixx(Q):
    for _ in range(20):
        X=xc(Q)
        if not len(X): return
        for y,x in X:
            cells=[(y,x),(y,(x+1)%W),(y+1,x),(y+1,(x+1)%W)]
            for e,f in((0,1),(1,0),(2,3),(3,2),(0,2),(2,0),(1,3),(3,1)):
                c,d=cells[e],cells[f]
                if not ok[Q[c]] or not ok[Q[d]] or grp[Q[c]]!=grp[Q[d]]: continue
                i=Q[c]; w=(slice(max(0,c[0]-60),c[0]+61),slice(max(0,c[1]-60),c[1]+61)); z=parts(Q,i,w); Q[c]=Q[d]
                if parts(Q,i,w)<=z: break
                Q[c]=i
e=pickle.load(open('extra.pkl','rb')); ok=e['ok']; grp=owner_groups(len(landp)); A0=pairs(O); print('x in original',len(xc(O)),'x now',len(xc(Q))); g=gaps(Q); print('gaps',g)
for u,v in g:   # hand the contact back to the original owner
    b=boxes(Q)[u-1]; q=(slice(max(0,b[0].start-8),b[0].stop+8),slice(max(0,b[1].start-8),b[1].stop+8)); m=Q[q]
    c=nd.binary_dilation(m==u)&(m==v); k2=(nd.distance_transform_edt(~c)<=6)&landp[O[q]]&landp[m]; Q[q]=np.where(k2,O[q],m)
def attach(Q):
    for i,b in enumerate(boxes(Q),1):
        if b is None or not landp[i]: continue
        L,c=nd.label(Q[b]==i)
        if c<2 or nd.label(O[bO[i-1]]==i)[1]>=c: continue
        big=1+np.argmax(np.bincount(L.ravel())[1:])
        for j in range(1,c+1):
            if j==big: continue
            ys,xs=np.where(L==j); ys=ys+b[0].start; xs=xs+b[1].start
            v=np.concatenate([Q[np.clip(ys+dy,0,H-1),(xs+dx)%W] for dy,dx in((0,1),(1,0),(0,-1),(-1,0))]); v=v[ok[v]&(v!=i)&(grp[v]==grp[i])]
            print('reattach',i,len(ys),'px to',v[:3]); Q[ys,xs]=np.bincount(v).argmax() if len(v) else i
bO=boxes(O); fixx(Q); attach(Q); fixx(Q); print('x',len(xc(Q)),'gaps',gaps(Q))
split=[i for i,(b,c) in enumerate(zip(boxes(Q),boxes(O)),1) if b and landp[i] and nd.label(Q[b]==i)[1]>nd.label(O[c]==i)[1]]; print('newly detached provinces',split)
e=pickle.load(open("extra.pkl","rb")); pq=pairs(Q); print('rail missing',[z for z in need if z not in pq],'water changed',((O!=Q)&(~landp[O]|~landp[Q])).sum())
np.save("Q.npy",Q); print("COUNTRY pixels changed",(grp[O]!=grp[Q]).sum())
m1,i1=noodles(O,landp); m2,i2=noodles(Q,landp); v=lambda i:[sum(x>=q for x in i.values()) for q in(4,6,8,12)]
print('noodles >=4,6,8,12 before',v(i1),'after',v(i2)); print('left >=6',sorted(((int(p),x) for p,x in i2.items() if x>=6),key=lambda z:-z[1]))
print('kept',e['keep'],'thin all over',sorted(map(int,e['thinall'])),'lose sea',sorted(map(int,e['dry'])))
pickle.dump((i1,i2),open("nood.pkl","wb"))

spm=~ok&landp; d=(spm[O]|spm[Q])&(O!=Q); print('SPECIAL pixels changed',d.sum(),[int(p) for p in np.unique(O[d])][:20])
print('special with noodle or thin',sorted((int(p),sorted(e['why'][p])) for p in e['SP'] if p in i1 or p in e['thinall']))
