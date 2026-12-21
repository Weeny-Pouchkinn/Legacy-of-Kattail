"""Run from repository root to regenerate the VP review workbook."""
from pathlib import Path
from collections import Counter
import re, io, itertools, math
import cv2
import numpy as np
from scipy.ndimage import maximum_position
import xlsxwriter

def read(p):
    return Path(p).read_text(encoding='utf-8-sig')

names={}
for f in ['geography/LOK_state_names','global/LOK_jublio_system','national_attributes/LOK_countries']:
    names.update(re.findall(r'(?m)^\s*(STATE_\d+|[A-Z0-9]{3}):\d*\s+"([^"]*)"',read('localisation/english/'+f+'_l_english.yml')))
slots={k:int(n) for f in Path('common/state_category').glob('*.txt') for k,n in re.findall(r'(\w+)\s*=\s*\{\s*local_building_slots\s*=\s*(\d+)',read(f))}
states=[]
ports=set()
for f in Path('history/states').glob('*.txt'):
    t=re.sub('#.*','',read(f))
    def field(key):
        m=re.search(r'\b'+key+r'\s*=\s*"?(\w+)',t)
        return m[1] if m else '-'
    sid=int(field('id'))
    ids=list(map(int,re.search(r'provinces\s*=\s*\{([^}]*)',t)[1].split()))
    vp={int(p):int(v) for p,v in re.findall(r'victory_points\s*=\s*\{\s*(\d+)\s+(\d+)\s*\}',t)}
    if len(vp)!=t.count('victory_points') or not vp.keys()<=set(ids): print('check',sid,vp)
    ports.update(map(int,re.findall(r'\b(\d+)\s*=\s*\{[^{}]*naval_base\s*=\s*[1-9]',t)))
    cat=field('state_category')
    bands=[] if cat=='space' else [(10,20),(3,5)] if slots[cat]>=5 else [(3,10)]
    # Count distinct occupied provinces regardless of their VP values.
    if len(vp)<len(bands):
        states.append((field('owner'),sid,cat,ids,vp,bands[len(vp):]))

from scipy.ndimage import find_objects
names.update(KUS='Kusnurk',WWW='Water')
lut=np.zeros(1<<24,np.uint16)
terrain={}
coast=set()
arivoejo=set()
sea=np.zeros(65536,bool)
for line in read('map/definition.csv').splitlines():
    if not line.strip(): continue
    p,r,g,b,kind,shore,land,*_=line.split(';')
    p=int(p)
    lut[int(r)*65536+int(g)*256+int(b)]=p
    if int(_[0])==5: arivoejo.add(p)  # map/continent.txt
    terrain[p]=land
    sea[p]=kind!='land'
    if shore=='true': coast.add(p)
rail={int(x) for l in read('map/railways.txt').splitlines() for x in l.split()[2:]}
hub={int(l.split()[1]) for l in read('map/supply_nodes.txt').splitlines() if l.strip()}
b,g,r=cv2.split(cv2.imread('map/provinces.bmp'))
grid=lut[r.astype(np.int32)*65536+g.astype(np.int32)*256+b]
edge=cv2.dilate(grid,None)!=cv2.erode(grid,None)
dist=cv2.distanceTransform((~edge).astype('uint8'),cv2.DIST_L2,3)
boxes=find_objects(grid)
def anchor(p):
    y,x=boxes[p-1]
    j,i=np.unravel_index(np.argmax(np.where(grid[y,x]==p,dist[y,x],-1)),grid[y,x].shape)
    return int(i+x.start),int(j+y.start)
