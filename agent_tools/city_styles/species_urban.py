"""Urban pixels by species and city group. Caches a state map and crops for the theme previews."""
import csv, re, collections
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import label
R=Path(__file__).resolve().parents[2]
sp,own,prov,name,wall=({},{},{},{},{})
for f in (R/'history/states').glob('*.txt'):
    s=f.read_text(encoding='utf-8-sig',errors='replace'); i=int(re.search(r'\bid\s*=\s*(\d+)',s)[1])
    m=re.search(r'set_variable = \{ species = (\d+)',s); sp[i]=int(m[1]) if m else 0
    m=re.search(r'\n\s*owner\s*=\s*(\w+)',s); own[i]=m[1] if m else '-'
    name[i]=f.stem
    for p in re.search(r'provinces\s*=\s*\{([^}]*)\}',s)[1].split(): prov[int(p)]=i
rgb={}
for r in csv.reader(open(R/'map/definition.csv',encoding='utf-8-sig',errors='replace'),delimiter=';'):
    if r[0].isdigit(): rgb[int(r[1])<<16|int(r[2])<<8|int(r[3])]=int(r[0])
a=np.array(Image.open(R/'map/provinces.bmp').convert('RGB')).astype(np.int64); k=a[...,0]<<16|a[...,1]<<8|a[...,2]
u,inv=np.unique(k,return_inverse=True)
st=np.array([prov.get(rgb.get(int(v),0),0) for v in u])[inv.reshape(k.shape)]
species=np.zeros(st.max()+1,int)
for i,v in sp.items(): species[i]=v
S=species[st]; urb=np.isin(np.array(Image.open(R/'map/terrain.bmp')),(13,23,24)); c=np.array(Image.open(R/'map/cities.bmp'))
np.savez_compressed(R/'agent_tools/output/modern_cities/species.npz',species=S.astype(np.uint8),state=st.astype(np.uint16))
print('urban by species',collections.Counter(S[urb].tolist()).most_common(14))
lab,n=label(urb)
for x in (15,1):
    m=urb&(S==x); print('species',x,'pixels',m.sum(),'states',sum(v==x for v in sp.values()),'groups',np.unique(c[m],return_counts=True))
    print(' owners',collections.Counter(own.get(i,'-') for i in st[m].tolist()).most_common(8))
    ids,ct=np.unique(lab[m],return_counts=True)
    for j in np.argsort(-ct)[:9]:
        q=np.nonzero(lab==ids[j]); cy,cx=int(q[0].mean()),int(q[1].mean()); s=int(np.bincount(st[lab==ids[j]]).argmax())
        print('  patch',ct[j],'at',cx,cy,name.get(s),own.get(s))
