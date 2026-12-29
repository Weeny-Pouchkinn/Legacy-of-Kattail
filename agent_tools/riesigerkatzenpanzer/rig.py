"""Bones, clips and game files for the Riesigerkatzenpanzer. Model space: x forward, y left, z up. Game: x left, y up, -z forward."""
import sys,json,re
import numpy as np
from math import sin,cos,pi,radians
from scipy.interpolate import CubicSpline,PchipInterpolator
S=sys.argv[1];sys.path.insert(0,__file__.replace('\\','/').rsplit('/',2)[0])
import install_ships as I,install_aircraft as A,vehicle_camo as V
from pathlib import Path
# Everything below works in the builder's own units. Only the exported files are resized and moved.
SIZE=21.1/26.8       # hull as long as the hull of the giant Tiger it replaced
BACK=1.5             # game units the vehicle always sits behind its map position
FIGHT_BACK=4.5       # and how much further it pulls back to fight
SQUEEZE=4.           # cracks are stored this much smaller and enlarged by their bones: the game selects units by the box round the stored mesh
NAME='lok_riesigerkatzenpanzer';OUT=Path(S)/'out';FPS=20
G=np.array([[0,1,0],[0,0,1],[-1,0,0.]])
g=np.load(S+'/out/geo.npz');names=json.load(open(S+'/names.json'));base=[n.split('.')[0] for n in names]
P,N,U,O=g['p'].astype(float),g['n'].astype(float),g['u'].astype(float),g['o'];isbelt=g['b']
box={i:(P[O==i].reshape(-1,3).min(0),P[O==i].reshape(-1,3).max(0)) for i in np.unique(O)}
mid={i:(a+b)/2 for i,(a,b) in box.items()}
quad=lambda c:('F' if c[0]>0 else 'R')+('L' if c[1]>0 else 'R')
QS=('FL','FR','RL','RR')
bones={}   # name -> (parent, pivot)
def bone(n,pa,pv): bones[n]=(pa,np.asarray(pv,float))
own={}
bone('Root',None,(0,0,0));bone('Body','Root',(0,0,0));RINGS=5
for k in range(RINGS): bone(f'Crack{k+1}','Root',(0,0,0))
NM=4
for k in range(NM): bone(f'Missile{k+1}','Root',(0,0,3))
PIV=np.array([-.45,0,8.48]);bone('Sturmer','Body',PIV);bone('Barrel','Sturmer',(1.6,0,8.48))
fx=np.array([-3.62,-4.05,-4.5,-4.95])
bone('Flag1','Sturmer',(fx[0],-.75,10.1));bone('Flag2','Flag1',(fx[1],-.75,10.1));bone('Flag3','Flag2',(fx[2],-.75,10.1))
axis={}
def group(kinds,q,test=lambda c:True): return [i for i in box if base[i] in kinds and quad(mid[i])==q and test(mid[i])]
loc={}      # locator -> (bone, position)
for q in QS:
    sx,sy=(1 if q[0]=='F' else -1),(1 if q[1]=='L' else -1)
    r=mid[group(('ring',),q)[0]];bone('Flak'+q,'Body',(r[0],r[1],5.4));bone('FlakGun'+q,'Flak'+q,(r[0]+sx*.6,r[1],5.75))
    for i in group(('house4','sleeve4','finder','cupola'),q): own[i]='Flak'+q
    for i in group(('flak','brake'),q): own[i]='FlakGun'+q
    b=[mid[i]+[sx*.12,0,0] for i in group(('brake',),q)];b=sorted(b,key=lambda c:(c[2],c[1]))
    for k,c in enumerate(b): loc[f'flak{q}{k+1}']=('FlakGun'+q,c)
    f=[i for i in group(('flak',),q)];pts=np.concatenate([P[O==i].reshape(-1,3) for i in f]);w=np.linalg.svd(pts-pts.mean(0),full_matrices=False)[2]
    axis['FlakGun'+q]=np.array([cos(radians(10))*sx,0,sin(radians(10))])
    d=mid[group(('bigdrum',),q)[0]];bone('Big'+q,'Body',(d[0],d[1],3.8))
    for i in group(('bigdrum','bigslot','bigshield','bigport','bigring'),q): own[i]='Big'+q
    t=group(('tgun',),q);bo=[i for i in group(('bore',),q) if abs(mid[i][0])>9][0]
    for i in t+[bo]: own[i]='BigGun'+q
    root=min((mid[i] for i in t),key=lambda c:abs(c[0]));ax=mid[bo]-root;ax/=np.linalg.norm(ax);axis['BigGun'+q]=ax
    bone('BigGun'+q,'Big'+q,root);loc['big'+q]=('BigGun'+q,mid[bo]+ax*.1)
    c=mid[group(('casedrum',),q)[0]];bone('Case'+q,'Body',c)
    for i in group(('casedrum','caseshield','casegun'),q): own[i]='Case'+q
    cg=max((mid[i] for i in group(('casegun',),q)),key=lambda c:abs(c[0]));loc['case'+q]=('Case'+q,cg+[sx*.12,0,0])
    bw=group(('bow',),q);tip=max(bw,key=lambda i:abs(mid[i][0]));axis['Bow'+q]=np.array([sx,0,0.]);m=mid[tip].copy();m[0]=sx*13.45;loc['bow'+q]=('Bow'+q if sx>0 else 'Body',m)
    if sx>0:
        bone('Bow'+q,'Body',mid[tip]-[1,0,0])
        for i in bw: own[i]='Bow'+q
    if sx>0:
        for k,inner in ((1,True),(2,False)):
            gs=group(('ciwsgun',),q,lambda c:(abs(c[1])<3)==inner);rg=[i for i in group(('ciws',),q,lambda c:(abs(c[1])<3)==inner) if abs(mid[i][0])>12]
            pts=[P[O==i].reshape(-1,3) for i in gs];ln=max(gs,key=lambda i:1);v=np.linalg.svd(pts[0]-pts[0].mean(0),full_matrices=False)[2][0];v*=np.sign(v[0])
            n=f'Ciws{q}{k}';cc=np.mean([mid[i] for i in gs],0);bone(n,'Body',cc);axis[n]=v
            for i in gs+rg: own[i]=n
            loc[f'ciws{q}{k}']=(n,cc+v*.62)
    h=mid[group(('heli',),q)[0]];rt=[i for i in group(('rotor','mast'),q) if np.hypot(*(mid[i]-h)[:2])<.62];rot=[i for i in rt if base[i]=='rotor']
    rc=np.concatenate([P[O==i].reshape(-1,3) for i in rot]).mean(0);hb=box[group(('heli',),q)[0]]
    nose=np.sign(rc[0]-(hb[0][0]+hb[1][0])/2);bone('Heli'+q,'Root',(rc[0],rc[1],5.33));bone('Rotor'+q,'Heli'+q,rc);axis['Heli'+q]=nose
    own[group(('heli',),q)[0]]='Heli'+q
    for i in rt: own[i]='Rotor'+q if base[i]=='rotor' else 'Heli'+q
    loc['heli'+q]=('Heli'+q,(rc[0]+nose*.5,rc[1],5.3))
