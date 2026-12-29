"""Animate the refined eight-legged Kronk. Blender 4.3 -b <refined.blend> -P agent_tools/kronk_motion.py [-- test].
Three 72-frame sequences at 24 fps. The camera follows the real displacement of the body.
"""
from pathlib import Path
from math import sin, cos, radians, pi, sqrt, exp
import bpy
import sys
from mathutils import Vector as V, Matrix as M

sc = bpy.context.scene
out = Path(__file__).resolve().parent/'output/kronk_motion'
out.mkdir(exist_ok=True)
test = 'test' in sys.argv
assert 'Slate chitin' in bpy.data.materials and 'Orbital rim' in bpy.data.materials
T,R = M.Translation,M.Rotation
def around(p,rot):
    return T(p) @ rot @ T(-V(p))


def node(name):
    obj = bpy.data.objects.new(name,None)
    obj.empty_display_size = .15
    obj.rotation_mode = 'QUATERNION'
    sc.collection.objects.link(obj)
    return obj


def key(obj,mat):
    q = mat.to_quaternion()
    q.make_compatible(obj.rotation_quaternion)
    obj.rotation_quaternion = q
    obj.location = mat.translation
    obj.keyframe_insert('location',frame=frame)
    obj.keyframe_insert('rotation_quaternion',frame=frame)


def segment(a,b,c,d):
    assert abs((a-b).length-(c-d).length)<.0001
    return T(c) @ (b-a).rotation_difference(d-c).to_matrix().to_4x4() @ T(-a)


def solve(a,b,c,x,z,pole):
    # Solve the two rigid links analytically. Keep the bend on the original side.
    l,r = (a-b).length,(c-b).length
    dist = (z-x).length
    axis = (z-x)/dist
    along = (l*l-r*r+dist*dist)/(2*dist)
    assert l*l-along*along>=0,(frame,tuple(a),dist,l+r)
    return x+axis*along+(pole-axis*pole.dot(axis)).normalized()*sqrt(l*l-along*along)


floor = next(o for o in sc.objects if o.type=='MESH' and o.active_material.name=='Slate')
body = {o for o in sc.objects if o.type in ('MESH','CURVE') and o!=floor}
# Locate the authored Bezier joints by their shared endpoints, not Blender's numeric suffixes.
curves = [o for o in body if o.type=='CURVE' and o.location.length<.001 and o.active_material.name=='Slate chitin']
def ends(o):
    pts = o.data.splines[0].bezier_points
    return pts[0].co.copy(),pts[-1].co.copy()


def chain(start,count):
    items = []
    for j in range(count):
        obj, = [o for o in curves if (ends(o)[0]-start).length<.001]
        items.append(obj)
        start = ends(obj)[1]
    return items


def bind(ctrl,objects):
    for o in objects:
        body.remove(o)
        o.parent = ctrl


def near(p,d):
    return [o for o in body if o.type=='MESH' and (o.location-p).length<d]


chest,head,base,weapon = [node(n) for n in ('Thorax','Head','Abdomen','Rifle and pincers')]
legs,arms = [],[]
for side in (-1,1):
    starts = sorted([ends(o)[0] for o in curves if abs(ends(o)[0].z-2.34)<.001 and ends(o)[0].x*side>0],key=lambda p:p.y)
    assert len(starts)==4
    for j,hip in enumerate(starts):
        thigh,shin,toe = chain(hip,3)
        knee,ankle,tip = [ends(o)[1] for o in (thigh,shin,toe)]
        ctrls = [node('Leg %s %d %s'%(side,j,k)) for k in ('thigh','shin','toe')]
        bind(base,near(hip,.01))
        bind(ctrls[0],[thigh])
        pads = near(knee,.59)
        assert len(pads)==5,len(pads)
        bind(ctrls[1],[shin,*pads])
        bind(ctrls[2],[toe,*near(ankle,.01)])
        legs.append((side,j,ctrls,hip,knee,ankle,tip))
    shoulder = V((1.73*side,.02,4.55))
    upper,lower = chain(shoulder,2)
    elbow,wrist = ends(upper)[1],ends(lower)[1]
    u,v = node('Upper arm '+str(side)),node('Forearm '+str(side))
    bind(u,[upper,*near(elbow,.01)])
    bind(v,[lower])
    bind(weapon,near(wrist,.01))
    arms.append((u,v,shoulder,elbow,wrist))