xy={p:anchor(p) for p in terrain if p and boxes[p-1]}
def picture(ids,p,vp,chosen):
    x,y=xy[p]
    w=max(34,max(max(abs(x-xy[q][0]),abs(y-xy[q][1])*1.55) for q in ids)*1.24)
    w=min(w,180)
    a=np.arange(224)-112
    xx=(x+np.rint(a*w/112).astype(int))%grid.shape[1]
    yy=np.clip(y+np.rint(a[40:184]*w/112).astype(int),0,len(grid)-1)
    ix=np.ix_(yy,xx)
    z=grid[ix]
    img=np.full((*z.shape,3),(100,111,118),np.uint8)
    img[sea[z]]=(86,54,24)
    img[np.isin(z,ids)]=(156,193,166)
    img[z==p]=(65,195,255)
    img[edge[ix]]//=2
    for q in [*vp,*chosen]:
        pt=tuple(round((v-u)*112/w+c) for v,u,c in zip(xy[q],(x,y),(112,72)))
        cv2.circle(img,pt,6,(25,31,37),-1)
        cv2.circle(img,pt,4,(45,55,231) if q==p else (250,250,250) if q in vp else (235,79,158),-1)
    return io.BytesIO(cv2.imencode('.png',img)[1].tobytes())

def score(p):
    return (dict(urban=14,plains=5,hills=3,forest=2,bridge=-20,tunnel=-20).get(terrain[p],0)
            +8*(p in ports)+5*(p in hub)+4*(p in rail)+min(3,dist[xy[p][::-1]]/4))
rows=[]
audit=[]
for o,s,c,ids,vp,m in sorted(states):
    if arivoejo.intersection(ids): continue
    base=[names[o],o,names['STATE_'+str(s)],s,c]
    free=sorted(set(ids)-vp.keys())
    need=max(0,(2 if slots[c]>=5 else 1)-len(vp)) if c!='space' else 0
    k=min(len(m),len(free))
    def rank(pair):
        spread=sum(min(60,math.dist(xy[p],xy[q]))/12 for i,p in enumerate(pair) for q in [*vp,*pair[:i]])
        return sum(score(p)*(1.25 if i==0 else 1) for i,p in enumerate(pair))+spread+40*bool(coast.intersection(pair) and not coast.intersection(vp))
    chosen=max(itertools.permutations(free,k),key=rank)
    assert not (coast.intersection(free) and k and not coast.intersection(vp) and not coast.intersection(chosen))
    bands=list(m)
    def band(b): return '%d-%d'%b
    old=', '.join(f'{p} ({v})' for p,v in vp.items()) or 'None'
    for i,p in enumerate(chosen):
        lo,hi=bands[i]
        value=(min(20,10+(slots[c]-5)) if lo==10 else 4 if hi==5 else min(10,3+slots[c]))
        features=', '.join(n for n,group in [('Port',ports),('Supply hub',hub),('Rail',rail)] if p in group)
        rows.append(base+[p,terrain[p],'Yes' if p in coast else 'No',band(bands[i]),value,'',None,len(vp),features,old,'',picture(ids,p,vp,chosen)])
    assert need == len(m) and need > 0
    status='Too few provinces' if need>k else 'Proposed'
    audit.append(base+[status,len(ids),len(vp),old,need,len(vp)+need,k,', '.join(map(str,chosen)),need-k or ''])
print(Counter(a[5] for a in audit),len(rows),sum(a[9]>0 for a in audit),sum(a[9] for a in audit),Counter(r[12] for r in rows),Counter(r[7] for r in rows),Counter(r[6] for r in rows))


out=Path('agent_tools/output/VP_Count_Audit.xlsx')
out.parent.mkdir(exist_ok=True)
book=xlsxwriter.Workbook(out)
def fmt(bg,fg='#183245',bold=False):
    return book.add_format(dict(bg_color=bg,font_color=fg,bold=bold,valign='vcenter',text_wrap=True,font_size=10))
title=fmt('#16324A','#FFFFFF',True)
head=fmt('#12746F','#FFFFFF',True)
normal=[fmt('#F0F5F8'),fmt('#FFFFFF')]
edit=fmt('#DDF2FF','#004581',True)
alert=fmt('#FFE7B7','#823A04',True)
def sheet(name,caption,headers,widths,data,maps=False):
    sh=book.add_worksheet(name)
    sh.hide_gridlines(2)
    sh.set_zoom(85)
    sh.freeze_panes(2,2)
    sh.merge_range(0,0,0,len(headers)-1,caption,title)
    sh.set_row(0,28)
    sh.set_row(1,34)
    sh.write_row(1,0,headers,head)
    sh.autofilter(1,0,len(data)+1,len(headers)-1)
    for j,w in enumerate(widths): sh.set_column(j,j,w)
    for i,row in enumerate(data,2):
        sh.set_row(i,114 if maps else 45)
        for j,v in enumerate(row[:len(headers)]):
            style=normal[i%2]
            if maps and j in [9,10,15]: style=edit
            if (maps and j==6 and v in ['tunnel','bridge','lakes']) or (not maps and j==13 and v): style=alert
            sh.write(i,j,v,style)
        if maps:
            sh.insert_image(i,11,str(row[5])+'.png',dict(image_data=row[-1],x_offset=4,y_offset=4,object_position=4,description='Province '+str(row[5])+' in '+row[2]))
    return sh
