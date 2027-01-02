from base import *
from PIL import ImageDraw
def render(P,p,sz=56,k=8,ter=None,hl=None):
    ys,xs=np.where(P==p); cy,cx=int((ys.min()+ys.max())/2),int((xs.min()+xs.max())/2)
    y0,x0=max(0,cy-sz//2),max(0,cx-sz//2); s=P[y0:y0+sz,x0:x0+sz]
    rng=np.random.default_rng(1); c=rng.integers(95,175,(30000,1)).repeat(3,1)+rng.integers(-12,12,(30000,3))
    im=c[s].astype(np.uint8); im[s==p]=(235,200,40)
    im=im.repeat(k,0).repeat(k,1); t=s.repeat(k,0).repeat(k,1)
    e=np.zeros(t.shape,bool); e[:,1:]|=t[:,1:]!=t[:,:-1]; e[1:]|=t[1:]!=t[:-1]; im[e]=20
    im=Image.fromarray(im); ImageDraw.Draw(im).text((4,4),str(p),fill=(255,255,255)); return im
def sheet(ims,cols,fn):
    w,h=ims[0].size; o=Image.new("RGB",(cols*(w+6),-(-len(ims)//cols)*(h+6)))
    for i,m in enumerate(ims): o.paste(m,(i%cols*(w+6),i//cols*(h+6)))
    o.save(fn)
if __name__=="__main__":
    P,_,_=load(); sheet([render(P,p) for p in(17941,10506,11427,17051,17985,7079)],3,"ex.png")
