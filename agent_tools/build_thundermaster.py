"""Blender 4.3 background build. Build attack, --run and --idle separately. Use --idle --portrait for a still."""
import bpy
import numpy as np
import math
import random
from mathutils import Vector
from pathlib import Path
import sys

out = Path(__file__).resolve().parent / 'output' / 'thundermaster'
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 20
running = '--run' in sys.argv
idle = '--idle' in sys.argv
attacking = not (running or idle)
moving = not idle
stem = 'Thundermaster_Run' if running else 'Thundermaster_Idle' if idle else 'Thundermaster'
scene.frame_end = 33 if attacking else 17
scene.frame_start = 1
V = Vector
pi = math.pi


def material(name, color, metal=0, glow=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.cycles.emission_sampling = "NONE"
    b = m.node_tree.nodes['Principled BSDF'].inputs
    rgb = tuple((v/255)**2.2 for v in bytes.fromhex(color)) + (1,)
    m.diffuse_color = b['Base Color'].default_value = rgb
    b['Metallic'].default_value = metal
    b['Roughness'].default_value = .36 if metal else .65
    if glow:
        b['Emission Color'].default_value = rgb
        b['Emission Strength'].default_value = glow
    return m


fur = material('Chestnut', '92745f')
cream = material('Ivory', 'd6c6b0')
pink = material('Ear velvet', 'b46260')
dark = material('Seal', '362331')
steel = material('Midnight enamel', '303945', .24)
blue = material('Cobalt', '435470', .21)
gold = material('Antique gold', 'b28b51', .38)
hem = material('Indigo', '141930')
leather = material('Wrap', '552f2a')
eye = material('Obsidian', '211419', .12)
light = material('Storm crystal', '38cdff', .1, 2.4)
core = material('Arc', '8fefff', 0, 7)


iris = material('Hazel', '724028')
glint = material('Catchlight', 'fff9ef')
for mat in (eye, iris):
    mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .18

# Periodic grain along the circumference, with separate maps for each finish.
rng_tex = np.random.default_rng(349)
v,u = np.mgrid[0:512,0:1024].astype('f') / np.array([512,1024], dtype='f')[:,None,None]


def grain(w,h,x=u,y=v):
    field = rng_tex.normal(size=(h,w))
    a,b = x*w,y*h
    i,j = np.floor(a).astype(int),np.floor(b).astype(int)
    return sum(field[(j+l)%h,(i+k)%w] * (1-abs(a-i-k)) * (1-abs(b-j-l))
               for k in (0,1) for l in (0,1))


textured = (fur,cream,pink,steel,blue,gold,leather,hem)
for mat in textured:
    color = np.array(mat.diffuse_color[:3])
    noise = grain(46,23)*.095 + grain(512,256)*.073
    if mat in (fur,cream,pink):
        flow = u+.012*np.sin(2*pi*(4*u+v))+.002*grain(20,12)
        noise += .24*grain(310,14,flow)+.16*grain(118,7,flow)+.28*(v-.5)
    elif mat == leather:
        seam = (v*16-u)%1
        noise += .18*grain(102,57) - .65*(seam<.085)+.35*(seam>.91)
    elif mat == hem:
        noise += .13*np.cos(2*pi*u*140)*np.sin(2*pi*v*76)
    else:
        noise += .12*grain(9,8)+.15*grain(16,190)
        noise += .6*(grain(6,270,u,v+.31*np.sin(2*pi*u))>1.55)
    rgb = color * np.maximum(.15,1+noise[:,:,None])
    if mat in (blue,steel):
        # Dark seams, highlights on rolled edges and rubbed patches on field armour.
        fold = v+.034*np.sin(2*pi*4*u)+.009*grain(22,4)
        wear = grain(20,14)+.46*grain(135,72)
        rgb *= (.64+.4*np.sin(pi*v)-.32*np.exp(-((fold-.18)/.06)**2)
                +.29*np.exp(-((fold-.26)/.044)**2))[:,:,None]
        rgb[abs(v-.09)<.013] *= .33
        rgb[(v<.04)&(wear>-.35)] = (.18,.205,.226)
        rgb[(v>.08)&(v<.13)&(wear>1)] *= 2.4
    img = bpy.data.images.new(mat.name+' surface',1024,512,alpha=False)
    pixels = np.ones((512,1024,4),dtype='f')
    pixels[:,:,:3] = np.clip(rgb,0,1)**(1/2.2)
    img.pixels.foreach_set(pixels.ravel())
    img.pack()
    tree = mat.node_tree
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.location = (-520,280)
    tree.links.new(tex.outputs['Color'],tree.nodes['Principled BSDF'].inputs['Base Color'])


def node(name, p, parent=None, data=None):
    o = bpy.data.objects.new(name, data)
    scene.collection.objects.link(o)
    o.parent = parent
    o.location = p
    return o


def form(parent, m, p, rings, n=10, tilt=(0,0,0), smooth=False):
    # Stack elliptical cross sections with optional centre offsets.
    vertices, faces = [], []
    for j, (z, a, b, *offset) in enumerate(rings):
        x,y = offset or (0,0)
        for i in range(n):
            t = (i+.5)*2*pi/n
            vertices.append((x+a*math.cos(t), y+b*math.sin(t), z))
            k, l = j*n+i, j*n+(i+1)%n
            if j:
                faces.append((k-n,l-n,l,k))
    faces.extend([tuple(reversed(range(n))), tuple(range(j*n,j*n+n))])
    data = bpy.data.meshes.new(m.name)
    data.from_pydata(vertices, [], faces)
    if m in textured:
        layer = data.uv_layers.new()
        for face in data.polygons:
            for corner,idx in enumerate(face.loop_indices):
                level,i = divmod(data.loops[idx].vertex_index,n)
                if face.index < j*n:
                    uv = ((face.index%n + int(corner in (1,2)))/n, level/j)
                else:
                    t = (i+.5)*2*pi/n
                    uv = (.5+.25*math.cos(t),.67+.26*math.sin(t))
                layer.data[idx].uv = uv
    data.materials.append(m)
    for f in data.polygons:
        f.use_smooth = smooth
    o = node(m.name, p, parent, data)
    o.rotation_euler = tilt
    return o


def oval(parent, m, p, r, tilt=(0,0,0), n=12):
    a,b,c = r
    return form(parent,m,p,[(c*z,a*w,b*w) for z,w in
                [(-.99,.14),(-.78,.63),(-.43,.91),(0,1),(.43,.91),(.78,.63),(.99,.14)]], n, tilt, True)


def rod(parent,m,p,q,a,b=None,n=8):
    d = V(q)-V(p)
    b = a if b is None else b
    return form(parent,m,p,[(0,a,a),(d.length,b,b)],n,d.to_track_quat('Z','Y').to_euler())


base = node('Thundermaster',(0,0,0))
body = node('Mantle',(0,0,.81),base)
head = node('Watch',(0,-.08,.87),body)
def attach(parent,part,origin):
    part.parent = parent
    part.location -= V(origin)


legs = {}
for s in (-1,1):
    x = s*.34
    hip = node('Hip',(x,0,.79),base)
    knee = node('Knee',(0,-.06,-.34),hip)
    foot = node('Ankle',(s*.08,.06,-.31),knee)
    legs[s] = hip,knee,foot
    oval(base,fur,(x,.03,.56),(.24,.24,.33),(0,-s*.33,0))
    oval(base,cream,(s*.42,-.104,.112),(.17,.305,.115),(0,0,s*.26))
    for k in (-1,0,1):
        oval(base,cream,(s*.48+k*.077,-.32,.08),(.068,.117,.075))
    rod(base,steel,(s*.42,0,.14),(x,-.06,.45),.123,.178)
    for z,r in [(.17,.14),(.405,.18)]:
        rod(base,gold,(s*(.45-z*.24),-.031,z),(s*(.444-z*.24),-.036,z+.029),r)
    oval(base,blue,(x,-.196,.422),(.14,.08,.159))
    oval(base,gold,(x,-.269,.434),(.048,.019,.067),n=6)
    for part in list(base.children):
        if part.type != 'MESH':
            continue
        if part.data.materials[0] == fur:
            attach(hip,part,(x,0,.79))
        elif part.data.materials[0] == cream:
            attach(foot,part,(s*.42,0,.14))
        else:
            attach(knee,part,(x,-.06,.45))
oval(base,cream,(0,.33,.79),(.165,.16,.17))
form(body,hem,(0,0,0),[(-.31,.55,.36),(.055,.327,.245)])
for i in range(10):
    t = i*pi/5
    panel = node('Tasset',(0,0,0),body)
    panel.rotation_euler.z = t
    for m,w,z in [(gold,.17,-.32),(steel,.155,-.295)]:
        form(panel,m,(0,0,0),[(z,w*.4,.031,0,-.39),(z+.086,w,.05,0,-.362),(.04,.107,.04,0,-.236 if m==gold else -.249)],6)
oval(body,fur,(0,0,.365),(.41,.289,.414))
for s in (-1,1):
    oval(body,cream,(s*.119,-.135,.418),(.211,.169,.261),(0,s*.39,0))
rod(body,steel,(0,0,-.028),(0,0,.15),.349,.33,12)
for z in (-.023,.124):
    rod(body,gold,(0,0,z),(0,0,z+.022),.352,n=12)
oval(body,gold,(0,-.335,.06),(.115,.037,.119),n=8)
oval(body,steel,(0,-.366,.06),(.077,.024,.08),n=8)
form(body,light,(0,-.395,.06),[(-.058,.002,.003),(0,.036,.012),(.058,.002,.003)],4)
for z,r,m in [(.552,.353,gold),(.575,.36,steel),(.645,.316,gold)]:
    rod(body,m,(0,0,z),(0,0,z+.048),r,r-.017,14)

# Tapered skull, high-set lateral eyes, split upper lip and whisker pads.
form(head,fur,(0,0,0),[(-.154,.115,.145,0,-.074),(-.097,.236,.253,0,-.048),
     (.025,.31,.32,0,-.029),(.147,.292,.285,0,.005),(.248,.231,.197,0,.02),
     (.304,.128,.123,0,.031),(.32,.048,.052,0,.03)],18,smooth=True)
oval(head,cream,(0,-.318,-.077),(.118,.136,.072))
oval(head,fur,(0,-.259,.049),(.151,.208,.124),(.32,0,0))
ears = []
for s in (-1,1):
    ear = node('Ear',(s*.125,.039,.216),head)
    ears.append(ear)
    for m,y,w,h in [(fur,0,.135,.82),(pink,-.036,.094,.74)]:
        form(ear,m,(0,y,0),[(0,.054,.04),(.22,w*.8,.065),(.46,w,.065),
             (h*.83,w*.72,.043,0,.045),(h*.963,w*.37,.026,0,.087),
             (h,.014,.012,0,.095)],12,smooth=True)
    oval(head,fur,(s*.167,-.154,.003),(.145,.168,.105))
    oval(head,cream,(s*.12,-.253,-.048),(.126,.165,.086),(0,0,s*.45))
    oval(head,cream,(s*.074,-.39,-.029),(.105,.109,.081))
    socket = node('Eye',(s*.211,-.186,.142),head)
    socket.rotation_euler = (-.13,0,s*.83)
    oval(socket,iris,(0,0,0),(.059,.034,.069),n=16)
    oval(socket,eye,(-s*.003,-.017,.002),(.047,.021,.055),n=16)
    oval(socket,glint,(-.013,-.037,.023),(.012,.006,.013))
    for k in range(3):
        start = (s*(.107+.017*k),-.486+.013*k,-.028+.013*k)
        rod(head,cream,start,(s*(.39+.03*k),-.402+.045*k,-.065+.055*k),.004,.0008,4)
        oval(head,fur,start,(.006,.005,.006),n=6)
    rod(head,dark,(0,-.496,-.034),(s*.047,-.489,-.057),.006,.002)
rod(head,dark,(0,-.501,.014),(0,-.498,-.034),.006)
form(head,pink,(0,-.49,.032),[(-.033,.009,.009),(.01,.054,.025),(.027,.035,.017)],8)

for s in (-1,1):
    shoulder = node('Pauldron',(s*.415,0,.524),body)
    shoulder.rotation_euler.y = s*.44
    for j in range(3):
        z,r = -.16+j*.095,.291-j*.029
        form(shoulder,gold,(0,0,z),[(0,r,.335-j*.025),(.027,r,.335-j*.025)],12)
        form(shoulder,blue if j==2 else steel,(0,0,z+.027),[(0,r,.334-j*.025),(.118,r*.72,.208),(.163,r*.39,.112)],12)
    oval(shoulder,gold,(0,-.294,.066),(.054,.034,.054))
def arm(side,label):
    shoulder = node(label+'Upper',(side*.46,0,.474),body)
    rod(shoulder,fur,(0,0,0),(0,0,.372),.149,.124)
    cuff = node(label+'Cuff',(0,0,.372),shoulder)
    oval(cuff,steel,(0,0,0),(.143,.143,.143))
    rod(cuff,blue,(0,0,0),(0,0,.325),.146,.092)
    for z in (.016,.086,.284):
        rod(cuff,gold,(0,0,z),(0,0,z+.026),.155-.158*z)
    paw = node(label+'Grip',(0,0,0),body)
    oval(paw,fur,(side*.039,.013,0),(.105,.097,.109))
    for k in range(4):
        oval(paw,cream,(-side*.039,-.042,.069-.046*k),(.067,.052,.03))
    oval(paw,fur,(side*.066,-.062,.047),(.044,.045,.068),(.44,0,0))
    return shoulder,cuff,paw


rear = arm(-1,'Rear')
front = arm(1,'Front')
hand = rear[2]
rod(hand,leather,(0,0,-.54),(0,0,.72),.035,.035)
for k in range(11):
    z = -.47+.103*k
    rod(hand,gold,(0,0,z),(0,0,z+.014),.039)
rod(hand,gold,(0,0,-.52),(0,0,-.635),.061,.002)
rod(hand,steel,(0,0,.56),(0,0,.745),.053,.104)
for s in (-1,1):
    rod(hand,gold,(0,0,.584),(s*.142,0,.737),.038,.052,5)
    rod(hand,gold,(s*.142,0,.737),(s*.098,0,.95),.054,.001,5)
rod(hand,light,(0,0,.72),(0,0,1.26),.072,.043,6)
rod(hand,light,(0,0,1.26),(0,0,1.53),.043,.001,6)
rod(hand,core,(0,0,.73),(0,0,1.45),.042,.009)
rng = random.Random(17)
bolts = []
for k in range(3):
    bolt = node('Discharge',(0,0,1.37),hand)
    bolts.append(bolt)
    p = V((0,0,0))
    for j in range(1,19):
        q = V((rng.uniform(-.135,.135),rng.uniform(-.136,.136),j*.156))
        rod(bolt,core,p,q,.029-j*.0011,.024-j*.0011,5)
        if j in (3,6,9,13,16):
            u = p.copy()
            for h in range(4):
                v = u + V((rng.uniform(-.12,.12),(-1)**j*rng.uniform(.056,.178),rng.uniform(.04,.21)))
                rod(bolt,light,u,v,.017-h*.004,.013-h*.004,4)
                u = v
        p = q


def key(o, field, value, f):
    setattr(o,field,value)
    o.keyframe_insert(data_path=field,frame=f)


def ease(x):
    t = min(1,max(0,x))
    return t*t*(3-2*t)


def reach(parts,side,target,orientation,f):
    upper,elbow,paw = parts
    d = target-upper.location
    assert .05 < d.length < .726, (f,side,d.length)
    axis = d.normalized()
    pole = V((side*.83,.1,-1))
    bend = (pole-axis*axis.dot(pole)).normalized()
    along = (.372**2-.354**2+d.length_squared)/(2*d.length)
    joint = axis*along+bend*math.sqrt(.372**2-along**2)
    for obj in parts:
        obj.rotation_mode = 'QUATERNION'
    rot = joint.to_track_quat('Z','Y')
    key(upper,'rotation_quaternion',rot,f)
    key(elbow,'rotation_quaternion',rot.inverted() @ (d-joint).to_track_quat('Z','Y'),f)
    key(paw,'location',target,f)
    key(paw,'rotation_quaternion',orientation,f)


for f in range(1,scene.frame_end+1):
    phase = 2*pi*(f-1)/16
    swing = math.sin(phase)
    bounce = -math.cos(2*phase)
    kick = (ease((f-9)/2)-ease((f-11)/6)) if attacking else 0
    thrust = (ease((f-4)/5)-ease((f-9)/9)) if attacking else 0
    yaw = -.64-.05*swing-.08*thrust if attacking else -.17*swing if running else 0
    lean = .25+.032*bounce+.105*thrust-.14*kick if moving else .015*swing
    key(body,'rotation_euler',(lean,0,yaw),f)
    key(head,'rotation_euler',(-lean*.77,.09 if attacking else 0,-yaw-.04),f)
    for i,ear in enumerate(ears):
        sweep = -.69+.15*math.sin(2*phase+i*.4)-.21*kick if moving else -.14+.035*swing
        key(ear,'rotation_euler',(sweep,(2*i-1)*(.26+.085*i),0),f)
    if moving:
        for s,(hip,knee,foot) in legs.items():
            t = phase if s==1 else phase+pi
            lift = (1-math.cos(t))*.5
            thigh = -.29+.91*math.sin(t)-.22*lift
            shin = .48+1.08*lift
            toe = .01+.56*lift+.24*math.sin(t)
            key(hip,'rotation_euler',(thigh,0,0),f)
            key(knee,'rotation_euler',(shin,0,0),f)
            key(foot,'rotation_euler',(toe-thigh-shin,0,0),f)
        bpy.context.view_layer.update()
        lowest = min((o.matrix_world @ p.co).z-base.location.z
                     for _,_,foot in legs.values() for o in foot.children for p in o.data.vertices)
        # The map entity owns travel. Return to its origin every two strides.
        advance = (.52*ease((f-1)/8)-.22*ease((f-9)/3)-.30*ease((f-12)/20)) if attacking else 0
        key(base,'location',(0,-advance,-lowest+.002+.065*max(0,bounce)),f)
    inv = body.rotation_euler.to_matrix().inverted()
    if attacking:
        # Keep the two contacts 0.41 apart in spear space, even through recoil.
        pitch = -.15+.04*bounce+.15*thrust+.14*kick
        direction = V((.19-.19*thrust,-1,pitch)).normalized()
        target = inv @ V((-.22,-.366-.074*thrust+.091*kick,.425+.035*bounce+.04*thrust))
        orientation = (inv @ direction).to_track_quat('Z','Y')
        reach(rear,-1,target,orientation,f)
        reach(front,1,target+orientation @ V((0,0,.41)),orientation,f)
    else:
        target = V((-.78,-.392+.132*swing,.445+.064*bounce)) if running else V((-.74,-.435,.349))
        direction = V((-.14,-.38-.12*swing,1)) if running else V((-.11,-.12,1))
        reach(rear,-1,target,(inv @ direction).to_track_quat('Z','Y'),f)
        free = V((.57,-.28-.31*swing,.159+.19*swing+.095*swing**2)) if running else V((.54,-.307,.09))
        reach(front,1,free,V((0,-1,.3)).to_track_quat('Z','Y'),f)
    for i,bolt in enumerate(bolts):
        visible = attacking and 9<=f<=14 and (f-9)%3==i
        key(bolt,'scale',(1,1,1) if visible else (.001,)*3,f)

scene.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out/(stem+'.blend')),compress=True)
bpy.ops.export_scene.gltf(filepath=str(out/(stem+'.glb')),export_animation_mode='ACTIVE_ACTIONS',export_force_sampling=True)