gun = next(o for o in body if o.active_material.name=='M16')
muzzle = gun.matrix_world @ V((0,-3.47,.273))
grip = gun.location.copy()
bind(weapon,[o for o in body if o.location.y < -2.35 or (o.type=='MESH' and o.active_material.name=='Joint' and o.location.y < -1.78)])
assert len(weapon.children)==11
bind(base,[o for o in body if o.type=='MESH' and 2.25<o.location.z<3.1])
bind(head,[o for o in body if (o.location-V((0,-.22,6.65))).length<.01 or o.location.z>6.05 and o.location.y<0])
bind(chest,list(body))
print('RESULT rig',len(legs),len(arms),len(weapon.children),tuple(muzzle))

# A luminous gas plume at the muzzle, with a short warm light spill.
def glow(name,color,power):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    e = tree.nodes.new('ShaderNodeEmission')
    e.inputs[0].default_value = (*color,1)
    e.inputs[1].default_value = power
    tree.links.new(e.outputs[0],tree.nodes.get('Material Output').inputs[0])
    return mat


blast = node('Muzzle flash')
orange = glow('Flash edge',(1,.23,.024),5)
white = glow('Flash core',(1,.8,.39),12)
for i in range(7):
    length = (1.25,.78,.63,.88,.62,.65,.74)[i]
    bpy.ops.mesh.primitive_cone_add(vertices=9,radius1=.135 if i else .195,radius2=.009,depth=length)
    ray = bpy.context.object
    ray.parent = blast
    vec = V((1,0,0)) if not i else V((1,.53*sin(i*pi/3),.53*cos(i*pi/3))).normalized()
    ray.location = vec*(length*.5)
    ray.rotation_euler = vec.to_track_quat('Z','Y').to_euler()
    ray.data.materials.append(orange if i else white)