for k,i in enumerate([i for i in box if base[i]=='f15c']):
    n=f'Jet{k+1}';bone(n,'Root',mid[i]);own[i]=n;axis[n]=np.sign(mid[i][0]);loc[n.lower()]=(n,mid[i]+[axis[n]*.62,0,0]);loc[n.lower()+'_tail']=(n,mid[i]-[axis[n]*.55,0,0])
for i in box:
    if base[i] in('sleeve','recup','trunnion','breech','breechport','breechtop','pole'): own[i]='Sturmer'
    if base[i] in('barrel','bands'): own[i]='Barrel'
loc['sturmer']=('Sturmer',np.array([10.1,0,8.48]));loc['sturmer_front']=('Sturmer',np.array([16.1,0,8.48]));loc['breech']=('Sturmer',np.array([-4.1,0,8.4]))
for k,(x,y,z) in enumerate([(3.5,-1.2,6.6),(3.5,1.2,6.6),(2.95,-1.2,7.57),(2.95,1.2,7.57)]): loc[f'twin{k+1}']=('Body',np.array([x,y,z]))
for k,(x,y,z) in enumerate([(-6.35,-1,6.8),(-6.35,1,6.8),(-6.35,-1,6.4),(-6.35,1,6.4)]): loc[f'rear{k+1}']=('Body',np.array([x,y,z]))
# dust: rear and front of each track, along both sides, and the wide trail behind
for k,(x,y) in enumerate([(-13,-3.8),(-13,3.8),(3,-3.8),(3,3.8),(-5,-1.2),(-5,1.2)]): loc[f'tracks{k+1}']=('Root',np.array([x,y,.1]))
for k,(x,y) in enumerate([(9,-5.3),(9,5.3),(-1,-5.3),(-1,5.3),(-9,-5.3),(-9,5.3)]): loc[f'side{k+1}']=('Root',np.array([x,y,.1]))
loc['trail']=('Root',np.array([-14,0,.1]));loc['bow_wave']=('Root',np.array([13,0,.1]));loc['shock']=('Root',np.array([0,0,.15]));loc['end1']=('Root',np.array([13.6,0,.1]));loc['end2']=('Root',np.array([-13.6,0,.1]));loc['skirtdust']=('Root',np.array([0,0,.15]))
# game units from the map position. A screenshot shows the enemy about 10 ahead, with soldiers about 7 tall.
# Fire lands 12 to 15 ahead, because units stand further apart in big provinces (user decision)
TG=[(12.5,-2.5),(13.5,2.5),(12,-4.2),(12.5,4.2),(14,-.6),(15,-3),(14.7,3.2),(12,1.2)];AIR=[(12.5,-2.5,5.5),(13.5,2.5,6.5),(12,-1.2,7),(14,1.2,5)]
ahead=lambda x:(x+BACK+FIGHT_BACK)/SIZE   # the enemy does not move when the tank shrinks or pulls back
TG=[(ahead(x),y/SIZE) for x,y in TG];AIR=[(ahead(x),y/SIZE,z/SIZE) for x,y,z in AIR]
for k,(x,y) in enumerate(TG): loc[f'target{k+1}']=('Root',np.array([x,y,.1]))
for k,p in enumerate(AIR): loc[f'air{k+1}']=('Root',np.array(p,float))
loc['muzzle_ring']=('Sturmer',np.array([10.6,0,8.48]))
for k,(x,y) in enumerate([(4,-6.2),(4,6.2),(-7,-6.2),(-7,6.2)]): loc[f'flank{k+1}']=('Root',np.array([x,y,.1]))
for k in range(NM): loc[f'missile{k+1}']=(f'Missile{k+1}',np.array([-.5,0,3.]))
# launch tubes: the front pods and the open silo cells; side batteries: the small turrets along both decks
TUBE={}
for q in('FL','FR'):
    c=sorted((mid[i] for i in group(('podnose',),q)),key=lambda c:(c[2],c[1]));
    for j,i in enumerate((0,2,5,7,8,10)): TUBE[f'pod{q}{j+1}']=(c[i],np.array([cos(radians(24)),0,sin(radians(24))]))
    c=sorted((mid[i] for i in box if base[i]=='silonose' and (mid[i][1]>0)==(q=='FL')),key=lambda c:-c[0])
    for j,m in enumerate(c[:6]): TUBE[f'silo{q}{j+1}']=(m,np.array([0,0,1.]))