# Reject a separate animation per object, which leaves most viewers playing only one part.
import json
data = (out/(stem+'.glb')).read_bytes()
manifest = json.loads(data[20:20+int.from_bytes(data[12:16], 'little')])
assert len(manifest['animations']) == 1

if '--model-only' in sys.argv:
    sys.exit(0)

scene.render.engine = 'CYCLES'
scene.cycles.samples = 6
scene.cycles.sample_clamp_indirect = 1
scene.cycles.max_bounces = 1
scene.cycles.use_denoising = False
scene.render.use_persistent_data = True
scene.world = bpy.data.worlds.new('Night')
scene.world.color = (.058,.093,.173)
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
floor = material('Slate','202a40')
rod(None,floor,(0,0,-.12),(0,0,0),60,n=40)
for p,power,color in [((-3,-4,5),570,(1,.82,.64)),((2,-2,3),245,(.53,.72,1)),((0,3,4),890,(.32,.66,1))]:
    lamp = node('Studio',p,None,bpy.data.lights.new('Softbox','AREA'))
    lamp.data.energy = power
    lamp.data.color = color
    lamp.data.shape = 'DISK'
    lamp.data.size = 3
    lamp.rotation_euler = (V((0,0,1.3))-V(p)).to_track_quat('-Z','Y').to_euler()
