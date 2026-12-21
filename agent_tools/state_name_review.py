"""Build an offline review map of directional and numbered English state names."""
from pathlib import Path
import re
import json
import base64
import csv
from collections import Counter
from scipy.ndimage import maximum_position

import cv2
import numpy as np

out = Path("agent_tools/output")
out.mkdir(exist_ok=True)
names = {}
for file in ("geography/LOK_state_names", "global/LOK_jublio_system"):
    loc = Path(f"localisation/english/{file}_l_english.yml").read_text(encoding="utf-8-sig")
    for key, name in re.findall(r'(?m)^\s*STATE_(\d+):\d*\s+"([^"]*)"', loc):
        assert int(key) not in names
        names[int(key)] = name

province = np.zeros(65536, np.uint16)
states = {}
for file in Path("history/states").glob("*.txt"):
    script = re.sub(r"#.*", "", file.read_text(encoding="utf-8-sig"))
    sid = int(re.search(r"\bid\s*=\s*(\d+)", script)[1])
    ids = list(map(int, re.search(r"provinces\s*=\s*\{([^}]*)", script)[1].split()))
    province[ids] = sid
    owner = re.search(r"\bowner\s*=\s*(\w+)", script)
    states[sid] = owner[1] if owner else ""
assert states.keys() == names.keys(), states.keys() ^ names.keys()
lookup = np.zeros(1 << 24, np.uint16)
for line in Path("map/definition.csv").read_bytes().splitlines():
    if line.strip():
        pid, r, g, b = map(int, line.split(b";")[:4])
        lookup[r * 65536 + g * 256 + b] = province[pid]
b, g, r = cv2.split(cv2.imread("map/provinces.bmp"))
grid = lookup[r.astype(np.int32)*65536 + g.astype(np.int32)*256 + b]
assert set(np.unique(grid)) == set(names) | {0}
edge = cv2.dilate(grid, None) != cv2.erode(grid, None)
rows = []
colors = np.array([[30,43,56],[88,108,119],[244,101,70],[255,200,76],[75,204,190],[178,144,238]], np.uint8)
classes = np.ones(max(names)+1, np.uint8)
classes[0] = 0
distance = cv2.distanceTransform((~edge).astype(np.uint8), cv2.DIST_L2, 3)
anchors = maximum_position(distance, grid, sorted(names))
for sid, (y,x) in zip(sorted(names), anchors):
    name = names[sid]
    words = re.findall(r"\b(?:near|far|(?:north|south)(?:east|west)?(?:ern)?|east(?:ern)?|west(?:ern)?)\b", name, re.I)
    if re.match(r"^(Near|Far)\b", name) or len(words)>1:
        group = 2
    elif re.search(r" \d+$", name):
        group = 3
    elif re.match(r"^(North|South|West|East)\b", name):
        group = 4
    elif words or re.match(r"^(Upper|Lower|Central|Inner|Outer)\b", name):
        group = 5
    else:
        continue
    classes[sid] = group
    rows.append([sid, name, states[sid], group, int(x), int(y)])
