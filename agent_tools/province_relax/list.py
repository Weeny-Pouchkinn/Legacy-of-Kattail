from common import *
import pickle
O,Q=np.load("P.npy"),np.load("Q.npy"); (t,mn,k,a),landp,_,_=pickle.load(open("audit.pkl","rb")); i1,i2=pickle.load(open("nood.pkl","rb")); e=pickle.load(open("extra.pkl","rb")); st=groups("../history/states/*.txt"); t2=audit(Q,landp)[0]
W=lambda Z:{x for z in pairs(Z) for x,y in(z,z[::-1]) if landp[x] and not landp[y]}; dry=W(O)-W(Q); SP=e['SP']
ys,xs=np.indices(O.shape); c=np.maximum(np.bincount(O.ravel(),minlength=len(t)),1); cy=np.bincount(O.ravel(),ys.ravel(),len(t))/c; cx=np.bincount(O.ravel(),xs.ravel(),len(t))/c
ps=[p for p in range(1,len(t)) if t[p] or p in i1 or t2[p] or p in i2 or p in SP]
with open("fugly.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow("province state x y area noodle_before tier_before noodle_after tier_after loses_sea locked".split())
    for p in sorted(ps,key=lambda p:(-i1.get(p,0),t[p] or 9)): w.writerow([p,st.get(p,''),int(cx[p]),int(cy[p]),a[p],i1.get(p,0),t[p],i2.get(p,0),t2[p],'yes' if p in dry else '',' + '.join(sorted(e['why'][p])) if p in SP else ''])
F=lambda t,i:sum(1 for p in range(1,len(t)) if t[p] or p in i); print('flagged',F(t,i1),F(t2,i2),'of which locked',sum(1 for p in SP if t2[p] or p in i2),'dry',len(dry))
