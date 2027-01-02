from base import *
from loc import local
from scipy import ndimage as nd
import re,glob,os
def audit(P,landp):
    """tiers: 1 arm/neck, 2 needle, 3 sharp corner. thin = pixels to relax"""
    n=len(landp); W=~landp[P]; wet=nd.uniform_filter(W.astype(np.float32),7)>.08
    F5,F6=local(P,5),local(P,6); a=np.bincount(P.ravel(),minlength=n); idx=np.arange(n)
    f5=np.where(wet,1,F5); arm=(F6<.3)&~wet
    mn=nd.minimum(f5,P,idx); k=np.bincount(P.ravel(),weights=arm.ravel(),minlength=n)
    ok=landp&(a>=40); t=np.zeros(n,np.int8)
    t[ok&(mn<=.225)]=3; t[ok&(mn<=.185)]=2; t[ok&(k>=10)]=1
    thin=(t[P]>0)&((f5<=.225)|(arm&(t[P]==1)))
    return t,mn,k,a,thin
def pairs(P):
    h=np.concatenate([np.stack([P[:,:-1].ravel(),P[:,1:].ravel()],1)[(P[:,:-1]!=P[:,1:]).ravel()],np.stack([P[:-1].ravel(),P[1:].ravel()],1)[(P[:-1]!=P[1:]).ravel()],np.stack([P[:,-1],P[:,0]],1)[P[:,-1]!=P[:,0]]])
    h.sort(1); c,k=np.unique(h[:,0].astype(np.int64)*100000+h[:,1],return_counts=True)
    return {(int(v//100000),int(v%100000)):int(q) for v,q in zip(c,k)}
def owner_groups(n):
    """number of the owning country for each province; water and ownerless land get their own numbers"""
    st=groups("../history/states/*.txt"); g=np.zeros(n,np.int32); ids={}
    for f in glob.glob(M+"../history/states/*.txt"):
        i=int(re.match(r"\d+",os.path.basename(f))[0]); t=re.sub(r"#.*","",open(f,encoding="utf-8-sig",errors="replace").read()); m=re.search(r"\bowner\s*=\s*(\w+)",t)
        ids[i]=m[1] if m else f"none{i}"
    no={o:k for k,o in enumerate(sorted(set(ids.values())),1)}
    for p,i in st.items():
        if p<n: g[p]=no[ids[i]]
    return g
def groups(pat):
    o={}
    for f in glob.glob(M+pat):
        t=re.sub(r"#.*","",open(f,encoding="utf-8-sig",errors="replace").read()); i=int(re.match(r"\d+",os.path.basename(f))[0])
        for b in re.findall(r"provinces\s*=\s*\{([^}]*)\}",t): 
            for p in b.split(): o[int(p)]=i
    return o