bpy.ops.object.light_add(type='POINT')
flare = bpy.context.object
flare.data.color = (1,.48,.12)
flare.data.shadow_soft_size = .45
lights = [(o,o.location.copy()) for o in sc.objects if o.type=='LIGHT' and o!=flare]
# Stationary ground texture makes foot contacts visible in the tracking shot.
t = floor.active_material.node_tree
coord = t.nodes.new('ShaderNodeTexCoord')
noise = t.nodes.new('ShaderNodeTexNoise')
noise.inputs['Scale'].default_value = 1.6
noise.inputs['Detail'].default_value = 5
t.links.new(coord.outputs['Object'],noise.inputs[0])
ramp = t.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color = (.055,.078,.073,1)
ramp.color_ramp.elements[1].color = (.31,.335,.29,1)
t.links.new(noise.outputs[0],ramp.inputs[0])
t.links.new(ramp.outputs[0],t.nodes.get('Principled BSDF').inputs['Base Color'])
sc.render.fps = 24
sc.frame_start,sc.frame_end = 1,216
cam = sc.camera
cam.data.ortho_scale = 13.45
sc.render.resolution_x,sc.render.resolution_y = 840,720
sc.render.resolution_percentage = 50 if test else 100
sc.cycles.samples = 2 if test else 5
sc.cycles.max_bounces = 2
sc.cycles.use_adaptive_sampling = False
sc.cycles.use_animated_seed = False
sc.cycles.use_denoising = False
sc.render.use_persistent_data = True
for idx,(name,period,az,el) in enumerate([('Walk',24,-39,18),('Attack',18,-47,21),('Defend',36,-69,12)]):
    sc.timeline_markers.new(name,frame=idx*72+1)
    planted = idx==2
    for i in range(72):
        frame = idx*72+1+i
        phase = i/period
        t = phase*2*pi
        fire = idx and i%36 in (6,9,12,24,27)
        elapsed = min((i-shot)%36 for shot in (6,9,12,24,27)) if idx else 20
        recoil = exp(-elapsed*1.1)
        duty = .60
        distance = 0 if planted else 1.72*phase
        root = V((0,-distance,0))
        bounce = .024*sin(t) if planted else -.072*cos(2*t)
        sway = .018*sin(t) if planted else .064*sin(t)
        crouch = (.04,.16,.34)[idx]
        low = T(root+V((sway,0,bounce-crouch))) @ R(.022*sin(t),4,'Z')
        key(base,low)
        for side,j,ctrls,h,k,a,tip in legs:
            f = (phase+.5*((j+(side>0))%2)+.038*j)%1
            q = max(0,(f-duty)/(1-duty))
            lift = sin(pi*q)**2
            dy = 1.72*(f-duty/2-(q-sin(2*pi*q)/(2*pi)))
            delta = V((0,0,0)) if planted else V((side*.15*lift,dy,.56*lift))
            foot = T(root+delta) @ around(tip,R(.19*lift,4,'X'))
            x,z = low@h,foot@a
            y = solve(h,k,a,x,z,k-(h+a)*.5)
            key(ctrls[0],segment(h,k,x,y))
            key(ctrls[1],segment(k,a,y,z))
            key(ctrls[2],foot)
            if planted or q==0:
                assert abs((foot@tip).z-tip.z)<.0001

        yaw = radians(-84 if idx else 0)+(.01 if idx else .052)*sin(t)
        top = T(root+V((sway,.055*recoil,bounce-crouch))) @ R(yaw,4,'Z')
        key(chest,top)
        look = T(root+V((sway,-.13 if idx else 0,.72*bounce-crouch))) @ R(-.26 if idx else .03*sin(t),4,'Z')
        key(head,look @ around((0,0,6.65),R(.026*cos(2*t)+.021*recoil,4,'X')))
        if idx:
            anchor = V((-2.64,.72+.18*recoil,4.52+.04*sin(t)))
            aim = R(-.105,4,'Z') @ R(-.15-.073*recoil+.012*sin(t),4,'Y')
            local = R(-radians(-84),4,'Z') @ T(anchor) @ R(radians(-84),4,'Z') @ aim @ T(-grip)
        else:
            local = T((0,.042*cos(t),.063*sin(2*t))) @ around(grip,R(.035*cos(t),4,'Y'))
        held = top @ local
        key(weapon,held)
        for u,v,h,k,a in arms:
            x,z = top@h,held@a
            y = solve(h,k,a,x,z,top.to_3x3()@(k-(h+a)*.5))
            key(u,segment(h,k,x,y))
            key(v,segment(k,a,y,z))
        point = held@muzzle
        key(blast,T(point) @ R(yaw-.105,4,'Z') @ R(-.073*recoil,4,'Y'))
        blast.scale = ((1+.12*sin(i)) if fire else 0,)*3
        blast.keyframe_insert('scale',frame=frame)
        flare.location = point+V((0,-.3,0))
        flare.keyframe_insert('location',frame=frame)
        flare.data.energy = 245 if fire else 0
        flare.data.keyframe_insert('energy',frame=frame)
        for lamp,pos in lights:
            lamp.location = pos+root
            lamp.keyframe_insert('location',frame=frame)
        angle,elev = radians(az),radians(el)
        vec = V((sin(angle)*cos(elev),-cos(angle)*cos(elev),sin(elev)))
        cam.location = root+V((-.38 if idx else 0,-.48 if idx else 0,4.02))+vec*32
        cam.rotation_euler = (-vec).to_track_quat('-Z','Y').to_euler()
        for prop in ('location','rotation_euler'):
            cam.keyframe_insert(prop,frame=frame)
    print('RESULT',name,'checked 72 frames')

sc.frame_set(1)
sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = str(out/'f_')
sc.render.use_file_extension = True
if test:
    for frame in (1,9,74,79,145,151):
        sc.frame_set(frame)
        sc.render.filepath = str(out/f'test{frame}.png')
        bpy.ops.render.render(write_still=True)
else:
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Kronk_Motion.blend'))
    bpy.ops.render.render(animation=True)

