"""List a vehicle's solid parts and draw them numbered, for camo_parts in vehicle_camo.py.

    python agent_tools/vehicle_parts.py light_mech landcruiser
"""
import sys,colorsys,numpy as np
import vehicle_camo as V
from PIL import Image,ImageDraw
S=V.OUTPUT;S.mkdir(parents=True,exist_ok=True)
def views(v,W=900):
    _,a=V.read_mesh(V.SOURCES/f"{V.VEHICLES[v]['mesh']}.mesh");p,t=a['p'],a['tri']
    part=V.parts(p,t);order=np.arange(part.max()+1)
    P=p[t];N=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);A=np.linalg.norm(N,axis=1)/2;bone=a['ix'][t[:,0],0]
    print(v,len(order),'parts')
    for k in range(min(len(order),70)):
        m=part==k;q=P[m].reshape(-1,3);print(k,'tri',m.sum(),'area',A[m].sum().round(2),'bone',np.unique(bone[m]).tolist(),'lo',q.min(0).round(1).tolist(),'hi',q.max(0).round(1).tolist())
    ims=[]
    for d in ((-1,0,0),(-1,.5,-1),(0,1,0),(0,0,-1),(0,0,1),(-1,-.6,1)):
        d=np.array(d,float);d/=np.linalg.norm(d);up=np.array([0,1,0]) if abs(d[1])<.9 else np.array([0,0,1.]);r=np.cross(up,d);r/=np.linalg.norm(r);u=np.cross(d,r)
        q=np.stack([P@r,-(P@u),P@d],-1);lo,hi=q.min((0,1)),q.max((0,1));s=(W-20)/max(hi[0]-lo[0],(hi[1]-lo[1])*1.5);H=int(W/1.5)
        z=np.full((H,W),-1e9);idm=np.full((H,W),-1);sh=np.zeros((H,W))
        n=N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9);l=.55+.45*abs(n@np.array([.3,.8,.5]))
        for i,x in enumerate(q):
            x=np.c_[(x[:,:2]-lo[:2])*s+10,x[:,2]];b0=np.floor(x[:,:2].min(0)).astype(int);b1=np.ceil(x[:,:2].max(0)).astype(int)+1
            gx,gy=np.meshgrid(np.arange(b0[0],min(b1[0],W))+.5,np.arange(b0[1],min(b1[1],H))+.5);e,f=x[1]-x[0],x[2]-x[0];D=e[0]*f[1]-e[1]*f[0]
            if abs(D)<1e-6 or not gx.size:continue
            w1=((gx-x[0,0])*f[1]-(gy-x[0,1])*f[0])/D;w2=((gy-x[0,1])*e[0]-(gx-x[0,0])*e[1])/D;zz=x[0,2]+w1*e[2]+w2*f[2]
            sl=np.s_[b0[1]:min(b1[1],H),b0[0]:min(b1[0],W)];k=(w1>=0)&(w2>=0)&(w1+w2<=1)&(zz>z[sl]);z[sl][k]=zz[k];idm[sl][k]=part[i];sh[sl][k]=l[i]
        pal=np.array([colorsys.hsv_to_rgb(i*.381%1,.65,1) for i in range(len(order))]+[(.2,.2,.2)])
        im=Image.fromarray((pal[idm]*np.where(idm<0,1,sh)[...,None]*255).astype(np.uint8));dr=ImageDraw.Draw(im)
        for k in np.unique(idm[idm>=0]):
            y,x=np.nonzero(idm==k)
            if len(y)>120 and k<70:
                j=np.argmin((x-x.mean())**2+(y-y.mean())**2);dr.text((x[j]-6,y[j]-6),str(k),fill='black',font_size=13)
        ims.append(im)
    H=ims[0].height;o=Image.new('RGB',(W*2,H*3))
    for i,im in enumerate(ims):o.paste(im,(i%2*W,i//2*H))
    o.save(f'{S}/parts_{v}.png')
for name in sys.argv[1:]:views(name)