for n,(p,d) in TUBE.items(): loc[n]=('Body',p+d*.1)
SIDE=[]
for s_ in(1,-1):
    tips=sorted(([box[i][0][0]/2+box[i][1][0]/2,(box[i][1] if s_>0 else box[i][0])[1],box[i][1][2]] for i in box if base[i]=='smallgun' and mid[i][1]*s_>0),key=lambda c:(round(c[2]),-c[0]))
    prs=[(np.array(a)+np.array(b))/2 for a,b in zip(tips[::2],tips[1::2])]
    for j,p in enumerate(prs): n=f"side_gun{'L' if s_>0 else 'R'}{j+1}";loc[n]=('Body',p);SIDE.append(n)
# joints that never fire on their own are folded into their mounts, which leaves room under the game's limit of 50 bones
FOLD={'BigGunRL':'Body','BigGunRR':'Body','BigRL':'Body','BigRR':'Body','FlakGunRL':'FlakRL','FlakGunRR':'FlakRR'}
own={i:FOLD.get(b,b) for i,b in own.items()};loc={n:(FOLD.get(b,b),p) for n,(b,p) in loc.items()}
for b in FOLD: del bones[b]
order=list(bones);assert len(order)<=50,len(order);ix={n:i for i,n in enumerate(order)}
# every muzzle point looks along its barrel: effects leave along the point's own -z
def aim(n,b):
    if n=='muzzle_ring': return np.array([[0,0,1.],[0,-1,0],[1,0,0]])   # its 'up' is the barrel, so flat rings stand across the shot
    if n in TUBE: d=TUBE[n][1]+np.array([1e-6,0,0]);l=np.array([0,1.,0]);return np.c_[d,l,np.cross(d,l)]
    if n.startswith('side_gun'): d=np.array([0,1. if n[8]=='L' else -1.,.4]);d/=np.linalg.norm(d);l=np.cross([0,0,1.],d);l/=np.linalg.norm(l);return np.c_[d,l,np.cross(d,l)]
    if b.startswith(('Heli','Jet')): d=np.array([axis[b]*(-1. if n.endswith('_tail') else 1.),0,0])
    elif b.startswith('Case'): d=np.array([1. if b[4]=='F' else -1.,0,0])
    elif b in axis: d=axis[b]
    elif n.startswith('rear') or n in('bowRL','bowRR','breech'): d=np.array([-1.,0,0])
    else: d=np.array([1.,0,0])
    d=np.asarray(d,float)/np.linalg.norm(d);l=np.cross([0,0,1.],d);l/=np.linalg.norm(l);return np.c_[d,l,np.cross(d,l)]
def turn(M):
    M=G@M@G.T;w=np.sqrt(max(0,1+np.trace(M)))/2
    c=(M+np.eye(3))[:,int(np.argmax(np.diag(M)))]   # the axis of an exact half turn
    q=np.array([*c,0]) if w<1e-4 else np.array([(M[2,1]-M[1,2])/(4*w),(M[0,2]-M[2,0])/(4*w),(M[1,0]-M[0,1])/(4*w),w]);return q/np.linalg.norm(q)
# ---------------- triangles
tb=np.array([ix[own.get(i,'Body')] for i in O]);flag=np.array([base[i]=='flag' for i in O])
rng=np.random.default_rng(11);cr=[];ct=[]
DEEP=.12   # each ring slopes down by this much outwards, so raising it uncovers the crack from the inside out
def crack(p,a,L,w,depth=0,t0=0.,speed=6.,loose=False):
    n=(14 if not loose else 8) if depth==0 else 5;a0_=a;when=lambda k:t0+L*k/n/speed;pts=[np.array(p,float)]
    for k in range(n): a=a0_+(a-a0_)*.8+rng.normal(0,.36 if depth==0 else .5);pts.append(pts[-1]+L/n*np.array([cos(a),sin(a)]))
    for k in range(n):
        d=pts[k+1]-pts[k];m=np.array([-d[1],d[0]])/np.linalg.norm(d);w0,w1=w*(1-k/n)*(1 if k else .06 if loose else .8),w*(1-(k+1)/n);a0,b0,a1,b1=pts[k]+m*w0,pts[k]-m*w0,pts[k+1]+m*w1,pts[k+1]-m*w1
        cr.append([b0,b1,a0]);ct.append([when(k),when(k+1),when(k)])
        if w1>0: cr.append([b1,a1,a0]);ct.append([when(k+1),when(k+1),when(k)])
        if depth<2 and ((abs(pts[k+1][0])>12 or abs(pts[k+1][1])>4.6) and k<n-2 and rng.random()<.75 if depth==0 else k==1): crack(pts[k+1],a+rng.choice([-1,1])*rng.uniform(.6,1.1),(rng.uniform(2.2,4.5) if depth==0 else L*.5),w*(1-(k+1)/n)*.8,depth+1,when(k+1),speed)
# every crack runs outwards from the middle of the tank; a ring is six units of ground, whichever way it goes
RUN=6.;edge=lambda a:min(12.8/max(abs(cos(a)),1e-6),5.2/max(abs(sin(a)),1e-6))
for k in range(30):
    a=2*pi*(k+.5)/30;a=np.arctan2(sin(a)*.62,cos(a))+rng.uniform(-.07,.07)   # closer together towards the ends, so the long sides are not overcrowded
    crack((1.5*cos(a),1.5*sin(a)),a,edge(a)+rng.uniform(6,11.5),.3,0,1.5/RUN,RUN)
for k in range(30):
    a=2*pi*k/30+rng.uniform(-.09,.09);r=edge(a)+rng.uniform(2.5,8);crack((r*cos(a),r*sin(a)),a+rng.normal(0,.4),rng.uniform(3,6),.11,0,r/RUN,RUN,True)
