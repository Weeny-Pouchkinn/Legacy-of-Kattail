from common import *
import pickle
P,Q=np.load("P.npy"),np.load("Q.npy"); (t,mn,k,a),landp,need,fz=pickle.load(open("audit.pkl","rb"))
riv=np.array(Image.open(M+"rivers.bmp"))<12; near=nd.binary_dilation(riv,np.ones((3,3)))
def share(Z):
    o={}
    for dy,dx in((0,1),(1,0)):
        A,B=Z[:3072-dy,:4096-dx],Z[dy:,dx:]; w=(A!=B)&landp[A]&landp[B]; r=(near[:3072-dy,:4096-dx]&near[dy:,dx:])[w]
        for u,v,q in zip(A[w].tolist(),B[w].tolist(),r.tolist()):
            e=o.setdefault((u,v) if u<v else (v,u),[0,0]); e[0]+=1; e[1]+=q
    return o
x,y=share(P),share(Q); R=lambda e:e[1]/e[0]>=.6
rp=[z for z in x if R(x[z])]; print('river-following pairs',len(rp),'still adjacent',sum(z in y for z in rp),'still >=60% on river',sum(z in y and R(y[z]) for z in rp))
st=groups("../history/states/*.txt"); imp={}
for f in glob.glob(M+"../history/states/*.txt"):
    s=open(f,encoding="utf-8-sig",errors="replace").read(); i=int(re.match(r"\d+",os.path.basename(f))[0]); ow=re.search(r"owner\s*=\s*(\w+)",s); imp[i]=(bool(re.search(r"^\s*impassable\s*=\s*yes",s,re.M)),ow and ow[1])
I=lambda p:imp.get(st.get(p),(0,0))[0]; O=lambda p:imp.get(st.get(p),(0,0))[1]
new=[z for z in y if z not in x]; lost=[z for z in x if z not in y]
pi=[p for p in st if I(p)]; nbi=set()
for u,v in x:
    if I(u)!=I(v): nbi.add((u,v))
touch={}; [touch.setdefault(p,set()).add(q) for u,v in nbi for p,q in((u,v),(v,u)) if I(q)]
print('impassable provs',len(pi),'new passable links around an impassable province',[z for z in new if not I(z[0]) and not I(z[1]) and touch.get(z[0],set())&touch.get(z[1],set())][:20])
cp=lambda s:{tuple(sorted((O(u),O(v)))) for u,v in s if O(u) and O(v) and O(u)!=O(v)}
print('country pairs gained',cp(y)-cp(x),'lost',cp(x)-cp(y))
print('sanity: country pairs total',len(cp(x)),len(cp(y)),'owned states',sum(bool(v[1]) for v in imp.values()))
