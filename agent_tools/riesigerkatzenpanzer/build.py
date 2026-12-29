"""Assemble the vehicle from its parts. blender --factory-startup -b -P build.py -- WORK"""
import bpy,sys,numpy as np
from math import sin,cos,tau,radians,pi
from mathutils import Vector,Matrix
S=__import__('os').path.abspath(sys.argv[-1]).replace('\\','/'); sys.path.insert(0,S)
K=27/1640; X=lambda px:(px-872)*K; Z=lambda py:(757-py)*K
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
mats={}
def mat(n,img=None,col=None,rough=.62,metal=.25):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    if img:
        t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(f'{S}/{img}.png');m.node_tree.links.new(t.outputs[0],b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value=(*col,1)
    mats[n]=m
for n in ('apache','chinook','f15c','f16','runway','helipad','track','t28','dora_s','g150','plate'): mat(n,n)
mat('flag','flag',metal=0); mat('dark',col=(.018,.019,.022)); mat('steel',col=(.085,.09,.097)); mat('mid',col=(.105,.11,.118)); mat('light',col=(.30,.31,.325))
src={}   # donor -> verts, tris, uv per corner, part list
def load(name,f,m,tol=2e-4):
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=f'{S}/glb/{f}');bpy.context.view_layer.update()
    V,T,U=[],[],[];n=0
    for o in set(bpy.data.objects)-before:
        if o.type=='MESH':
            o.data.transform(o.matrix_world);o.data.calc_loop_triangles();u=o.data.uv_layers[0].data
            co=np.array([v.co for v in o.data.vertices]);V.append(co)
            for t in o.data.loop_triangles: T.append([i+n for i in t.vertices]);U.append([tuple(u[l].uv) for l in t.loops])
            n+=len(co)
    for o in set(bpy.data.objects)-before: bpy.data.objects.remove(o)
    src[name]=[np.concatenate(V),np.array(T),np.array(U),m]
load('t28','28_papercraft.glb','t28');load('g150','150_mm55_sk_c28__dop._l._c34.glb','g150')
for n in src:
    V,T,U,m=src[n];key=np.unique(np.round(V/(np.ptp(V,0).max()*2e-4)).astype(int),axis=0,return_inverse=True)[1].ravel();par=np.arange(key.max()+1)
    def f(a):
        while par[a]!=a: par[a]=par[par[a]];a=par[a]
        return a
    for t in key[T]:
        a=f(t[0]);par[f(t[1])]=a;par[f(t[2])]=f(a)
    c=np.array([f(k) for k in key[T[:,0]]]);src[n].append([np.nonzero(c==k)[0] for k in np.unique(c)])
def pick(n,test):
    V,T,U,m,P=src[n];r=[]
    for p in P:
        q=V[T[p]].reshape(-1,3)
        if test(q.min(0),q.max(0),len(p)): r.append(p)
    return np.concatenate(r)
count={}
def add(name,co,faces,uvs,m,smooth=False):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(map(float,c)) for c in co],[],[tuple(map(int,f)) for f in faces]);u=me.uv_layers.new()
    u.data.foreach_set('uv',np.array(uvs,'f').ravel())
    for k in (m if isinstance(m,list) else [m]): me.materials.append(mats[k])
    if smooth: me.shade_smooth_by_angle(angle=radians(40)) if hasattr(me,'shade_smooth_by_angle') else None
    o=bpy.data.objects.new(name,me);sc.collection.objects.link(o);count[name]=count.get(name,0)+sum(len(f)-2 for f in faces);return o
def put(name,n,sel,fn,flip=False):
    V,T,U,m,_=src[n];t=T[sel];i,inv=np.unique(t,return_inverse=True);t=inv.reshape(t.shape);co=fn(V[i].copy());u=U[sel]
    if flip: t=t[:,::-1];u=u[:,::-1]
    o=add(name,co,t,u,m);o.data.shade_smooth();o.data.set_sharp_from_angle(angle=radians(38));return o
def boxuv(co,f,s=6.):
    p=[Vector(co[i]) for i in f];n=(p[1]-p[0]).cross(p[2]-p[0]);a=max(range(3),key=lambda k:abs(n[k]))
    return [((q[1] if a==0 else q[0])/s,(q[1] if a==2 else q[2])/s) for q in p]
def solid(name,A,B,m='plate',s=6.):
    n=len(A);co=[*A,*B];fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return add(name,co,fs,[c for f in fs for c in boxuv(co,f,s)],m)
def box(name,x0,x1,y0,y1,z0,z1,m='plate',cut=0,tx=0,ty=0,s=6.):
    def r(x0,x1,y0,y1,z):
        return [(x0+cut,y0,z),(x1-cut,y0,z),(x1,y0+cut,z),(x1,y1-cut,z),(x1-cut,y1,z),(x0+cut,y1,z),(x0,y1-cut,z),(x0,y0+cut,z)] if cut else [(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)]
    return solid(name,r(x0,x1,y0,y1,z0),r(x0+tx,x1-tx,y0+ty,y1-ty,z1),m,s)
def rod(name,a,b,r,m='steel',n=8,r2=None):
    a,b=Vector(a),Vector(b);d=(b-a).normalized();u=d.orthogonal().normalized();v=d.cross(u);q=[u*cos(i*tau/n)+v*sin(i*tau/n) for i in range(n)]
    o=solid(name,[a+r*p for p in q],[b+(r2 or r)*p for p in q],m)
    if n>=8: o.data.shade_smooth() ; o.data.set_sharp_from_angle(angle=radians(50))
    return o
_h=np.load(S+'/apache.npz')
def _heli():
    q,t,u,bn=_h['p0'],_h['t0'],_h['u0'],_h['b0'];keep=bn==1
    w=np.unique(np.round(q,3),axis=0,return_inverse=True)[1].ravel();par=np.arange(w.max()+1)
    def fr(a):
        while par[a]!=a: par[a]=par[par[a]];a=par[a]
        return a
    for x in w[t]:
        a=fr(x[0]);par[fr(x[1])]=a;par[fr(x[2])]=fr(a)
    g=np.array([fr(k) for k in w[t[:,0]]]);cnt=np.bincount(g,minlength=len(par))
    big=[k for k in np.argsort(-cnt)[:12] if q[t[g==k]][...,0].max()-q[t[g==k]][...,0].min()>10];keep&=np.isin(g,big);print('fuselage',keep.sum())
    t=t[keep];i,inv=np.unique(t,return_inverse=True);t=inv.reshape(t.shape)
    me=bpy.data.meshes.new('h');me.from_pydata(q[i].tolist(),[],t.tolist());l=me.uv_layers.new();uu=u[i][t].reshape(-1,2).copy();uu[:,1]=1-uu[:,1];l.data.foreach_set('uv',uu.astype('f').ravel())
    o=bpy.data.objects.new('h',me);sc.collection.objects.link(o);bpy.context.view_layer.objects.active=o;o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.remove_doubles(threshold=.004);bpy.ops.object.mode_set(mode='OBJECT')
    m=o.modifiers.new('d','DECIMATE');m.ratio=min(1,HELI/len(me.polygons));bpy.ops.object.modifier_apply(modifier='d')
    me=o.data;co=np.array([v.co for v in me.vertices]);fs=[tuple(p.vertices) for p in me.polygons];uv=[tuple(me.uv_layers[0].data[k].uv) for p in me.polygons for k in p.loop_indices]
    bpy.data.objects.remove(o);print('heli',len(fs),co.min(0),co.max(0));return co,fs,uv