labels = ["","", "Near / Far or stacked", "Other numbered", "Single cardinal prefix", "Other geographic"]
print(len(names), len(rows), Counter(row[3] for row in rows))
print([row[:2] for row in rows if row[3]==3])
with (out/"state_names.csv").open("w", encoding="utf-8-sig", newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow(["ID","Name","Owner","Pattern","New name"])
    for sid,name,owner,k,x,y in rows:
        writer.writerow([sid,name,owner,labels[k],""])
rgb = colors[classes[grid]]
rgb[edge] = rgb[edge]//2
cv2.imwrite(str(out/"state_names.png"), rgb[:,:,::-1])
def encode(im):
    return base64.b64encode(cv2.imencode(".png", im)[1]).decode()
data = json.dumps([rows,labels,names,colors.tolist()])
pixels = encode(cv2.merge([np.zeros_like(b), (grid>>8).astype('uint8'), grid.astype('uint8')]))
html = """<!doctype html><meta charset=utf-8><title>State name review</title>
<style>
body{margin:0;background:#111b26;color:#edf4fc;font:14px system-ui;display:flex;height:100vh}
aside{width:min(330px,40vw);display:flex;flex-direction:column;padding:15px;gap:7px}
h2{margin:0}button,input{background:#243649;color:white;border:0;padding:8px;text-align:left;border-radius:4px}
button:hover,.active{background:#46617b}section{overflow:auto}section button{width:100%;margin-bottom:3px}
main{flex:1;position:relative;overflow:hidden}canvas{cursor:grab}footer{position:absolute;bottom:10px;left:10px;background:#111b26ed;padding:9px;pointer-events:none}
</style><aside><h2>State name review</h2>Wheel to zoom · Drag to pan · Click to locate
<div id=filters></div><input id=q placeholder="Search name, ID or owner">
<button id=reset>Fit map</button><strong id=count></strong><section id=list></section></aside>
<main><canvas id=c></canvas><footer id=info>Hover for state ID and name</footer></main>
<script>
const [rows,labels,names,colors]=DATASET, col=k=>'rgb('+colors[k]+')',
ctx=c.getContext('2d'), base=document.createElement('canvas'), b=base.getContext('2d'),
img=new Image(), enabled=new Set([2,3,4,5]);
let z,X,Y,ids,shown=[],selected=0;
labels.forEach((s,k)=>{if(s)filters.innerHTML+='<label style="display:block;color:'+col(k)+'"><input type=checkbox checked value='+k+'> '+s+' · '+rows.filter(r=>r[3]==k).length+'</label>'});
function draw(){
 ctx.clearRect(0,0,c.width,c.height);ctx.drawImage(base,X,Y,base.width*z,base.height*z);
 ctx.font='bold 12px system-ui';ctx.textAlign='center';ctx.lineWidth=3;
 for(let [i,n,t,k,x,y] of shown){
 let a=X+x*z,d=Y+y*z;
 if(i===selected){ctx.strokeStyle='white';ctx.beginPath();ctx.arc(a,d,18,0,7);ctx.stroke()}
 if(z>=1.15||i===selected){let s=z>3?i+' '+n:i;ctx.strokeStyle='#101922';ctx.strokeText(s,a,d+4);ctx.fillStyle='white';ctx.fillText(s,a,d+4)}
 }}
function fit(){c.width=c.parentElement.clientWidth;c.height=c.parentElement.clientHeight;
 z=Math.min(c.width/base.width,c.height/base.height);X=(c.width-base.width*z)/2;Y=(c.height-base.height*z)/2;draw()}
function select(i){selected=i;info.textContent=i+' · '+names[i];
 let el=document.getElementById('row'+i);list.querySelector('.active')?.classList.remove('active');
 if(el){el.classList.add('active');el.scrollIntoView({block:'nearest'})}draw()}
function refresh(){
 shown=rows.filter(r=>enabled.has(r[3])&&r.slice(0,3).join(' ').toLowerCase().includes(q.value.trim().toLowerCase()));
 count.textContent=shown.length+' of '+rows.length+' candidates';list.replaceChildren();
 let palette=Array(65536).fill(colors[1]);palette[0]=colors[0];
 for(let [i,n,t,k,x,y] of shown){palette[i]=colors[k];let btn=document.createElement('button');btn.id='row'+i;
 btn.textContent=i+' · '+n+'  '+t;btn.style.borderLeft='4px solid '+col(k);
 btn.onclick=()=>{z=4;X=c.width/2-x*z;Y=c.height/2-y*z;select(i)};list.append(btn)}
 let frame=b.createImageData(base.width,base.height),p=frame.data;
 for(let j=0;j<ids.length;j++){let i=ids[j],v=palette[i],f=i!==ids[j-1]||i!==ids[j-base.width]?0.4:1;
 p[j*4]=v[0]*f;p[j*4+1]=v[1]*f;p[j*4+2]=v[2]*f;p[j*4+3]=255}
 b.putImageData(frame,0,0);selected=0;draw()}
img.onload=()=>{base.width=img.width;base.height=img.height;b.drawImage(img,0,0);
 let p=b.getImageData(0,0,img.width,img.height).data;ids=new Uint16Array(p.length/4);
 for(let j=0;j<ids.length;j++)ids[j]=p[j*4]+256*p[j*4+1];
 fit();refresh();window.onresize=reset.onclick=fit;q.oninput=refresh;
 filters.onchange=e=>{let k=+e.target.value;if(e.target.checked)enabled.add(k);else enabled.delete(k);refresh()};
 c.onwheel=e=>{e.preventDefault();let s=Math.min(16,Math.max(.05,z*Math.exp(-e.deltaY*.0015)));
 X=e.offsetX-(e.offsetX-X)*s/z;Y=e.offsetY-(e.offsetY-Y)*s/z;z=s;draw()};
 let drag=0;c.onpointerdown=e=>{drag=0;c.setPointerCapture(e.pointerId)};
 function hit(e){let x=Math.floor((e.offsetX-X)/z),y=Math.floor((e.offsetY-Y)/z);return x>=0&&x<base.width?ids[y*base.width+x]:0}
 c.onpointermove=e=>{if(e.buttons){drag+=Math.abs(e.movementX)+Math.abs(e.movementY);X+=e.movementX;Y+=e.movementY;draw()}
 let i=hit(e);info.textContent=i?i+' · '+names[i]:'—'};
 c.onpointerup=e=>{let i=hit(e);if(drag<5&&i)select(i)}
};img.src='data:image/png;base64,PIXELS';
</script>"""
(out/"state_names.html").write_text(html.replace("DATASET",data).replace("PIXELS",pixels),encoding="utf-8")