C=np.array(cr);CT=np.array(ct);CT=np.clip(CT*RINGS/max(CT.max(),1e-9),0,RINGS-1e-6) if CT.max()>RINGS else np.clip(CT,0,RINGS-1e-6);C=np.concatenate([C,np.zeros((*C.shape[:2],1))],-1);ar=np.cross(C[:,1]-C[:,0],C[:,2]-C[:,0])[:,2];C[ar<0]=C[ar<0][:,::-1];CT[ar<0]=CT[ar<0][:,::-1];CT=CT[np.abs(ar)>1e-6];C=C[np.abs(ar)>1e-6];C[:,:,2]=-DEEP*(CT-np.floor(CT));CB=np.array([ix[f'Crack{k+1}'] for k in range(RINGS)])[np.floor(CT).astype(int)]
sw=np.array([2.5/8,.006])
# one plain missile, copied to every missile bone
def missile():
    r,t=.085,[];ang=[2*pi*k/6 for k in range(7)];c=[np.array([0,cos(a)*r,sin(a)*r]) for a in ang];X=lambda x:np.array([x,0,0])
    for a_,b_ in zip(c,c[1:]): t+=[(X(-.5)+a_,X(.3)+a_,X(.3)+b_),(X(-.5)+a_,X(.3)+b_,X(-.5)+b_),(X(.3)+a_,X(.55),X(.3)+b_),(X(-.5)+a_,X(-.5)+b_,X(-.5))]
    for a in(pi/4,3*pi/4,5*pi/4,7*pi/4):
        o=np.array([0,cos(a),sin(a)])*.24;f=(X(-.5),X(-.5)+o,X(-.15));t+=[f,f[::-1]]
    t=np.array(t);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);m=t.mean(1)-[-.05,0,0];m[:,0]*=.2;w_=((n*m).sum(1)<0);w_[-8:]=False;t[w_]=t[w_][:,::-1];n[w_]*=-1;return t,n/np.linalg.norm(n,axis=1,keepdims=True)
mt,mn=missile();muv=U[[k for k in range(len(O)) if base[O[k]]=='podnose'][0]][0]
MT=np.concatenate([mt+bones[f'Missile{k+1}'][1] for k in range(NM)]);MN=np.repeat(np.tile(mn,(NM,1))[:,None],3,1);MB=np.repeat([ix[f'Missile{k+1}'] for k in range(NM)],len(mt))
P2=np.concatenate([P,P[flag][:,::-1],C,MT]);N2=np.concatenate([N,-N[flag][:,::-1],np.tile([0,0,1.],(len(C),3,1)),MN]);U2=np.concatenate([U,U[flag][:,::-1],np.tile(sw,(len(C),3,1)),np.tile(muv,(len(MT),3,1))])
three=lambda b:np.repeat(np.asarray(b)[:,None],3,1);no=np.zeros(len(C)+len(MT),bool)
B2=np.concatenate([three(tb),three(tb[flag]),CB,three(MB)]);F2=np.concatenate([flag,flag[flag],no]);K2=np.concatenate([isbelt,isbelt[flag],no]);print('CRACKS',len(C),'triangles, missile',len(mt))
def pack(m,belt=False):
    p,n,u=P2[m].reshape(-1,3),N2[m].reshape(-1,3),U2[m].reshape(-1,2).copy();b=B2[m].ravel();f=np.repeat(F2[m],3)
    idx=np.full((len(p),4),-1);w=np.zeros((len(p),4));idx[:,0]=b;w[:,0]=1
    if f.any():   # the flag bends smoothly between its three bones; the hoist stays on the pole
        s=np.clip((fx[0]-p[f,0])/(fx[0]-fx[3]),0,1.3)*3;W=np.stack([np.clip(1-s*1.4,0,1),np.clip(1-np.abs(s-1)*1.,0,1),np.clip(1-np.abs(s-2),0,1),np.clip(s-2,0,1)],1);W/=W.sum(1,keepdims=True)
        idx[f]=[ix['Sturmer'],ix['Flag1'],ix['Flag2'],ix['Flag3']];w[f]=W
    if belt:   # base game tread texture: the pattern runs along v, and must run towards the rear on the ground
        along,across=u[:,0].copy(),u[:,1].copy();low=(p[:,2]<.12);k=np.sign(np.corrcoef(along[low],p[low,0])[0,1]);u=np.c_[.475+.48*np.clip(across/.5,0,1),k*along]
    else: u[:,1]=1-u[:,1]
    if belt: pass
    key=np.c_[p.round(5),n.round(3),u.round(6),idx,w.round(4)];_,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.ravel()
    a=dict(p=(p[first]@G.T).astype('f4'),n=(n[first]@G.T).astype('f4'),u0=u[first].astype('f4'),tri=inv.reshape(-1,3)[:,::-1].copy(),ix=idx[first],w=w[first].astype('f4'))
    a['n']/=np.linalg.norm(a['n'],axis=1,keepdims=True)
    q=a['p'][a['tri']];ok=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)>1e-9;a['tri']=a['tri'][ok]
    donor=V.read_mesh(Path('gfx/models/units/atomic_tank/lok_atomic_tank.mesh'))[1];return I.tangents(a,donor)
main,tracks=pack(~K2),pack(K2,True)
MOVED=G@np.array([-BACK,0,0]);small=[ix[n] for n in order if n.startswith('Crack')];aside=small+[ix[n] for n in order if n.startswith('Missile')]
def section(a,shader,tex):
    a=dict(a);who=a['ix'][:,0];k=np.where(np.isin(who,small),SIZE/SQUEEZE,SIZE);a['p']=(a['p']*k[:,None]+MOVED).astype('f4')
    p=a['p'][~np.isin(who,aside)];lo,hi=p.min(0),p.max(0);c=(lo+hi)/2;out=A.head(3,'mesh')
    for k in('p','n','ta','u0'): out+=A.prop(k,a[k])
    out+=A.prop('tri',a['tri'],'i')+A.prop('boundingsphere',[*c,np.linalg.norm(p-c,axis=1).max()])+A.head(4,'aabb')+A.prop('min',lo)+A.prop('max',hi)
    out+=A.head(4,'material')+A.prop('shader',[shader],'s')
    for k,f in zip(('diff','n','spec'),tex): out+=A.prop(k,[f],'s')
    return out+A.head(4,'skin')+A.prop('bones',[4 if (a['w'][:,1]>0).any() else 1],'i')+A.prop('ix',a['ix'],'i')+A.prop('w',a['w'])
