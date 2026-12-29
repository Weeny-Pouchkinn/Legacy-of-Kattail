"""Unify the donor textures into dark steel. python textures.py WORK"""
import sys,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G,binary_dilation
S=sys.argv[1]
r0=np.random.default_rng(1)
def steel(src,out,target=.34,contrast=1.0,red=False,lo=0,hi=.85):
    a=np.asarray(Image.open(src).convert('RGB')).astype(float)/255
    if red:
        m=(a[...,0]>a[...,1]*1.3)&(a[...,0]>.3)&(a[...,2]<a[...,0]*.7); m=binary_dilation(m,iterations=5)
        good=~m&(a@[.3,.59,.11]>.12)
        w=G(good.astype(float),30)+1e-9; f=np.stack([G(a[...,k]*good,30)/w for k in range(3)],-1); n=r0.normal(0,.012,m.shape)[...,None]; a[m]=(f+n)[m]
    l=a@[.3,.59,.11]; ok=l>.06; mu=np.median(l[ok]); l=np.clip(target*(l/mu)**contrast,lo,hi)
    rgb=l[...,None]*np.array([.97,1.0,1.05]); 
    rgb=rgb*.88+a*.12*target/mu
    Image.fromarray((np.clip(rgb,0,1)*255).astype('uint8')).save(out)
steel(S+'/r/28_pImage_0.png',S+'/t28.png',.33,1.25,True)
steel(S+'/dora.png',S+'/dora_s.png',.31,1.0,False,.13,.50)
steel(S+'/r/150_Image_0.png',S+'/g150.png',.27)
r=np.random.default_rng(4);N=1024
def noise(s): 
    x=G(r.standard_normal((N,N)),s,mode='wrap');return x/x.std()
p=.29+.012*noise(40)+.010*noise((60,3))+.006*noise(1.2)
def line(y0,y1,x0,x1,v): p[y0:y1,x0:x1]=v if v<1 else p[y0:y1,x0:x1]+.05
for y in (0,256,512,768):
    o=(y//256%2)*170
    p[y:y+4]=.17;p[y+4:y+7]+=.07
    for x in range(o,N,341):
        p[y:y+256,x:x+4]=.17;p[y:y+256,x+4:x+7]+=.07
        p[y:y+256,x:min(N,x+341)]+=r.uniform(-.025,.025)
        for k in range(18,250,29):
            for dx in (14,-12):
                c=(x+dx)%N;p[y+k:y+k+5,c:c+5]+=.09;p[y+k+5:y+k+7,c:c+6]-=.09
    for k in range(18,N,29): p[y+13:y+18,k:k+5]+=.09;p[y+18:y+20,k:k+6]-=.09
Image.fromarray((np.clip(p[...,None]*np.array([.97,1,1.05]),0,1)*255).astype('uint8')).save(S+'/plate.png')
Image.open(S+'/flag.tga').convert('RGB').point(lambda v:int(v*.8)).save(S+'/flag.png')
t=np.full((128,128),.13)+r.normal(0,.008,(128,128))
for x in range(0,128,16): t[:,x:x+4]=.04;t[:,x+5:x+8]=.24
t[60:68]*=1.3
Image.fromarray((np.clip(t[...,None]*np.array([1.03,1,.98]),0,1)*255).astype('uint8')).save(S+'/track.png')

def grain(h,w,base): return base+r.normal(0,.006,(h,w))+G(r.standard_normal((h,w)),12)*.18
g=grain(256,1024,.12);rgb=np.stack([g,g,g*1.05],-1);W_=.40
def mark(y0,y1,x0,x1,c=(W_,W_,W_)): rgb[y0:y1,x0:x1]=np.array(c)+r.normal(0,.03,(y1-y0,x1-x0,1))
for x in range(20,960,95): mark(123,133,x,x+55)
mark(8,14,0,1024);mark(242,248,0,1024)
Image.fromarray((np.clip(rgb,0,1)*255).astype('uint8')).save(S+'/runway.png')
g=grain(512,512,.10);rgb=np.stack([g,g,g*1.05],-1);yy,xx=np.mgrid[:512,:512]-255.5;d=np.hypot(yy,xx)
rgb[(d>205)&(d<228)]=(.43,.37,.20);H=((abs(yy)<112)&(abs(abs(xx)-68)<17))|((abs(xx)<68)&(abs(yy)<16));rgb[H]=rgb[H]*.62+.27*.38+.03
rgb=np.rot90(rgb).copy();Image.fromarray((np.clip(rgb,0,1)*255).astype('uint8')).save(S+'/helipad.png')
# apache.png, chinook.png, f15c.png and f16.png are stored finished: the aircraft textures of the mod, darkened to match.