HELI=175;HC=None
_craft={}
def craft(nm,length,n,x,y,z,a,bone=None):
    # aircraft from the mod's own models, thinned to n triangles; length in metres
    if nm not in _craft:
        h=np.load(f'{S}/{nm}.npz');q,t,u,bn=h['p0'],h['t0'],h['u0'],h['b0']
        if bone is not None: t=t[bn==bone]
        i,inv=np.unique(t,return_inverse=True);t=inv.reshape(t.shape)
        me=bpy.data.meshes.new('c');me.from_pydata(q[i].tolist(),[],t.tolist());l=me.uv_layers.new();uu=u[i][t].reshape(-1,2).copy();uu[:,1]=1-uu[:,1];l.data.foreach_set('uv',uu.astype('f').ravel())
        o=bpy.data.objects.new('c',me);sc.collection.objects.link(o)
        for k in list(bpy.context.selected_objects): k.select_set(False)
        bpy.context.view_layer.objects.active=o;o.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.remove_doubles(threshold=.01);bpy.ops.object.mode_set(mode='OBJECT')
        import bmesh
        bm=bmesh.new();bm.from_mesh(me);seen=set();d=[]
        for f in bm.faces:   # loose pylons, probes and gear bits stop the thinning
            if f in seen: continue
            st=[f];seen.add(f);c=[]
            while st:
                g=st.pop();c.append(g)
                for e in g.edges:
                    for h_ in e.link_faces:
                        if h_ not in seen: seen.add(h_);st.append(h_)
            v=np.array([w.co for g in c for w in g.verts])
            if np.ptp(v[:,0])<.11*np.ptp(q[:,0]) and np.ptp(v[:,2])<.3*np.ptp(q[:,2]) and np.ptp(v[:,1])<.2*np.ptp(q[:,1]): d+=c
        print('loose',nm,len(d),'of',len(bm.faces));bmesh.ops.delete(bm,geom=d,context='FACES');bm.to_mesh(me);bm.free()
        for _ in range(4):
            if len(o.data.polygons)<=n*1.1: break
            m=o.modifiers.new('d','DECIMATE');m.ratio=min(1,n/len(o.data.polygons));bpy.ops.object.modifier_apply(modifier='d')
        me=o.data;co=np.array([v.co for v in me.vertices]);_craft[nm]=(co,[tuple(p.vertices) for p in me.polygons],[tuple(me.uv_layers[0].data[k].uv) for p in me.polygons for k in p.loop_indices])
        bpy.data.objects.remove(o);print('craft',nm,len(_craft[nm][1]))
    co,fs,uv=_craft[nm];k=length*M_/np.ptp(co[:,0]);z0=co[:,2].min();ca,sa=cos(a),sin(a)
    T=lambda p:[(x+k*(p0*ca-p1*sa),y+k*(p0*sa+p1*ca),z+k*(p2-z0)) for p0,p1,p2 in p]
    add(nm,T(co),fs,uv,nm)
    return T
def chinook(x,y,z,a):
    T=craft('chinook',17,250,x,y,z,a,bone=1)
    for cx,h,g0 in ((4.4,1.55,.3),(-4.35,2.2,1.2)):
        for i in range(3):
            g=g0+i*tau/3;d=np.array([cos(g),sin(g)]);n=np.array([-d[1],d[0]])*.16;c=np.array([cx,0.])
            p=[c+d*.2-n,c+d*4.1-n,c+d*4.1+n,c+d*.2+n]
            add('rotor',T([(*q,h) for q in p]+[(*q,h-.06) for q in p]),[(0,1,2,3),(7,6,5,4)],[(0,0)]*8,'mid')
        P=T([(cx,0,h-.9),(cx,0,h+.05)]);rod('mast',P[0],P[1],.022,'steel',4)
def heli(x,y,z,a):
    global HC
    if HC is None: HC=_heli()
    co,fs,uv=HC;k=15*27/500/16;Rm=np.array([[cos(a),-sin(a)],[sin(a),cos(a)]]);z0=co[:,2].min()
    def T(p): p=np.asarray(p,float);xy=(p[:,:2]*k)@Rm.T;return np.c_[xy[:,0]+x,xy[:,1]+y,(p[:,2]-z0)*k+z]
    add('heli',T(co),fs,uv,'apache')
    for i in range(4):
        g=radians(45)+i*tau/4;d=np.array([cos(g),sin(g)]);n=np.array([-d[1],d[0]]);c=np.array([2.6,0]);h=6.0
        p=[c+d*.3-n*.32,c+d*7.6-n*.32,c+d*7.6+n*.32,c+d*.3+n*.32];p=T([(*q,h) for q in p]+[(*q,h-.12) for q in p])
        add('rotor',p,[(0,1,2,3),(7,6,5,4)],[(0,0)]*8,'mid')
    for s in (-1,1):   # weapon pods and engines as plain blocks
        for (x0,x1,y,z,w_) in ((1.1,2.6,1.55,2.15,.42),):
            P8=T([(X_,s*y+Y_*w_,z+Z_*w_) for Z_ in(-1,1) for X_,Y_ in((x0,-1),(x1,-1),(x1,1),(x0,1))]);solid('helipod',[tuple(q) for q in P8[:4]],[tuple(q) for q in P8[4:]],'mid')
    p=T([(2.6,0,4.4),(2.6,0,6.1)]);rod('mast',p[0],p[1],.03,'steel',4)
def pod(x,y,zc,L=1.05,w=.27,h=.36,el=24):
    # box launcher: 2 x 3 cells, d = +1 when 'outboard' points to -x
    a=radians(el);f=FWD(x)
    def T(t,s,u): return (x+f*(t*cos(a)-u*sin(a)),y+s,zc+t*sin(a)+u*cos(a))
    def bx(n,t0,t1,w,h0,h1,m): solid(n,[T(t0,-w*f,h0),T(t1,-w*f,h0),T(t1,w*f,h0),T(t0,w*f,h0)],[T(t0,-w*f,h1),T(t1,-w*f,h1),T(t1,w*f,h1),T(t0,w*f,h1)],m)
    bx('pod',-1.0,L/2,w,-h,h,'steel');bx('podband',-L*.12,L*.02,w+.025,-h-.025,h+.025,'mid')
    for i in (-1,1):
        for j in (-1,0,1):
            c=(i*w*.5,j*h*.64);r=w*.41;q=[(c[0]+k*r*f,c[1]+l*r) for k,l in((-1,-1),(1,-1),(1,1),(-1,1))]
            add('podcell',[T(L/2+.006,*p) for p in q],[(0,1,2,3)],[(0,0)]*4,'dark')
            n=[(c[0]+(p[0]-c[0])*.72,c[1]+(p[1]-c[1])*.72) for p in q]
            add('podnose',[T(L/2+.012,*p) for p in n]+[T(L/2+.17,*c)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],[(0,0)]*12,'light')
FWD=lambda x:1 if x>0 else -1
def quadmount(x,y):
    # one revolving mount, four barrels: lower pair forward, upper pair set back
    f=FWD(x);T=lambda t,s,h:(x+f*t,y+f*s,TOP+h)
    rod('barbette',T(0,0,-.02),T(0,0,.15),.84,'plate',16);rod('ring',T(0,0,.15),T(0,0,.20),.74,'dark',12)
    lo=[(.72,-.50),(.72,.50),(.36,.80),(-.50,.80),(-.88,.46),(-.88,-.46),(-.50,-.80),(.36,-.80)]
    up=[(.14,-.42),(.14,.42),(-.02,.62),(-.50,.62),(-.78,.38),(-.78,-.38),(-.50,-.62),(-.02,-.62)]
    solid('house4',[T(*p,.20) for p in lo],[T(*p,.36) for p in lo],'plate',5.)
    solid('house4',[T(*p,.36) for p in lo],[T(*p,1.06) for p in up],'plate',5.)
    a=radians(11);ca,sa=cos(a),sin(a)
    for t0,h0,L in ((.42,.42,158*K),(-.24,.82,163*K)):
        for s in (-.40,.40) if t0>0 else (-.30,.30):
            P=lambda t:T(t0+t*ca,s,h0+t*sa);g0=.10 if t0>0 else .36
            rod('sleeve4',P(g0),P(g0+.42),.155,'dark',8,.125)
            rod('flak',P(g0+.3),P(L*.56),.095,'steel',6,.085);rod('flak',P(L*.56),P(L),.068,'steel',6,.058);rod('brake',P(L-.16),P(L+.02),.10,'steel',6)
    box('finder',*sorted((x-f*.62,x-f*.42)),y-.86,y+.86,TOP+.80,TOP+.96,'steel');box('cupola',*sorted((x-f*.44,x-f*.16)),*sorted((y+f*.12,y+f*.40)),TOP+1.04,TOP+1.16,'steel',cut=.07)