data=b'@@b@'+A.prop('pdxasset',[1,0],'i')+A.head(1,'object')+A.head(2,'riesigerkatzenpanzerShape')+section(main,'PdxMeshAdvanced',(NAME+'_grey.dds','fleet_normal.dds','fleet_spec.dds'))+section(tracks,'PdxMeshAdvancedAnim',('treads_big_diffuse.dds','treads_big_normal.dds','treads_big_specular.dds'))
data+=A.head(3,'skeleton')
for n in order:
    pa,pv=bones[n];data+=A.head(4,n)+A.prop('ix',[ix[n]],'i')+(A.prop('pa',[ix[pa]],'i') if pa else b'')+A.prop('tx',[1,0,0,0,1,0,0,0,1,*-(G@pv*SIZE+MOVED)])
data+=A.head(1,'locator')   # fx_ keeps the names apart from the bones, which the game can also use as nodes
for n,(b,p) in loc.items(): data+=A.head(2,'fx_'+n)+A.prop('p',SIZE*G@(np.asarray(p,float)-bones[b][1]))+A.prop('q',turn(aim(n,b)))+A.prop('pa',[b],'s')
(OUT/(NAME+'.mesh')).write_bytes(data)
print('MESH',len(main['tri']),'+',len(tracks['tri']),'triangles',len(main['p']),'+',len(tracks['p']),'vertices',len(order),'bones',len(loc),'locators',round(len(data)/1e6,2),'MB')
# ---------------- motion helpers
def R(ax,a):
    ax=np.asarray(ax,float);ax=ax/np.linalg.norm(ax);K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]);return np.eye(3)+sin(a)*K+(1-cos(a))*K@K
def quat(M):
    w=np.sqrt(max(0,1+M[0,0]+M[1,1]+M[2,2]))/2
    if w>.05: v=np.array([M[2,1]-M[1,2],M[0,2]-M[2,0],M[1,0]-M[0,1]])/(4*w)
    else:
        i=int(np.argmax(np.diag(M)));j,k=(i+1)%3,(i+2)%3;s=np.sqrt(max(1e-12,1+M[i,i]-M[j,j]-M[k,k]))*2;v=np.zeros(3);v[i]=s/4;v[j]=(M[j,i]+M[i,j])/s;v[k]=(M[k,i]+M[i,k])/s;w=(M[k,j]-M[j,k])/s
    q=np.array([*v,w]);return q/np.linalg.norm(q)
ease=lambda t,a,b:(lambda s:s*s*(3-2*s))(np.clip((t-a)/(b-a),0,1))
def write(clip,frames,pose):
    """pose(t) gives {bone: (shift, turn)} against the parent, both in model axes."""
    T={n:[] for n in order};Q={n:[] for n in order};world=[]
    for f in range(frames):
        ps=pose(f/FPS,f);W={}
        for n in order:
            pa,pv=bones[n];d,M=ps.get(n,(np.zeros(3),np.eye(3)));lp=(pv-(bones[pa][1] if pa else 0))+np.asarray(d)
            q=quat(G@M@G.T);
            if Q[n] and np.dot(q,Q[n][-1])<0:q=-q
            T[n].append(G@lp*SIZE+(0 if pa else MOVED*(1+(FIGHT_BACK/BACK if clip=='attack' else 0))));Q[n].append(q);WP=W[pa] if pa else (np.eye(3),np.zeros(3));W[n]=(WP[0]@M,WP[0]@lp+WP[1])
        world.append([np.r_[W[n][0].ravel(),W[n][1]] for n in order])
    tr=[]
    for n in order:
        t,q=np.array(T[n]),np.array(Q[n]);tr.append((n,t if np.ptp(t,0).max()>1e-5 else t[:1],q if np.ptp(q,0).max()>1e-6 else q[:1]))
        assert np.abs(t[0]-t[-1]).max()<2e-3 and min(np.abs(q[0]-q[-1]).max(),np.abs(q[0]+q[-1]).max())<4e-3,(clip,n,t[0]-t[-1],q[0],q[-1])
    b=A.anim_file(FPS,tr,{n:SQUEEZE for n in order if n.startswith('Crack')});(OUT/f'{NAME}_{clip}.anim').write_bytes(b);np.save(OUT/f'w_{clip}.npy',np.array(world,'f4'));print('CLIP',clip,frames,'frames',sum(len(x[1])>1 or len(x[2])>1 for x in tr),'moving bones',round(len(b)/1e3),'kB')
Zup,Y=np.array([0,0,1.]),np.array([0,1.,0]);zero=np.zeros(3);I3=np.eye(3)
def sq(q): return (1 if q[0]=='F' else -1),(1 if q[1]=='L' else -1)
def flagpose(p,t,T,amp,n):
    for k in range(3): p[f'Flag{k+1}']=(zero,R(Zup,amp*(.55+.45*k)*sin(2*pi*n*t/T-1.15*k)+(.05*sin(2*pi*t/T))))
REST,AIM=radians(2.5),radians(-2.)   # the Sturmer rests slightly raised and dips to fire at the division in front
def calm(t,T):
    p={'Sturmer':(zero,R(Y,-REST))}
    for k,q in enumerate(QS):
        p['Flak'+q]=(zero,R(Zup,radians(9)*sin(2*pi*t/T+k*1.7)-radians(9)*sin(k*1.7)));p['Big'+q]=(zero,R(Zup,radians(3)*(sin(2*pi*t/T+k)-sin(k))))
    return p
