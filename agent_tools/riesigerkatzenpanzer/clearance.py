"""Aircraft and missiles against hull and each other, over every fourth attack frame from PART (0-3). python clearance.py WORK PART"""
import sys,json,numpy as np
from scipy.spatial import cKDTree
S,part=sys.argv[1],int(sys.argv[2])
r=json.load(open(S+'/out/rig.json'));w=np.load(S+'/out/w_attack.npy').astype(float);g=np.load(S+'/out/final.npz');ix={n:i for i,n in enumerate(r['order'])};piv=np.array(r['pivot'])
fly=[n for n in ix if n.startswith(('Heli','Jet'))];skip=[ix[n] for n in ix if n.startswith(('Heli','Jet','Rotor','Crack','Missile'))]
g=dict(g);g['b']=g['b'][:,0];m=~np.isin(g['b'],skip);p=g['p'][m].astype(float);b=g['b'][m];rg=np.random.default_rng(0);ar=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
k=rg.choice(len(p),120000,p=ar/ar.sum());u=rg.random((len(k),2));u[u.sum(1)>1]=1-u[u.sum(1)>1];q=p[k,0]+(p[k,1]-p[k,0])*u[:,:1]+(p[k,2]-p[k,0])*u[:,1:];qb=b[k]
def put(f,i,v): return v@w[f,i,:9].reshape(3,3).T+w[f,i,9:]
shape={n:np.unique(g['p'][np.isin(g['b'],[ix[n]]+([ix['Rotor'+n[4:]]] if n[:4]=='Heli' else []))].reshape(-1,3).round(2),axis=0).astype(float)-piv[ix[n]] for n in fly}
rest={n:w[0,ix[n],9:] for n in fly}
def closest(f):
    h=np.einsum('nij,nj->ni',w[f,qb,:9].reshape(-1,3,3),q-piv[qb])+w[f,qb,9:];T=cKDTree(h);o={}
    for n in fly:
        c=put(f,ix[n],shape[n]);d,i=T.query(c);j=d.argmin();o[n]=(d[j],r['order'][qb[i[j]]],c)
    return o
hits={};pairs={}
for f in range(part,401,4):
    o=closest(f)
    for n in fly:
        d,who,c=o[n];pos=w[f,ix[n],9:];up=pos[2]-rest[n][2]
        if d<.12 and up>.6: hits.setdefault((n,who),[]).append((f/20,round(float(d),2),pos.round(1).tolist()))
    for i,a in enumerate(fly):
        for e in fly[i+1:]:
            if np.linalg.norm(w[f,ix[a],9:]-w[f,ix[e],9:])<3:
                d=cKDTree(o[a][2]).query(o[e][2])[0].min()
                if d<.15: pairs.setdefault((a,e),[]).append((f/20,round(float(d),2)))
near={}
for f in range(part,401,4):
    h=None
    for k in range(1,5):
        i=ix[f'Missile{k}'];pos=w[f,i,9:]
        if np.abs(pos-[0,0,3]).max()<.01: continue
        t0=max(m[0] for m in r['missiles'] if m[2]==k-1 and m[0]<=f/20+.001)
        if f/20-t0<.3: continue   # leaving the tube
        if h is None: h=np.einsum('nij,nj->ni',w[f,qb,:9].reshape(-1,3,3),q-piv[qb])+w[f,qb,9:];T=cKDTree(h)
        d,j=T.query(pos)
        if d<.6: near.setdefault((k,r['order'][qb[j]]),[]).append((f/20,round(float(d),2),pos.round(1).tolist()))
        for n in fly:
            d=np.linalg.norm(pos-w[f,ix[n],9:])
            if d<1.2: near.setdefault((k,n),[]).append((f/20,round(float(d),2)))
print('MISSILES',part,near)
print('PART',part,'hull',{k:(len(v),v[0],v[-1][0]) for k,v in hits.items()},'pairs',{k:(len(v),v[0],v[-1][0]) for k,v in pairs.items()})