def bigmount(x,y,yaw):
    # revolving casemate turret, half sunk in the hull under the deck; yaw turns the whole mount
    d=FWD(x);ca,sa=cos(yaw),sin(yaw);z0,z1=Z(576),Z(477);zg=Z(507)
    def T(t,s,z): t,s=d*t,d*s;return (x+t*ca-s*sa,y+t*sa+s*ca,z)
    def bx(n,t0,t1,w0,w1,za,zb,m,w2=None):
        solid(n,[T(t0,-w0,za),T(t1,-w1,za),T(t1,w1,za),T(t0,w0,za)],[T(t0,-w0,zb),T(t1,-w1,zb),T(t1,w1,zb),T(t0,w0,zb)],m)
    rod('bigrace',T(0,0,z0-.02),T(0,0,z0+.13),1.37,'steel',18);rod('bigring',T(0,0,z0+.13),T(0,0,z0+.21),1.18,'dark',14)
    rod('bigdrum',T(0,0,z0+.21),T(0,0,z1-.17),1.27,'plate',20);rod('bigring',T(0,0,z1-.17),T(0,0,z1+.02),1.18,'dark',14)
    bx('bigslot',1.0,1.30,.50,.46,zg-.50,zg+.36,'dark');bx('bigshield',1.0,1.46,.40,.33,zg-.42,zg+.29,'steel')
    for a_ in (-62,62,-100,100):
        e=radians(a_);c_=(1.25*cos(e),1.25*sin(e));u=(-sin(e)*.2,cos(e)*.2);n_=(cos(e)*.05,sin(e)*.05)
        P=[(c_[0]-u[0],c_[1]-u[1]),(c_[0]-u[0]+n_[0],c_[1]-u[1]+n_[1]),(c_[0]+u[0]+n_[0],c_[1]+u[1]+n_[1]),(c_[0]+u[0],c_[1]+u[1])]
        P=P if cos(0)>0 else P[::-1];solid('bigport',[T(*p,zg+.08) for p in P],[T(*p,zg+.22) for p in P],'dark')
    g=lambda t:T(t,0,zg)
    rod('tgun',g(1.35),g(1.95),.34,'dark',12,.29);rod('tgun',g(1.9),g(3.95),.20,'steel',8,.17);rod('tgun',g(3.75),g(3.98),.235,'steel',8);rod('bore',g(3.975),g(3.99),.13,'dark',6)
def cluster(x,y):
    # close-in gun: seven thin barrels in a ring, on the small domed turrets
    d=FWD(x);a=radians(14);ca,sa=cos(a),sin(a);z=3.22
    P=lambda t,s=0,h=0:(x+d*(t*ca-h*sa),y+d*s,z+t*sa+h*ca)
    rod('ciws',P(0),P(.52),.30,'dark',8,.27)
    for i in range(7):
        s,h=(.17*cos(i*tau/6),.17*sin(i*tau/6)) if i<6 else (0,0)
        rod('ciwsgun',P(.45,s,h),P(1.42,s,h),.052,'steel',3)
    rod('ciws',P(1.12),P(1.20),.235,'steel',8)
def small(x,y,z,s,r):
    # small twin turret facing outboard (s = side)
    hx=[(r*cos(i*tau/6+tau/12),r*sin(i*tau/6+tau/12)) for i in range(6)]
    solid('smallhouse',[(x+p,y+q,z-.03) for p,q in hx],[(x+p*.72,y+q*.72-s*r*.08,z+r*1.15) for p,q in hx],'steel')
    for k in (-1,1): rod('smallgun',(x+k*r*.3,y+s*r*.55,z+r*.68),(x+k*r*.3,y+s*r*2.5,z+r*1.12),r*.15,'dark',3)
def silo(x,y,z,opened,c=.25,nx=5,ny=4):
    # one bank of vertical launch cells sunk in the deck
    hx,hy=nx*c/2,ny*c/2;zt=z+.05
    box('silo',x-hx-.045,x+hx+.045,y-hy-.045,y+hy+.045,z-.02,zt,'steel')
    q=lambda x0,x1,y0,y1,z:[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)]
    add('siloframe',q(x-hx-.01,x+hx+.01,y-hy-.01,y+hy+.01,zt+.004),[(0,1,2,3)],[(0,0)]*4,'dark')
    for i in range(nx):
        for j in range(ny):
            cx=x+(i-(nx-1)/2)*c;cy=y+(j-(ny-1)/2)*c;r=c*.41
            if (i,j) in opened:
                n=q(cx-r*.62,cx+r*.62,cy-r*.62,cy+r*.62,zt+.008)
                add('silonose',n+[(cx,cy,zt+.12)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],[(0,0)]*12,'light')
                s=1 if y>0 else -1;box('silolid',cx-r,cx+r,*sorted((cy-s*r,cy-s*(r+.025))),zt,zt+.19,'light')
            else: add('silohatch',q(cx-r,cx+r,cy-r,cy+r,zt+.016),[(0,1,2,3)],[(0,0)]*4,'mid')
W=10.0; HW=W/2; CY=3.1; LANE=(2.6,5.0); MID=(.08,2.48); M_=27/500; GY=3.45; TOP=Z(441); LANE_W=18*M_; LANES=3; PAD=11*M_   # metres to map units
# ---- four T-28 hulls
YS=1.15*K
turret=pick('t28',lambda lo,hi,n: lo[2]>172 and lo[0]>-104 and hi[0]<101 and lo[1]>740 and hi[1]<910 and not(lo[0]>95))
star=pick('t28',lambda lo,hi,n: lo[2]>230 and hi[2]-lo[2]<6 and 35<hi[0]-lo[0]<85 and hi[0]<5)
print('star',len(star))
roof=pick('t28',lambda lo,hi,n: lo[2]>234.5 and lo[0]>-104 and hi[0]<101 and lo[1]>740 and hi[1]<910)
star=np.union1d(star,roof);print('roof',len(roof));turret=np.setdiff1d(turret,star)
gunp=pick('t28',lambda lo,hi,n: lo[2]>172 and hi[0]<-91 and lo[0]<-104 and lo[1]>800 and hi[1]<850)
allp=np.arange(len(src['t28'][1]));hull=np.setdiff1d(allp,np.r_[turret,gunp,star])
running=pick('t28',lambda lo,hi,n: hi[2]<138 and (hi[1]<750 or lo[1]>900) )
YC=825.4
spike=pick('t28',lambda lo,hi,n: (lo[0]<-300) or (hi[0]<-235 and n<30) or (lo[2]<137<hi[2] and n<30))
print('spike',len(spike));hull=np.setdiff1d(hull,spike)
rollers=pick('t28',lambda lo,hi,n: 36<n<42 and lo[2]>90 and hi[2]<128 and hi[0]-lo[0]<32)
print('rollers',len(rollers))
running=np.setdiff1d(running,rollers);hull=np.setdiff1d(hull,rollers)
belts=pick('t28',lambda lo,hi,n: hi[0]-lo[0]>480 and hi[2]<138 and lo[2]<32 and hi[1]-lo[1]<45)
wheels=pick('t28',lambda lo,hi,n: n in(38,39,40) and hi[2]<126 and hi[0]-lo[0]<75)
VT,TT=src['t28'][:2]
def innerof(sel,left): 
    m=VT[TT[sel]].mean(1)[:,1]; return sel[(m>YC) if left else (m<YC)]