def hide(p):
    for k in range(RINGS): p[f'Crack{k+1}']=((0,0,-4),I3)
def idle(t,f):
    p=calm(t,12);flagpose(p,t,12,.10,5);hide(p);return p
def move(t,f):   # level ride: no bobbing, only the turrets look about and the flag streams
    p=calm(t,8);flagpose(p,t,8,.42,8);hide(p);return p
# ---------------- attack
LOOP=20.;SHOT=7.0;VOL=(.6,3.1,9.6,12.0,14.4,16.8);STEP=.12
SEQ=['flakFL1','bigFL','flakFR1','bigFR','bowFL','flakFL3','bowFR','flakFR3','twin1','flakFL2','twin2','flakFR2','twin3','flakFL4','twin4','flakFR4']
shots=[(round(v+k*STEP,2),n) for v in VOL for k,n in enumerate(SEQ)]
CASE=[(3.4,'caseFL'),(3.6,'caseRL'),(3.5,'caseFR'),(3.7,'caseRR'),(10.6,'caseFL'),(10.8,'caseRL'),(10.7,'caseFR'),(10.9,'caseRR'),(15.4,'caseFL'),(15.6,'caseRL'),(15.5,'caseFR'),(15.7,'caseRR')]
def kick(t,times,amp,back): return sum(amp*(min((t-s)/.05,1) if t-s<.05 else max(0,1-(t-s-.05)/back)**2) for s in times if 0<=t-s<back+.05)
bytime={}
for s,n in shots+CASE:
    b=loc[n][0];bytime.setdefault(b,[]).append(s)
class Path3:
    def __init__(s,keys): s.t=np.array([k[0] for k in keys],float);s.p=np.array([k[1:4] for k in keys],float);s.c=CubicSpline(s.t,s.p,bc_type='clamped')
    def __call__(s,t):
        if t<=s.t[0]:return s.p[0],zero,zero
        if t>=s.t[-1]:return s.p[-1],zero,zero
        return s.c(t),s.c(t,1),s.c(t,2)
def helipath(q):
    n='Heli'+q;h=bones[n][1];sx,sy=sq(q);u=.35 if sx>0 else .9;st=(12.,10.8*sy,8.8) if sx>0 else (5.,14.5*sy,10.8)
    k=[(u,*h),(u+1.1,h[0],h[1],h[2]+1.5),(u+2.3,h[0]+1.2,h[1]+sy*2.2,h[2]+3.1),(4.6,(h[0]+st[0])/2+1,(h[1]+st[1])/2+sy*1.5,(h[2]+st[2])/2+1.3),(6.3,*st),(8.2,st[0]+1.2,st[1]+sy*1.6,st[2]+.5),(10.2,st[0]+2.2,st[1]-sy*.6,st[2]-.5),(12.2,st[0]+.4,st[1]+sy*1.3,st[2]+.4),(13.6,st[0]-1.5,st[1]+sy*.7,st[2]+.6),(15.6,(h[0]*1.2+st[0]*.8)/2,(h[1]+st[1])/2+sy*1.2,h[2]+4.1),(17.2,h[0]+.3,h[1]+sy*.8,h[2]+2.6),(18.3,h[0],h[1],h[2]+1.1),(19.3,*h)]
    return Path3(k)
HP={q:helipath(q) for q in QS}
def rotor(t):   # blades pick up speed, run at 41 degrees a frame and stop again where they began
    a=np.cumsum([41*ease(f/FPS,0,.9)*(1-ease(f/FPS,19.2,19.95)) for f in range(int(LOOP*FPS)+1)]);a-=a[0];tot=a[-1];return np.radians(a*(round(tot/360)*360/tot))
ROT=rotor(0)
def helipose(q,t):
    n='Heli'+q;h=bones[n][1];nose=axis[n];p,v,a=HP[q](t);home=0 if nose>0 else pi;tgt=np.array(TG[0 if q=='FR' else 1 if q=='FL' else 2 if q=='RR' else 3])
    aim=np.arctan2(tgt[1]-p[1],tgt[0]-p[0]);sy=sq(q)[1]
    if home: home=pi*sy
    away=np.arctan2(h[1]-HP[q].p[8][1],h[0]-HP[q].p[8][0]);away=away if away*sy<0 else away-2*pi*sy   # turn outwards on the way back
    end=home if home==0 else home-2*pi*sy
    if home==0: end=-2*pi*sy
    away=-sy*(abs(away)%(2*pi));yaw=home+(aim-home)*ease(t,1.6,4.8);yaw+=(away-aim)*ease(t,13.2,15.0)+(end-away)*ease(t,16.4,18.2)
    fwd=np.array([cos(yaw),sin(yaw),0]);left=np.array([-sin(yaw),cos(yaw),0]);air=ease(p[2],h[2]+.3,h[2]+1.6)
    pitch=np.clip(.045*v@fwd+.05*a@fwd,-.35,.35)*air+.10*air*ease(t,5,6)*(1-ease(t,12.6,13.6));roll=np.clip(-.04*v@left-.05*a@left,-.4,.4)*air
    M=R(Zup,yaw)@R(Y,pitch)@R((1,0,0),roll);base_=R(Zup,0 if nose>0 else pi)
    return p-h,M@base_.T
