from common import *
import collections
def body(P,w):
    """pixels inside some single-province w x w block"""
    full=nd.maximum_filter(P,w)==nd.minimum_filter(P,w)
    return nd.maximum_filter(full,w,origin=0 if w%2 else -1)
def noodles(P,landp):
    """Arms up to 2 px wide and 4+ long, or up to 3 px wide and 7+ long. Skips land that is itself thin."""
    land=landp[P]; solid=nd.binary_opening(land,np.ones((5,5))); out=np.zeros(P.shape,bool); info={}
    for w,mn in((3,4),(4,7)):
        thin=land&solid&~body(P,w)
        for i,b in enumerate(nd.find_objects(np.where(thin,P,0)),1):
            if b is None: continue
            L,c=nd.label(thin[b]&(P[b]==i),np.ones((3,3)))
            for j,z in enumerate(nd.find_objects(L),1):
                ln=max(s.stop-s.start for s in z)
                if ln>=mn: out[b]|=L==j; info[i]=max(info.get(i,0),ln)
    return out,info
def strip(P,landp,keep=(),ok=None,grp=None):
    """give noodle pixels to the neighbours on either side; returns map, provinces kept because they are thin all over"""
    ok=landp if ok is None else ok; n=len(landp); m,info=noodles(P,landp); area=np.bincount(P.ravel(),minlength=n); skip=set(keep)&set(info); thinall=set()
    bx=nd.find_objects(P)
    for i in info:
        b=bx[i-1]; L,c=nd.label((P[b]==i)&~m[b]); big=np.bincount(L.ravel())[1:].max() if c else 0
        if big<.6*area[i]: thinall.add(i)
    no=np.zeros(n,bool); no[list(skip|thinall)]=1; m&=~no[P]
    Q=np.where(m,-1,P); own=np.where(m,P,-2)
    for _ in range(12):
        todo=Q==-1
        if not todo.any(): break
        N=Q.copy()
        for d,ax in((1,0),(-1,0),(1,1),(-1,1)):
            v=np.roll(Q,d,ax); g=(N==-1)&(v>0)&(v!=own); g&=ok[np.maximum(v,0)]&(grp[np.maximum(v,0)]==grp[P]); N[g]=v[g]
        if (N==Q).all(): break
        Q=N
    Q=np.where(Q==-1,P,Q)
    for i,b in enumerate(nd.find_objects(Q),1):     # drop detached bits
        if b is None or not landp[i]: continue
        L,c=nd.label(Q[b]==i)
        if c<2 or nd.label(P[bx[i-1]]==i)[1]>1: continue
        big=1+np.argmax(np.bincount(L.ravel())[1:])
        for j in range(1,c+1):
            if j==big: continue
            ys,xs=np.where(L==j); ys=ys+b[0].start; xs=xs+b[1].start
            v=np.concatenate([Q[np.clip(ys+dy,0,P.shape[0]-1),(xs+dx)%P.shape[1]] for dy,dx in((0,1),(1,0),(0,-1),(-1,0))]); v=v[ok[v]&(v!=i)&(grp[v]==grp[i])]
            if len(v): Q[ys,xs]=np.bincount(v).argmax()
    # a piece that only foreign land could take: leave that noodle alone
    bad={i for i,b in enumerate(nd.find_objects(Q),1) if b and landp[i] and i in info and nd.label(Q[b]==i)[1]>nd.label(P[bx[i-1]]==i)[1]}-skip
    if bad: return strip(P,landp,set(keep)|bad,ok,grp)
    return Q,info,skip,thinall
def fatten(P,landp,ids,goal=110,donor_min=100,ok=None,grp=None):
    """Provinces that are thin all over: grow a round body at the widest spot, taken from large enough neighbours."""
    Q=P.copy(); H,W=P.shape; area=np.bincount(P.ravel(),minlength=len(landp))
    for i in sorted(ids):
        ys,xs=np.where(P==i); w=(slice(max(0,ys.min()-14),ys.max()+15),slice(max(0,xs.min()-14),xs.max()+15)); z=Q[w]; me=z==i
        f=nd.gaussian_filter(me.astype(float),2.5); cy,cx=np.unravel_index(np.where(me,f,-1).argmax(),f.shape)
        yy,xx=np.indices(z.shape); d=np.hypot(yy-cy,xx-cx)
        for r in np.arange(2,9,.5):
            disc=(d<=r)&((ok[z]&(grp[z]==grp[i]))|me)&((area[z]>=donor_min)|me); L,_=nd.label(disc|me); new=L==L[cy,cx]
            if (disc&new).sum()>=goal: break
        for j in np.unique(z[new&~me]):     # a donor keeps one piece and 70% of its land
            left=(z==j)&~new
            if left.sum()<.7*area[j] or nd.label(left)[1]>1: new&=~((z==j)&~me)
        z[new]=i
    return Q