sidebx=pick('t28',lambda lo,hi,n: lo[2]>125 and hi[2]<190 and hi[0]-lo[0]<110 and lo[0]>0 and (lo[1]<728 or hi[1]>922))
print('sidebx',len(sidebx))
fend=pick('t28',lambda lo,hi,n: hi[0]-lo[0]>480 and lo[2]>115 and hi[2]<138)
print('fend',len(fend),'belts',len(belts),'wheels',len(wheels))
def outline():
    pts=[]
    for cx,cz,r in ((-256,93,35),(294,82.5,33),(-207,44,17),(245,44,17)):
        pts+=[(cx+r*cos(i*tau/16),cz+r*sin(i*tau/16)) for i in range(16)]
    pts=sorted(set(pts));h=[]
    for seq in (pts,pts[::-1]):
        k=len(h)
        for p in seq:
            while len(h)-k>=2 and (h[-1][0]-h[-2][0])*(p[1]-h[-2][1])-(h[-1][1]-h[-2][1])*(p[0]-h[-2][0])<=1e-6: h.pop()
            h.append(p)
        h.pop()
    out=[]
    for a,c in zip(h,h[1:]+h[:1]):
        n=max(1,round(np.hypot(c[0]-a[0],c[1]-a[1])/140));out+=[(a[0]+(c[0]-a[0])*i/n,a[1]+(c[1]-a[1])*i/n) for i in range(n)]
    return np.array(out)
OL=outline();print('belt segs',len(OL))
def belt(fn,y0,y1):
    n=len(OL);c=OL.mean(0);t=np.roll(OL,-1,0)-np.roll(OL,1,0);t/=np.linalg.norm(t,axis=1,keepdims=True);nm=np.c_[t[:,1],-t[:,0]]
    a=OL+nm*1.5;e=OL-nm*6
    co=np.concatenate([np.c_[p[:,0],np.full(n,y),p[:,1]] for p,y in ((a,y0),(a,y1),(e,y1),(e,y0))]);co=fn(co)
    L=np.r_[0,np.cumsum(np.linalg.norm(np.roll(OL,-1,0)-OL,axis=1))]/60;fs=[];uv=[]
    for i in range(n):
        j=(i+1)%n
        for k,(va,vb) in enumerate(((0,.5),(.5,.62),(.62,1),(.88,1))):
            m=(k+1)%4;fs.append((k*n+i,k*n+j,m*n+j,m*n+i));uv+=[(L[i],va),(L[i+1],va),(L[i+1],vb),(L[i],vb)]
    add('belt',co,fs,uv,'track')