ROLL={}
def jetpath(n):
    h=bones[n][1];sx=axis[n];y=h[1];s=np.sign(y);first=abs(h[0])>6.6;d=0 if first else 1.3;X=lambda x:sx*x
    lane=[(d+.4,abs(h[0]),y,0),(d+1.1,abs(h[0])+.35,y,0),(d+1.7,abs(h[0])+1.5,y,0),(d+2.2,9.9,y,.27)]
    k=[(a,X(b),c,h[2]+e) for a,b,c,e in lane]
    hi=12.6+(.9 if first else 0)+(1.6 if sx<0 else 0)
    if sx>0: air=[(14.5,y*1.3,7.4),(21,s*3.4,9.6),(26,s*9.5,hi),(20.5,s*16,hi+.6),(9,s*18.5,hi+.8),(-5,s*17.2,hi+.6),(-14.5,s*11.5,hi+.4),(-13.5,s*4.8,hi+.5),(-4,s*3.2,hi+.3),(8,s*3.6,hi-.4),(19,s*4.2,hi-2.1),(28,s*7.2,hi-1.4),(33,s*3.5,hi-1.8),(30,y*1.05,hi-3.8),(22,y,8.7),(15,y,6.9)]
    else: air=[(-14.5,y*1.3,7.4),(-20,s*4.4,10),(-22,s*10.5,hi),(-14,s*15.6,hi+.6),(-2,s*14.8,hi+.6),(9,s*10.,hi-.2),(19,s*6.6,hi-2.2),(27,s*9.5,hi-1.2),(25.5,s*17,hi),(14,s*20.5,hi+.8),(-2,s*20,hi+.8),(-16,s*15.5,hi),(-26,s*8,hi-2.6),(-27,y*1.1,hi-5),(-21,y,8.6),(-15,y,6.9)]
    pts=np.array(air);T0=d+2.2;T1=16.0 if first else 17.0;dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.r_[[[X(9.9),y,h[2]+.27]],pts],axis=0),axis=1))];last=np.linalg.norm(pts[-1]-[X(9.7),y,h[2]+.3]);tot=dist[-1]+last
    k+=[(T0+(T1-T0)*(dd/tot)**.97,*q) for dd,q in zip(dist[1:],pts)]
    k+=[(T1,X(9.75),y,h[2]+.27),(T1+.55,X(7.4),y,h[2]),(T1+1.2,X(5.2),y,h[2]),(T1+1.65,X(4.5),y,h[2])]
    back=T1+2.15;k+=[(back,X(4.5),y,h[2]),(min(back+1.0,19.9) if first else min(back+.75,19.95),abs(h[0])*sx,y,h[2])]
    return Path3(k),T1+1.65,back
JP={n:jetpath(n) for n in order if n.startswith('Jet')}
def jetpose(n,f0=[0]):
    path,i0,i1=JP[n];h=bones[n][1];sx=axis[n];F=int(LOOP*FPS)+1;ts=np.arange(F)/FPS;vs=np.array([path(t)[1] for t in ts]);ac=np.array([path(t)[2] for t in ts]);home=0 if sx>0 else pi
    yaw=np.full(F,np.nan);ok=np.linalg.norm(vs[:,:2],axis=1)>.25;yaw[ok]=np.arctan2(vs[ok,1],vs[ok,0]);yaw[(ts>=i0-.15)&(ts<=i1+.15)]=np.nan;yaw[ts<1.0]=np.nan;yaw[0]=home
    g_=~np.isnan(yaw);yaw[g_]=np.unwrap(yaw[g_]);k=round((yaw[g_][-1]-home)/(2*pi));yaw[-1]=home+2*pi*k;late=ts>=i1+.1;yaw[late]=home+2*pi*k;g_=~np.isnan(yaw);yaw=np.interp(ts,ts[g_],yaw[g_])
    # inside the hangar the half turn is out of sight
    air=np.array([ease(path(t)[0][2],h[2]+.32,h[2]+1.8) for t in ts]);out=[]
    from scipy.ndimage import gaussian_filter1d as gf
    left=np.c_[-np.sin(yaw),np.cos(yaw)];roll=gf(np.clip(-(ac[:,:2]*left).sum(1)*.075,-1.15,1.15)*air,2.2);sp=np.linalg.norm(vs[:,:2],axis=1);pitch=gf(np.where(sp>1,-np.arctan2(vs[:,2],np.maximum(sp,1)),0),1.2)
    pitch[(ts>i0-1)]*=0;base_=R(Zup,home)
    return [(path(t)[0]-h,R(Zup,yaw[i])@R(Y,pitch[i])@R((1,0,0),roll[i])@base_.T) for i,t in enumerate(ts)]
JET={n:jetpose(n) for n in JP}
# missiles: (launch, flight time, bone, tube, end point); four in the air at a time, none across the big shot
MIS=[];SALVO=[(1.2,'silo',1),(3.55,'pod',1),(9.0,'pod',2),(11.95,'silo',2),(13.7,'pod',3),(16.05,'silo',3)];ENDS=['air1','target4','target3','air2', 'target1','target2','air1','air4', 'target6','air2','air3','target7', 'air1','target4','target1','air2', 'target3','target2','air3','target7', 'target6','air4','target1','target4']
for s_,(t0,kind,n_) in enumerate(SALVO):
    for k in range(NM):
        side='R' if k%2==0 else 'L';e=ENDS[s_*NM+k];y=loc[e][1][1]
        MIS.append([round(t0+.2*k,2),1.3 if kind=='pod' else 1.45,k,f'{kind}F{side}{2*n_-1+k//2}',e])
for s_ in range(0,len(MIS),2):   # each side keeps to its own half, so no path crosses the big barrel
    a_,b_=MIS[s_],MIS[s_+1]
    if loc[a_[4]][1][1]>loc[b_[4]][1][1]: a_[4],b_[4]=b_[4],a_[4]
def missilepose(k,t):
    for t0,T,kk,tube,end in MIS:
        if kk==k and t0-.001<=t<=t0+T+.001:
            u=(t-t0)/T;s=.12*u+.88*u**1.7;p0,d=TUBE[tube];p3=loc[end][1];sy=np.sign(p0[1]);far_=np.array([p3[0]-6,p3[1]*.8,max(p3[2]+4,12)]);p1=p0+d*(9 if d[2]>.9 else 8)+np.array([0,sy*1.8,0])
            pos=(1-s)**3*p0+3*(1-s)**2*s*p1+3*(1-s)*s*s*far_+s**3*p3;v=3*(1-s)**2*(p1-p0)+6*(1-s)*s*(far_-p1)+3*s*s*(p3-far_);v/=np.linalg.norm(v)
            l=np.cross([0,0,1.],v);l=l/np.linalg.norm(l) if np.linalg.norm(l)>1e-3 else np.array([0,1.,0]);return pos-bones[f'Missile{k+1}'][1],np.c_[v,l,np.cross(v,l)]
    return zero,I3