flash = node('Flash',(0,0,1.38),hand,bpy.data.lights.new('Arc','POINT'))
flash.data.color = (.05,.58,1)
for f,power in ([(1,5),(7,8),(9,225),(12,130),(15,5),(33,5)] if attacking else [(1,5)]):
    key(flash.data,'energy',power,f)
cam = scene.camera = node('View',(0,0,0),None,bpy.data.cameras.new('View'))
cam.data.type = 'ORTHO'
delta = V((7,-3.3,1.55)) if attacking else V((7,-1.7,1.05)) if running else V((3,-7,1.28))
cam.location = V((0,-2.14 if attacking else -.21,1.34))+delta
cam.rotation_euler = (-delta).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale = 6.18 if attacking else 3.74
scene.render.resolution_percentage = 100
scene.render.resolution_x = 760
scene.render.resolution_y = 450 if attacking else 660
scene.use_nodes = True
tree = scene.node_tree
glare = tree.nodes.new('CompositorNodeGlare')
glare.glare_type = 'FOG_GLOW'
glare.threshold = 1.65
glare.size = 7
tree.links.new(tree.nodes.get('Render Layers').outputs[0],glare.inputs[0])
tree.links.new(glare.outputs[0],tree.nodes.get('Composite').inputs[0])
if '--portrait' in sys.argv:
    scene.cycles.samples = 48
    scene.render.resolution_percentage = 150
    scene.frame_set(1)
    scene.render.filepath = str(out/'Thundermaster_Detail.png')
    bpy.ops.render.render(write_still=True)
    sys.exit(0)

for f in ([1,10] if '--test' in sys.argv else range(1,scene.frame_end)):
    scene.frame_set(f)
    scene.render.filepath = str(out/f'{stem}_{f:02}.png')
    bpy.ops.render.render(write_still=True)