print('turret',len(turret),'gun',len(gunp),'hull',len(hull),'running',len(running))
for sx in (-1,1):
  for sy in (-1,1):
    cy=sy*CY
    def M(v,sx=sx,cy=cy):  # x forward is -x in the donor
        o=np.empty_like(v);o[:,0]=(499-v[:,0])*K*sx if sx>0 else (v[:,0]-499)*K
        o[:,1]=cy+(v[:,1]-YC)*YS*(-1 if sx>0 else 1);o[:,2]=np.where(v[:,2]<137,(v[:,2]-26)*1.30,144.3+(v[:,2]-137)*1.85)*K;return o
    sg=-1 if sx>0 else 1;lane=sorted((sy*LANE[0],sy*LANE[1]))
    body=np.setdiff1d(hull,np.r_[running,sidebx]);
    def BM(v):
        o=M(v);low=v[:,2]<140;o[:,1]=np.where(low,np.sign(sy)*np.maximum(np.abs(o[:,1]),2.54),o[:,1]);return o
    put('hull','t28',body,BM)
    lowmap=lambda v,M=M:M(v)
    def gear(v,fn,lane=lane,sg=sg):
        lowE,highE=(lane if sg>0 else lane[::-1]);o=fn(v);lo_=v[:,1]<YC
        o[:,1]=np.where(lo_,lowE+sg*(v[:,1]-708.6)*YS,highE-sg*(942.2-v[:,1])*YS);return o
    outer_low=(sy*sg<0)      # the donor's low side ends up on the outside
    keep=np.setdiff1d(running,np.r_[belts,fend,innerof(wheels,outer_low)])
    put('gear','t28',keep,lambda v:gear(v,M))
    def bl(v):
        o=M(v);o[:,1]=np.where(v[:,1]<.5,lane[0]+.07,lane[1]-.07);return o
    belt(bl,0,1)
    # fender tops: black in the papercraft
    xs=sorted((M(np.array([[-284,0,0.]]))[0,0],M(np.array([[306,0,0.]]))[0,0]))
    box('fender',xs[0],xs[1],lane[0],lane[1],145*K,150*K)
    tx=lambda px:X(px) if sx<0 else -X(px)
    z=Z(505);f=lambda px:(tx(px),sy*GY,z)
    bigmount(tx(330),sy*GY,radians(16)*sx*sy)
    for y_ in (1.97,4.18): cluster(tx(200),sy*y_)
    CC=sy*((LANES*LANE_W/2+.07)+4.88)/2
    quadmount(tx(326),CC)
    for q in (-1,1): pod(tx(604),sy*2.82+q*.47,TOP+(604-540)/134*65*K+.50)
    for r_,py_ in enumerate((CC+sy*.63,CC-sy*.63)):
      for c_,px in enumerate((422,499)):
        hx=tx(px);d=1 if sx>0 else -1;hp=[(hx+PAD*cos(i*tau/20),py_+PAD*sin(i*tau/20)) for i in range(20)]
        add('helipad',[(x,y,TOP+.045) for x,y in hp],[tuple(range(20))],[(.5+.5*d*cos(i*tau/20)*.99,.5+.5*d*sin(i*tau/20)*.99) for i in range(20)],'helipad')
        if c_==r_: (chinook if r_ else heli)(hx,py_,TOP+.05,(0 if d>0 else pi)+radians((12,-18)[r_])*sx*sy)
    # bow gun
    rod('bow',(tx(140),cy,Z(575)),(tx(58),cy,Z(575)),.10,'steel',8);rod('bow',(tx(150),cy,Z(575)),(tx(118),cy,Z(575)),.24,'steel',10);box('bowmount',*sorted((tx(142),tx(262))),cy-.42,cy+.42,Z(608),Z(552),cut=.08)
    # side boxes beside the turrets
    y0=sy*(HW-.02);y1=sy*(HW-.55)
    box('sidebox',*sorted((tx(410),tx(583))),*sorted((y0,y1)),Z(611),Z(556),cut=.05)
    box('sidebox',*sorted((tx(550),tx(632))),*sorted((y0-sy*.12,y1)),Z(556),Z(530),cut=.05)
    for i in range(6): box('louvre',*sorted((tx(585),tx(630))),*sorted((y0,y1)),Z(609-8*i),Z(605-8*i),'steel')
  # one fused block per end
  tx=(lambda px:X(px)) if sx<0 else (lambda px:-X(px))
  def outline(front,half,r,back=670,n=7):
      d=sx;xf=tx(front);p=[]
      for s in (1,-1):
          arc=[(xf-d*r+d*r*sin(k*pi/2/n),s*(half-r+r*cos(k*pi/2/n))) for k in range(n+1)]
          p+=arc if s>0 else arc[::-1]
      p=[(tx(back),half)]+p+[(tx(back),-half)]
      a=sum(p[k][0]*p[(k+1)%len(p)][1]-p[(k+1)%len(p)][0]*p[k][1] for k in range(len(p)))
      return p if a>0 else p[::-1]
  def slab(name,o,z0,z1,m='plate',s=6.): return solid(name,[(x,y,z0) for x,y in o],[(x,y,z1) for x,y in o],m,s)
  slab('endblock',outline(262,4.88,2.0),Z(478),TOP)          # platform overhang
  slab('endcore',outline(372,4.88,.5,n=2),Z(612),Z(478))     # hull behind the turrets
  box('bulkhead',*sorted((tx(262),tx(385))),-2.0,2.0,Z(612),Z(478),cut=.12)
  slab('endrim',outline(256,4.94,2.05),TOP-.16,TOP-.02,'steel')
  slab('roof',outline(262,4.88,2.0),TOP-.05,TOP+.02,'plate',5.)
  for h in (Z(470),Z(455)): slab('stripe',outline(259.5,4.915,2.02),h-.035,h+.035,'light')
  slab('endfoot',outline(236,4.96,2.1),Z(612),Z(575))
  for s in (-1,1):
      for px in (420,452,484,516,548,580,606): box('blockrib',*sorted((tx(px),tx(px+6))),*sorted((s*4.86,s*4.97)),Z(556),Z(476),'steel')
      pass
  # bow between the hulls
  box('spine',*sorted((tx(150),tx(532))),-2.2,2.2,Z(672),Z(600),cut=.3)
  box('bowplate',*sorted((tx(168),tx(300))),-2.3,2.3,Z(612),Z(560),cut=.25,tx=.35)
  for y in (-1.1,0,1.1): box('bowport',*sorted((tx(263),tx(259))),y-.32,y+.32,Z(540),Z(500),'dark')
  # runways: five lanes of 18 m from the hangars under the Gustav
  half=LANES*LANE_W/2;rz=TOP+.06;r0,r1=234,548;rj=342
  rise=lambda px: 0 if px>=rj else .46*((rj-px)/(rj-r0))**2
  st=[r1,rj]+[rj+(r0-rj)*i/7 for i in range(1,8)]
  L_=np.r_[0,np.cumsum(np.abs(np.diff(st)))]/(r1-r0)
  h2=half+.07;n=len(st)
  # solid deck with a curved ramp under the lanes
  co=[(tx(p),s*h2,rz-.012+rise(p)) for s in (-1,1) for p in st]+[(tx(p),s*h2,(TOP-.12 if p>262 else TOP-.12+rise(p)*.55)) for s in (-1,1) for p in st]
  fs=[]
  for i in range(n-1):
      fs+=[(i,i+1,n+i+1,n+i),(2*n+i,3*n+i,3*n+i+1,2*n+i+1),(i,2*n+i,2*n+i+1,i+1),(n+i,n+i+1,3*n+i+1,3*n+i)]
  fs.append((n-1,3*n-1,4*n-1,2*n-1))
  if sx<0: fs=[f[::-1] for f in fs]
  fs=[f[::-1] for f in fs]
  add('ramp',co,fs,[c for f in fs for c in boxuv(co,f,5.)],'plate')
  for k in range(LANES):
      y0=-half+k*LANE_W+.02;y1=y0+LANE_W-.04
      co=[(tx(p),y,rz+rise(p)) for y in (y0,y1) for p in st];fs=[];uv=[]
      for i in range(n-1):
          f=[(i,1-L_[i],0),(i+1,1-L_[i+1],0),(n+i+1,1-L_[i+1],1),(n+i,1-L_[i],1)]
          if sx<0: f=f[::-1]
          fs.append(tuple(q[0] for q in f));uv+=[(q[1],q[2]) for q in f]
      add('runway',co,fs,uv,'runway')
      yc=(y0+y1)/2;box('hangar',*sorted((tx(537),tx(541))),yc-.38,yc+.38,rz,rz+.52,'dark')
  out=0 if tx(300)>0 else pi
  for nm,ln,n_,lane_,px_ in (('f15c',19.4,340,0 if sx<0 else 2,498),('f15c',19.4,340,2 if sx<0 else 0,436)):
      craft(nm,ln,n_,tx(px_),-half+(lane_+.5)*LANE_W,rz+.004,out)
  for y in (-h2+.1,0,h2-.1): rod('strut',(tx(r0+3),y,TOP+.05),(tx(262),y,Z(484)),.06,'steel',4)
  box('hangarhall',*sorted((tx(540),tx(650))),-half-.12,half+.12,TOP-.02,rz+.72,cut=.06)
  box('hangarlip',*sorted((tx(533),tx(541))),-half-.12,half+.12,rz+.56,rz+.68,'light')
  for k in range(LANES+1):
      y=-half+k*LANE_W;box('hangarpost',*sorted((tx(534),tx(541))),y-.05,y+.05,rz,rz+.58,'light')
# ---- middle running gear
for sy in (-1,1):
    cy=sy*CY
    lane=sorted((sy*MID[0],sy*MID[1]))
    mt=lambda v:np.c_[(v[:,0]-9)*K,v[:,1],(v[:,2]-26)*1.30*K]
    def mg(v,sy=sy):
        o=mt(v);o[:,1]=sy*MID[1]-sy*((v[:,1]-708.6) if sy<0 else (942.2-v[:,1]))*YS;return o
    side=np.setdiff1d(running,np.r_[belts,fend]);m_=VT[TT[side]].mean(1)[:,1];put('midgear','t28',side[(m_<YC) if sy<0 else (m_>YC)],mg)
    def mb(v,lane=lane):
        o=mt(v);o[:,1]=np.where(v[:,1]<.5,lane[0]+(.07 if lane[0]<-1 else 0),lane[1]-(.07 if lane[1]>1 else 0));return o
    belt(mb,0,1)
for s in (-1,1):
    n=26;a,b_=X(78),X(1666);w=(b_-a)/n
    for i in range(n):
        x0,x1=a+i*w+.012,a+(i+1)*w-.012;zt=149*K;zb=74*K;lo=[zb,zb]
        if i==0: lo=[zb+.62,zb]
        if i==n-1: lo=[zb,zb+.62]
        y0,y1=sorted((s*(HW+.02),s*(HW+.11)))
        A=[(x0,y0,lo[0]),(x1,y0,lo[1]),(x1,y1,lo[1]),(x0,y1,lo[0])];solid('skirt',A,[(x0,y0,zt),(x1,y0,zt),(x1,y1,zt),(x0,y1,zt)],'plate',4.)
    box('skirtrail',a,b_,*sorted((s*(HW+.02),s*(HW+.16))),149*K,154*K,'steel')
# ---- centre block

xa,xb=X(625),X(1082)
box('belly',X(600),X(1144),-HW+.3,HW-.3,Z(622),Z(612))

box('citadel',xa,xb,-HW,HW,Z(616),Z(441),cut=.35)
box('beltline',xa-.05,xb+.05,-HW-.07,HW+.07,Z(622),Z(610),'steel')
for s in (-1,1):
    y=s*HW
    for a,b in ((640,756),(958,1074)):
        for i in range(6): box('grille',X(a),X(b),*sorted((y,y+s*.09)),Z(546-7*i),Z(542.5-7*i),'steel')
        for k in range(4): box('grille',X(a+k*37),X(a+k*37+4),*sorted((y,y+s*.11)),Z(548),Z(505),'dark')
    box('frame',X(759),X(954),*sorted((y,y+s*.10)),Z(590),Z(467),'light')
    q=[(X(767),y+s*.115,Z(583)),(X(946),y+s*.115,Z(583)),(X(946),y+s*.115,Z(475)),(X(767),y+s*.115,Z(475))]
    if s>0: q=[q[1],q[0],q[3],q[2]]
    add('flagpanel',q,[(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)],'flag')