def attack(t,f):
    p={};flagpose(p,t,LOOP,.13,9)
    e=REST+(AIM-REST)*ease(t,4.4,6.5)*(1-ease(t,9.2,12.2));q=t-SHOT
    rec=0 if q<0 else 1.55*(min(q/.1,1) if q<.1 else 1-ease(q,.35,3.6))
    shake=0 if q<0 else np.exp(-q*1.5)*cos(q*5.2)*min(q/.1,1)
    if t>16:shake=0
    p['Sturmer']=(zero,R(Y,-e));p['Barrel']=((-rec,0,0),I3)
    M=R(Y,-radians(.9)*shake);pv=np.array([-6,0,0.]);p['Body']=(pv-M@pv+[-.32*(0 if q<0 else min(q/.1,1)*(1-ease(q,.3,2.4))),0,0],M)
    for k in range(RINGS):   # three frames a ring: the cracks race outwards in under a second, and close much later
        s=(q-.05)/.15-k;up=-4 if s<-1e-6 or q>9.1 else .045+DEEP*min(s,1)-.42*ease(q,6,9);p[f'Crack{k+1}']=((0,0,up),I3)
    for k in range(NM): p[f'Missile{k+1}']=missilepose(k,t)
    for q_ in QS:
        sx,sy=sq(q_);busy=ease(t,.1,.7)*(1-ease(t,18.6,19.8))
        tr=radians(9)*sin(2*pi*t/5)*busy if sx>0 else -radians(34)*sin(pi*t/LOOP)**2*sy
        p['Flak'+q_]=(zero,R(Zup,tr));p['FlakGun'+q_]=(-axis['FlakGun'+q_]*kick(t,bytime.get('FlakGun'+q_,[]),.16,.16),I3)
        p['Big'+q_]=(zero,R(Zup,-sy*radians(13)*busy))
        p['BigGun'+q_]=(-axis['BigGun'+q_]*kick(t,bytime.get('BigGun'+q_,[]),.42,1.1),I3)
        p['Case'+q_]=(zero,R(Zup,sx*sy*radians(52)*ease(t,1.2,3.0)*(1-ease(t,17,19.2))))
        if sx>0:
            p['Bow'+q_]=((-kick(t,bytime.get('Bow'+q_,[]),.35,.9),0,0),I3)
            for k in(1,2):
                n=f'Ciws{q_}{k}';p[n]=(zero,R(axis[n],SPIN[f]))
        p['Heli'+q_]=helipose(q_,t);p['Rotor'+q_]=(zero,R(Zup,ROT[f]))
    for n in JET:p[n]=JET[n][f]
    return p
sp=np.cumsum([24*sum(ease(f/FPS,v-.3,v)*(1-ease(f/FPS,v+1.9,v+2.3)) for v in VOL) for f in range(int(LOOP*FPS)+1)]);sp-=sp[0];SPIN=np.radians(sp*round(sp[-1]/360)*360/sp[-1])
write('idle',241,idle);write('move',161,move);write('attack',int(LOOP*FPS)+1,attack)
side=[]
for t0,sd,part in((2.2,'L',0),(2.5,'R',1),(10.2,'R',0),(13.2,'L',1),(17.4,'L',0),(17.7,'R',1)):   # half a side at a time, well apart
    side+=[(round(t0+.13*k,2),n) for k,n in enumerate([n for n in SIDE if n[8]==sd][part::2])]
json.dump(dict(size=SIZE,moved=dict(idle=-BACK,move=-BACK,attack=-BACK-FIGHT_BACK),missiles=MIS,side=side,shots=shots,case=CASE,shot=SHOT,loop=LOOP,vol=VOL,loc={n:[b,(np.asarray(p,float)-bones[b][1]).tolist(),aim(n,b).tolist()] for n,(b,p) in loc.items()},order=order,pivot=[bones[n][1].tolist() for n in order]),open(OUT/'rig.json','w'))
np.savez(OUT/'final.npz',p=P2,n=N2,u=U2,b=B2,f=F2,k=K2);np.savez(OUT/'skin.npz',**{'m_'+k:v for k,v in main.items()},**{'t_'+k:v for k,v in tracks.items()})
w=np.load(OUT/'w_attack.npy');st=[]
for k in range(1,5):
    n=f'Jet{k}';i=ix[n];sx=axis[n];f=w[:,i,:9].reshape(-1,3,3)@np.array([sx,0,0.]);p=w[:,i,9:];good=(f[:,0]>.93)&(p[:,2]>8.5)&(p[:,0]>-14)&(p[:,0]<10);ts=np.nonzero(good)[0]/FPS;ts=ts[ts>4];print(n,'aims at the enemy',ts[:1],ts[-1:],'height',p[:,2].max().round(1),'reach',np.abs(p).max(0).round(1))
    if len(ts): st+=[(round(ts[0]+.1,2),n.lower(),'aircraft',None),(round(ts[0]+.7,2),n.lower(),'rocket',None),(round(ts[0]+1.2,2),n.lower(),'aircraft',None)]
r=json.load(open(OUT/'rig.json'));r['strafe']=st;json.dump(r,open(OUT/'rig.json','w'))
for k in range(1,5):
    v=np.linalg.norm(np.diff(w[:,ix[f'Jet{k}'],9:],axis=0),axis=1)*FPS;print(f'Jet{k} top speed',v.max().round(1),'lowest above ground',w[:,ix[f'Jet{k}'],11].min().round(2))