base=['Nation','Tag','State','State ID','Category']
sheet('Proposals','VP SITES    /    Fill blue cells. Red dot = proposal   â€¢   White = existing   â€¢   Purple = other proposal   â€¢   Green = state   â€¢   Navy = water',
      base+['Province','Terrain','Coast','Suggested range','Value','Your VP name','Location   /   north up','Existing VPs','Infrastructure','Existing province (VP)','Notes'],
      [21,8,22,10,15,12,12,10,10,10,25,34,14,16,24,30],rows,True)
headers=base+['Status','Provinces','VP count','Existing province (VP)','Count deficit','Target count','New sites','Proposed provinces','Still needed']
widths=[22,9,25,10,16,21,12,11,36,12,19,11,23,17]
sheet('Shortlist','STATES BELOW TARGET    /    Amber counts indicate missing sites with no available province.',headers,widths,audit)
sheet('Exceptions','LIMITED SPACE    /    Two distinct sites require at least two provinces.',headers,widths,[a for a in audit if a[-1]])
sh=book.add_worksheet('Guide')
sh.set_column(0,0,26)
sh.set_column(1,1,100)
sh.hide_gridlines(2)
sh.write_row(0,0,['VP AUDIT','How to review these proposals'],title)
for i,(label,note) in enumerate([
('Start here','Enter names, values and notes in blue cells. Suggested values apply only to new sites.'),
('Targets','One distinct VP province below large_town and two from large_town upward. Existing values never affect eligibility. Space and states containing any Arivoejo province (continent 5) are excluded.'),
('Still needed','Remaining deficit after all available provinces are used. See Exceptions for states with insufficient provinces.'),
('Maps','Local crops centred on each proposal. Gold marks the proposed province. Grey is other land. Dots are interior reference points, not exact building coordinates. Distant parts of a state may be cropped.'),
('Selection','Prefer one coast per state, counting existing VPs. Favour urban terrain, ports, supply hubs, rail access, plains and separation. Amber terrain needs review for special infrastructure or lake provinces.'),
('Values','Primary values rise with category slots from 10 to 19. Secondary sites get 4. Single sites get 3 plus slots, up to 10.'),
('History','history/states/*.txt â€¢ owner, provinces, state_category and victory_points. Category ranking uses common/state_category/*.txt.'),
('Geography','map/provinces.bmp â€¢ map/definition.csv â€¢ map/railways.txt â€¢ map/supply_nodes.txt. Coast uses the definition flag.'),
('Names','localisation/english/ geography and national_attributes. Base English names with KUS and WWW from history/countries. Tags identify owners independently of ideology.')],1):
    sh.set_row(i,48)
    sh.write(i,0,label,head)
    sh.write(i,1,note,normal[i%2])
book.close()
import zipfile,xml.etree.ElementTree as ET
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    drawing=ET.fromstring(z.read('xl/drawings/drawing1.xml'))
    assert [int(e.find('{*}from/{*}row').text) for e in drawing]==list(range(2,len(rows)+2))
    assert len({r[5] for r in rows})==len(rows)
    for n,count in enumerate([len(rows),len(audit),sum(bool(a[-1]) for a in audit)],1):
        assert len(ET.fromstring(z.read(f'xl/worksheets/sheet{n}.xml')).findall('.//{*}row'))==count+2
print(out.stat().st_size,[a[2:4] for a in audit if a[5]=='Too few provinces'])