# ---- Dora
d=np.load(S+'/dora.npz');DV=np.c_[-d['p'][:,2],d['p'][:,0],d['p'][:,1]];DU=np.c_[d['u'][:,0],1-d['u'][:,1]];DT=d['t'];DP=d['part'];DB=d['b']
def dora(name,sel,fn):
    t=DT[sel];i,inv=np.unique(t,return_inverse=True);t=inv.reshape(t.shape);co=fn(DV[i].copy())
    # donor winding: orient by its own handedness (z mirrored to -x keeps it)
    o=add(name,co,t,DU[i][t],'dora_s')
    if name in('barrel','sleeve','recup','trunnion'): o.data.shade_smooth();o.data.set_sharp_from_angle(angle=radians(42))
    return o
P=lambda *k:np.isin(DP,k)
# sloped deck
def deck(v):
    t=(v[:,2]-1.75)/2.42;x=(v[:,0]+8.29)/14.54;return np.c_[X(536)+x*(X(1172)-X(536)),v[:,1]*1.62,Z(442)+t*(Z(374)-Z(442))]
dora('deck',P(62,63),deck)
box('deckfill',X(540),X(1168),-3.95,3.95,Z(442),Z(377),tx=2.2,ty=.25);box('decktop',X(655),X(1035),-3.4,3.4,Z(385),Z(372),cut=.3)
# guard rail, 1.1 m high, round the whole deck; open where the runways launch
RAILH=1.1*M_;RT=.2*M_;STEP=14*M_
def arcpts(xf,d,half=4.82,r=1.94,n=7): return [(xf-d*r+d*r*sin(k*pi/2/n),half-r+r*cos(k*pi/2/n)) for k in range(n+1)]
for s in (-1,1):
    gap=LANES*LANE_W/2+.12;xl,xr=X(266),-X(266)
    L_=arcpts(xl,-1);R_=arcpts(xr,1)
    path=[(xl,gap)]+L_[::-1]+[(xa+.2,4.82),(xa+.37,4.94),(xb-.37,4.94),(xb-.2,4.82)]+R_+[(xr,gap)]
    path=[np.array((x,s*y)) for x,y in path];z=TOP+.02
    co=[];fs=[];run=0.;nxt=0.
    def quad(p,q,z0,z1):   # seen from both sides
        e=(q-p)/np.hypot(*(q-p));o=np.array((e[1],-e[0]))*.002
        for sg in (1,-1):
            k=len(co);a_,c_=p+o*sg,q+o*sg;co.extend([(*a_,z0),(*c_,z0),(*c_,z1),(*a_,z1)]);fs.append((k,k+1,k+2,k+3) if sg>0 else (k+3,k+2,k+1,k))
    for p,q in zip(path,path[1:]):
        l=np.hypot(*(q-p));u=(q-p)/l
        for h in (RAILH,RAILH*.52): quad(p,q,z+h-RT,z+h)
        while nxt<=run+l+1e-6:
            c=p+u*(nxt-run);quad(c-u*RT*.6,c+u*RT*.6,z,z+RAILH);nxt+=STEP
        run+=l
    print('rail',round(run,1),len(fs)*2);add('rail',co,fs,[(0,0)]*(4*len(fs)),'light')
for s in (-1,1):
    for i in range(18): box('deckribs',X(552+i*34),X(558+i*34),*sorted((s*4.02,s*4.18)),Z(438),Z(408),'dark')
    for a in (411,430):
      for r0_,r1_ in ((545,772),(780,908),(916,1165)): box('deckrail',X(r0_),X(r1_),*sorted((s*4.02,s*4.14)),Z(a+2),Z(a-2),'steel')
for s in (-1,1):
    for k,op in enumerate((((1,1),(3,2)),((4,0),(2,3)),((0,2),(3,1)),((1,3),(3,0)))): silo(X(852)+(k-1.5)*1.42,s*2.72,Z(372),op)
    for k in range(6): small(X(852)+(k-2.5)*1.02,s*3.58,Z(376),s,.21)     # missile deck
    for k in range(7): small(X(852)+(k-3)*1.45,s*4.50,TOP,s,.26)           # railing deck
# rail round the missile deck and its slopes, stairs from the flight decks, ladders to the railing deck
def rail3(path,name='rail',step=14*M_):
    path=[np.array(p,float) for p in path];co=[];fs=[]
    def quad(p,q,z0,z1):
        e=(q-p)[:2];e=e/np.hypot(*e);o=np.array((e[1],-e[0],0))*.002
        for sg in (1,-1):
            k=len(co);a_,c_=p+o*sg,q+o*sg;up=lambda v,h:(v[0],v[1],v[2]+h)
            co.extend([up(a_,z0),up(c_,z0),up(c_,z1),up(a_,z1)]);fs.append((k,k+1,k+2,k+3) if sg>0 else (k+3,k+2,k+1,k))
    for p,q in zip(path,path[1:]):
        l=np.linalg.norm(q-p);u=(q-p)/l;n=max(1,round(l/step))
        for h in (RAILH,RAILH*.52): quad(p,q,h-RT,h)
        for i in range(n+1): c=p+(q-p)*i/n;quad(c-u*RT*.6,c+u*RT*.6,0,RAILH)
    add(name,co,fs,[(0,0)]*(4*len(fs)),'light')
ZL,ZD=5.47,6.30;LX=(X(776),X(912))
from mathutils.bvhtree import BVHTree
_v=[];_f=[]
for o in sc.objects:
    if o.name.split('.')[0] in ('deck','deckfill'):
        k=len(_v);_v+=[v.co.copy() for v in o.data.vertices];_f+=[tuple(i+k for i in p.vertices) for p in o.data.polygons]
_w=BVHTree.FromPolygons(_v,_f)
for s in (-1,1):
    ye=s*3.92;xm=X(852)
    rail3([(X(541),s*2.02,ZL),(X(541),ye,ZL),(X(686),ye,ZD),(LX[0]-.03,ye,ZD)]);rail3([(LX[0]+.03,ye,ZD),(LX[1]-.03,ye,ZD)])
    rail3([(LX[1]+.03,ye,ZD),(X(1025),ye,ZD),(X(1170),ye,ZL),(X(1170),s*2.02,ZL)])
    for x in LX:   # real-size ladders: 0.6 m wide, a rung every 0.3 m, bolted to the wall
        zz=np.linspace(TOP+.01,ZD-.02,7);wy=[]
        for z in zz:
            h=_w.ray_cast(Vector((x,s*7,z)),Vector((0,-s,0)))[0];wy.append(abs(h.y) if h else 3.97)
        print('wall',s,round(x,2),np.round(wy,3));zz=np.r_[zz,ZD+RAILH];wy=np.r_[wy,wy[-1]]+.15*M_
        yw=lambda z:s*float(np.interp(z,zz,wy));co=[];fs=[];hw=.3*M_;t=.07*M_
        def strip(z0,z1,w0,w1):
            k=len(co);co.extend([(x+w0,yw(z0),z0),(x+w1,yw(z0),z0),(x+w1,yw(z1),z1),(x+w0,yw(z1),z1)]);fs.append((k,k+1,k+2,k+3) if s<0 else (k+3,k+2,k+1,k))
        for a_,c_ in zip(zz,zz[1:]): strip(a_,c_,-hw,-hw+t);strip(a_,c_,hw-t,hw)
        z=TOP+.3*M_
        while z<ZD: strip(z,z+t*.7,-hw+t,hw-t);z+=.3*M_
        add('ladder',co,fs,[(0,0)]*(4*len(fs)),'light')
    for mir in (0,1):   # stairs
        PQ=lambda px:X(1711-px) if mir else X(px)
        N=34;y0,y1=s*1.66,s*1.80;px=[505+(662-505)*i/N for i in range(N+1)];zs=[TOP+.02+(6.36-TOP-.02)*i/N for i in range(N+1)]
        tr=([],[]);ri=([],[])
        flip=(s>0)!=bool(mir)
        def q4(T_,p):
            k=len(T_[0]);T_[0].extend(p);T_[1].append((k,k+1,k+2,k+3) if flip else (k+3,k+2,k+1,k))
        for i in range(N):
            a_,c_=PQ(px[i]),PQ(px[i+1]);z0,z1=zs[i],zs[i+1]
            q4(ri,[(a_,y0,z0),(a_,y0,z1),(a_,y1,z1),(a_,y1,z0)][::-1]);q4(tr,[(a_,y0,z1),(c_,y0,z1),(c_,y1,z1),(a_,y1,z1)])
        add('stairtread',tr[0],tr[1],[(0,0)]*(4*N),'light');add('stairriser',ri[0],ri[1],[(0,0)]*(4*N),'dark')
        for y in (y0,y1):
            w=[(PQ(px[0]),y,TOP),(PQ(px[-1]),y,TOP),(PQ(px[-1]),y,zs[-1]),(PQ(px[0]),y,zs[1])]
            add('stairside',w+[(c0,y+.004,c2) for c0,_,c2 in w],[(0,1,2,3),(7,6,5,4)],[(0,0)]*8,'steel')
            rail3([(PQ(px[0]),y,zs[1]),(PQ(px[-1]),y,zs[-1])],'stairrail',step=30*M_)
