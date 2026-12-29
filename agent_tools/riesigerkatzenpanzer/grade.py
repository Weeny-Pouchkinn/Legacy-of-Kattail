"""Weathering on the baked texture. python grade.py WORK"""
import sys,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,zoom,map_coordinates
S=sys.argv[1];N=4096
up=lambda a:np.repeat(np.repeat(a,2,0),2,1)
L=lambda n:np.load(f'{S}/out/{n}.npy').astype('f4')
col=L('col');ao=up(gaussian_filter(L('ao')[...,0],.6));pos=up((L('pos')-.5)*30);e=L('edge');edge=up(gaussian_filter(np.clip((1-e[...,0])*3.2-.12,0,1),.5));nz=up(e[...,1]*2-1)
x,y,z=[pos[...,i] for i in range(3)]
r=np.random.default_rng(5)
def noise(sx,sy,sz,seed):   # smooth noise in model space, so it runs across texture seams
    g=np.random.default_rng(seed).random((64,64,64)).astype('f4');q=8   # sampled at 1/2 size for speed
    c=[((v[::2,::2]*s)%62).ravel() for v,s in ((x,sx),(y,sy),(z,sz))]
    return up(map_coordinates(g,c,order=1).reshape(N//2,N//2))
big=noise(.35,.35,.5,1)*.6+noise(1.3,1.3,1.6,2)*.4
streak=noise(5.5,5.5,.35,3);fine=noise(9,9,9,4)
srgb=np.where(col<=.0031308,col*12.92,1.055*np.clip(col,1e-6,1)**(1/2.4)-.055)
sat=srgb.max(-1)-srgb.min(-1);lum=srgb.mean(-1);flag=np.clip((sat-.13)*9,0,1)
wall=np.clip(1-np.abs(nz)*1.6,0,1);topf=np.clip(nz*1.5-.4,0,1);metal=1-flag
c=srgb*1.18
c*=(1+(big-.5)*.30*metal)[...,None]
c*=(1-(np.clip(streak-.52,0,1)*.75*wall*(1-.6*flag)))[...,None]
c+=((np.clip(streak-.66,0,1)*.32*wall*metal)[...,None]*np.array([1.,.55,.28]))      # rust runs
c+=(edge*.13*metal*(.4+.8*fine)*(lum<.75))[...,None]*np.array([1.,.99,.95])          # worn edges
mud=np.clip((2.9-z+(big-.5)*1.7)/2.3,0,1)*np.clip(.35+streak*.9,0,1)
c=c*(1-.55*mud[...,None])+np.array([.40,.335,.25])*(.55*mud*(.65+.5*fine))[...,None]   # dried mud from the tracks
dust=topf*np.clip(big*1.5-.45,0,1)*.13*(1-.7*flag);c=c*(1-dust[...,None])+np.array([.45,.41,.34])*dust[...,None]
c*=(1+(fine-.5)*.09)[...,None]
a=np.clip(ao,0,1);c*=(.40+.60*a**.85)[...,None]
SW=[.60,.335,.10,.37,.36]
h=int(N*.0135)
for i,v in enumerate(SW): c[:h,i*N//8:(i+1)*N//8]=np.array([v,v*1.01,v*1.03])
# fill empty texels from the median grey so smaller mip levels do not go black
e_=col.sum(-1)==0;e_[:h]=False;c[e_]=np.array([.27,.28,.29])
im=Image.fromarray((np.clip(c[::-1],0,1)*255+.5).astype('u1'));im.save(S+'/out/lok_riesigerkatzenpanzer.png',compress_level=1)
im.resize((1400,1400),Image.LANCZOS).save(S+'/out/atlas_small.png');im.crop((0,0,1100,1100)).save(S+'/out/atlas_crop.png')
print('mean',c[~e_].mean(0))
