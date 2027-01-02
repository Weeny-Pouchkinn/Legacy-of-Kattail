from base import *
from scipy import ndimage as nd
def local(P,r):
    """share of a disc (radius r) around each pixel that belongs to the same province"""
    c=np.zeros(P.shape,np.uint8); n=0; H=P.shape[0]
    for dy in range(-r,r+1):
        for dx in range(-r,r+1):
            if dy*dy+dx*dx>r*r+1: continue
            n+=1; a=slice(max(0,dy),H+min(0,dy)); b=slice(max(0,-dy),H+min(0,-dy))
            Q=np.roll(P,dx,1) if dx else P
            c[b]+=(P[b]==Q[a])
    return c/np.float32(n)
if __name__=="__main__":
    import time; t=time.time(); P,typ,ter=load(); n=max(typ)+1
    land=np.zeros(n,bool); [land.__setitem__(i,v=='land') for i,v in typ.items()]; land[0]=0
    area=np.bincount(P.ravel(),minlength=n); ok=land&(area>=40)
    for r in(4,5,6):
        F=local(P,r); np.save(f"F{r}.npy",F); mn=nd.minimum(F,P,np.arange(n))
        for th in (.2,.25,.3): 
            k=np.bincount(P.ravel(),weights=(F<th).ravel(),minlength=n)
            print(r,th,'px',{p:int(k[p]) for p in(17941,10506,11427,17051,17985,7079)},'provs>=1,3,6,10,15:',[int((ok&(k>=q)).sum()) for q in(1,3,6,10,15)])
        print(r,'min',{p:(round(float(mn[p]),2),f"p{(mn[ok]<mn[p]).mean()*100:.0f}") for p in(17941,10506,11427,17051,17985,7079)},round(time.time()-t))