# casemate guns: recesses cut into the hull sides, each gun folded along the hull towards its own end
import bmesh
def casemate(xd,xm,s,z0,z1,yf):
    d=1 if xm>xd else -1;L=abs(xm-xd);zc=(z0+z1)/2
    pl=[(xd,s*(yf+.25)),(xm,s*(yf+.25)),(xm,s*(yf-.07)),(xd+d*.8,s*(yf-.20)),(xd,s*(yf-.20))]
    c=solid('cutter',[(x,y,z0) for x,y in pl],[(x,y,z1) for x,y in pl],'dark')
    bm=bmesh.new();bm.from_mesh(c.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(c.data);bm.free()
    lo=np.min([v.co for v in c.data.vertices],0);hi=np.max([v.co for v in c.data.vertices],0);n=0
    for o in list(sc.objects):
        if o.name.split('.')[0] not in ('citadel','endblock','endcore','endfoot','sidebox','stripe','endrim','roof'): continue
        v=np.array([q.co for q in o.data.vertices])
        if (v.min(0)<hi).all() and (v.max(0)>lo).all():
            m=o.modifiers.new('b','BOOLEAN');m.operation='DIFFERENCE';m.object=c;m.solver='EXACT';m.material_mode='TRANSFER'
            bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier='b');n+=1
    bpy.data.objects.remove(c)
    # lining: walls, floor and ceiling facing into the recess
    e_=.006;q=[(xm-d*e_,yf-.005),(xm-d*e_,yf-.07+e_),(xd+d*.8,yf-.20+e_),(xd+d*e_,yf-.20+e_),(xd+d*e_,yf-.005)];za,zb=z0+e_,z1-e_
    mid=(sum(p[0] for p in q)/5,s*(yf-.04),(za+zb)/2)
    def face(p,m):
        n=(Vector(p[1])-Vector(p[0])).cross(Vector(p[2])-Vector(p[0]));c_=sum((Vector(k) for k in p),Vector())/len(p)
        p=p if n.dot(Vector(mid)-c_)>0 else p[::-1];add('caseliner',p,[tuple(range(len(p)))],[(0,0)]*len(p),m)
    for a_,c_ in zip(q,q[1:]): face([(a_[0],s*a_[1],za),(c_[0],s*c_[1],za),(c_[0],s*c_[1],zb),(a_[0],s*a_[1],zb)],'dark')
    face([(x,s*y,za) for x,y in q],'mid');face([(x,s*y,zb) for x,y in q],'dark')
    cx=xd+d*.37;cy=s*(yf+.05);g=lambda t:(cx+d*t,cy,zc)
    rod('casedrum',(cx,cy,z0-.01),(cx,cy,z1+.01),.30,'steel',14)
    box('caseshield',*sorted((cx+d*.2,cx+d*.40)),cy-.15,cy+.15,zc-.15,zc+.15,'mid')
    e=L-.37-.14;rod('casegun',g(.3),g(.3+(e-.3)*.42),.125,'steel',8,.105);rod('casegun',g(.3+(e-.3)*.4),g(e),.08,'steel',6,.068);rod('casegun',g(e-.13),g(e+.01),.105,'steel',6)
    box('casebrow',*sorted((xd,xm)),*sorted((s*(yf-.02),s*(yf+.07))),z1,z1+.045,'steel')
    print('casemate',round(xd,2),s,'cut',n)
for s in (-1,1):
    for f in (1,-1): casemate(f*X(572),f*X(424),s,Z(600),Z(570),4.98)
# lattice house under the cradle
box('house',X(696),X(1000),-2.0,2.0,Z(374),Z(292),tx=.25,ty=.25,s=5)
for s in (-1,1):
    for i in range(9):
        a=X(700+i*37);rod('lattice',(a,s*2.12,Z(374)),(a+(X(872)-a)*.08,s*1.86,Z(290)),.045,'steel',4)
        if i<8: rod('lattice',(a,s*2.10,Z(372)),(X(700+(i+1)*37),s*1.90,Z(300)),.035,'steel',4)
    for z in (358,340,322,304): 
        w=2.12-(374-z)/84*.26;rod('lattice',(X(698),s*w,Z(z)),(X(998),s*w,Z(z)),.04,'steel',4)
for z,w in ((372,2.4),(292,2.15)): box('gallery',X(688),X(1008),-w,w,Z(z),Z(z-4),'steel')
AX=Z(242)
cr=lambda v:np.c_[X(845)+v[:,0]*1.12,v[:,1]*1.0,AX+(v[:,2]-6.29)*1.08]
dora('cradle',P(58,59),cr);dora('trunnion',P(6,7),cr)
gx=DV[DT[DB==3]].reshape(-1,3);print('sleeve span',gx.min(0),gx.max(0))
g0=gx[:,0].min()
def sleeve(v): return np.c_[X(628)+(v[:,0]-g0)/(2.23-g0)*(X(975)-X(628)),v[:,1]*1.05,AX+(v[:,2]-6.72)*1.0]
rec=P(0,1)
dora('sleeve',(DB==3)&~rec,sleeve)
dora('recup',rec,lambda v:np.c_[X(702)+(v[:,0]+1.17)/2.47*(X(972)-X(702)),v[:,1]*1.25,AX+.98+(v[:,2]-7.68)*1.25])
def barrel(v):
    r=np.hypot(v[:,1],v[:,2]-6.72);x=v[:,0];nx=X(968)+(x-2.15)/(14.69-2.15)*(X(1482)-X(968));k=np.where(x>10.9,.60/.41,np.where(x>4.5,.63/.54,1.12));return np.c_[nx,v[:,1]*k,AX+(v[:,2]-6.72)*k]
dora('barrel',DB==4,barrel)
def tube(a,b,r,m): rod('bands',(X(a),0,AX),(X(b),0,AX),r,m,16)
tube(975,1090,.645,'light')
for p in (1090,1170,1300,1370): tube(p,p+7,.675,'steel')
tube(1094,1166,.655,'mid');tube(1452,1484,.70,'steel');tube(1484,1484.6,.52,'dark')
# breech house
box('breech',X(627),X(703),-.95,.95,Z(292),Z(194),cut=.12);box('breechport',X(625.5),X(630),-.55,.55,Z(276),Z(215),'dark')
box('breechtop',X(640),X(690),-.5,.5,Z(194),Z(180),'steel')
# secondary guns from the 150 mm turret
tb=pick('g150',lambda lo,hi,n: hi[0]<-3.6 and lo[1]>.3)
def gun(px0,px1,y,z,r=2.3):
    L=(px1-px0)*K
    def G(v):
        t=(-3.68-v[:,0])/1.19;return np.c_[X(px0)+t*L,y+(v[:,1]-.42)*r*(1 if L>0 else -1)*-1,z+(v[:,2]-.56)*r]
    L_=abs(L);d_=1 if L>0 else -1
    rod('twin',(X(px0),y,z),(X(px0)+d_*L_*.45,y,z),.085*r,'steel',10,.07*r);rod('twin',(X(px0)+d_*L_*.45,y,z),(X(px1),y,z),.062*r,'steel',10,.055*r);rod('twin',(X(px1)-d_*.22,y,z),(X(px1)+d_*.01,y,z),.078*r,'steel',10);rod('bore',(X(px1),y,z),(X(px1)+d_*.02,y,z),.045*r,'dark',6)
for y in (-1.0,1.0):
    for p in (343,369): gun(692,491,y,Z(p))
for y in (-1.2,1.2):
    gun(1000,1080,y,Z(356),2.4);rod('ball',(X(990),y,Z(356)),(X(1022),y,Z(356)),.38,'steel',12,.26)
    gun(970,1045,y,Z(297),2.2);rod('ball',(X(960),y,Z(297)),(X(996),y,Z(297)),.34,'steel',12,.24)
# flag
def wave(j,z): return (X(652-j*13),-.75+.12*sin(j*.9),z-j*.028)
rod('pole',(X(657),-.75,Z(190)),(X(651),-.75,Z(105)),.035,'dark',5)
fv,ff,fu=[],[],[]
for j in range(9): fv+=[wave(j,Z(165)),wave(j,Z(106))]
for j in range(8):
    ff.append((2*j+2,2*j,2*j+1,2*j+3));fu+=[((7-j)/8,0),((8-j)/8,0),((8-j)/8,1),((7-j)/8,1)]
add('flag',fv,ff,fu,'flag')
P_=np.array([o.matrix_world@v.co for o in sc.objects for v in o.data.vertices]);print('SIZE',np.ptp(P_,0).round(2),'lo',P_.min(0).round(2),'TRIS',sum(count.values()));print(count)
for o in list(sc.objects):
    if o.name.split('.')[0] in('gear','midgear') :
        m=o.modifiers.new('d','DECIMATE');m.ratio=.60
        bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier='d')
import bmesh
def under(f):   # donor hull left under or around the new turret bases, keeping the domes
    c=[(abs(v.co.x),abs(v.co.y),v.co.z) for v in f.verts]
    return max(p[0] for p in c)<10.95 and min(p[2] for p in c)>2.42 and not all(min(np.hypot(p[0]-10.8,p[1]-y) for y in (1.97,4.18))<.74 for p in c)
for o in sc.objects:   # donor hull tops poking out under the deck rim
    if o.name.split('.')[0]=='hull':
        bm=bmesh.new();bm.from_mesh(o.data);d=[f for f in bm.faces if max(v.co.z for v in f.verts)>4.5 or all(abs(v.co.x)>11.4 and 2.78<v.co.z<3.62 and (1.5<abs(v.co.y)<2.7 or 3.7<abs(v.co.y)<4.7) for v in f.verts) or under(f)];print('hulltop',len(d))
        bmesh.ops.delete(bm,geom=d,context='FACES');bm.to_mesh(o.data);bm.free()
# drop faces that no camera above the ground can see; parts that will move keep all theirs
import time;t_=time.time()
from mathutils.bvhtree import BVHTree
MOVE={'caseliner','casedrum','casegun','caseshield','barrel','bands','breech','breechport','breechtop','recup','sleeve','trunnion','cradle','bore','brake','flak','sleeve4','house4','finder','cupola','tgun','bigdrum','bigshield','bigslot','bigport','ciws','ciwsgun','belt','rotor','mast','flag','pole','smallgun','rail','stairrail','ladder','stairside'}
for o in sc.objects:   # closed solids must face outwards: the game hides back faces
    bm=bmesh.new();bm.from_mesh(o.data)
    if bm.faces and all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True)<0:
        print('FLIPPED',o.name);bmesh.ops.reverse_faces(bm,faces=bm.faces[:]);bm.to_mesh(o.data)
    bm.free()
V_=[];F_=[]
for o in sc.objects:
    k=len(V_);V_+=[v.co.copy() for v in o.data.vertices];F_+=[tuple(i+k for i in p.vertices) for p in o.data.polygons]
bvh=BVHTree.FromPolygons(V_,F_)
dirs=[Vector((cos(a_)*cos(e_),sin(a_)*cos(e_),sin(e_))) for e_,n_ in ((.03,20),(.35,16),(.75,12),(1.15,6)) for a_ in [tau*(i+.5*(n_%5))/n_ for i in range(n_)]]+[Vector((0,0,1))]
def score(f,sg):   # can the outside see this side of the face?
    n=f.normal*sg;c=f.calc_center_median()
    return any(bvh.ray_cast(c+n*.004,q)[0] is None for q in dirs if q.dot(n)>.05)
for o in sc.objects:   # open shells: flip those whose inside faces out
    bm=bmesh.new();bm.from_mesh(o.data)
    if bm.faces and not all(e.is_manifold for e in bm.edges):
        if o.name.startswith('ramp'): bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(o.data)
        g=sum(f.calc_area()*(score(f,1)-score(f,-1)) for f in bm.faces);ar=sum(f.calc_area() for f in bm.faces)
        if g<-.05*ar: print('INVERTED',o.name,round(g/ar,2));bmesh.ops.reverse_faces(bm,faces=bm.faces[:]);bm.to_mesh(o.data)
    bm.free()
for o in sc.objects:
    bm=bmesh.new();bm.from_mesh(o.data);w=sum(f.calc_area() for f in bm.faces if not score(f,1) and score(f,-1))
    if w>.02: print('STILL-IN',o.name,round(w,2),'of',round(sum(f.calc_area() for f in bm.faces),2))
    bm.free()
cut_=0
for o in sc.objects:
    if o.name.split('.')[0] in MOVE: continue
    bm=bmesh.new();bm.from_mesh(o.data);d=[]
    for f in bm.faces:
        if f.calc_area()>.6: continue
        n=f.normal;c=f.calc_center_median();ds=[q for q in dirs if q.dot(n)>.02]
        if not any((bvh.ray_cast(p+n*.003,q)[0] is None or bvh.ray_cast(p+n*.014,q)[0] is None) for p in [c]+[c+(v.co-c)*w_ for w_ in (.85,.985) for v in f.verts] for q in ds): d.append(f)
    cut_+=sum(len(f.verts)-2 for f in d);bmesh.ops.delete(bm,geom=d,context='FACES');bm.to_mesh(o.data);bm.free()
print('CULLED',cut_,round(time.time()-t_,1),'s')
T={}
for o in sc.objects:
    o.data.calc_loop_triangles();k=o.name.split('.')[0];T[k]=T.get(k,0)+len(o.data.loop_triangles)
print('REAL TRIS',sum(T.values()),{k:v for k,v in T.items() if v>200})
bpy.ops.wm.save_as_mainfile(filepath=S+'/riesiger_proto.blend')
