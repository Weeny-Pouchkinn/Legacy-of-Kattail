"""Kronk infantry design study. Blender 4.3 -b -P agent_tools/kronk_infantry.py [-- biped quick].
Uses the project's io_pdx_mesh extension. Use -- biped for the two-legged variant in output/kronk_biped.
"""
from pathlib import Path
from math import sin, cos, pi, radians
import sys
import bpy
from mathutils import Vector as V, Matrix as M
from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as io

root = Path(__file__).resolve().parents[1]
units = root / 'gfx/models/units'
out = root / 'agent_tools/output/kronk'
biped = 'biped' in sys.argv
if biped:
    out = out.with_name('kronk_biped')
out.mkdir(exist_ok=True, parents=True)
quick = 'quick' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
link = sc.collection.objects.link


def rgb(code):
    return [((int(code[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4)] + [1]


def paint(name, code, rough=.42, colors=None, freq=3):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    bs = t.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = rgb(code)
    bs.inputs['Roughness'].default_value = rough
    if isinstance(colors, Path):
        tex = t.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(str(colors))
        t.links.new(tex.outputs[0], bs.inputs[0])
    elif colors:
        coord = t.nodes.new('ShaderNodeTexCoord')
        noise = t.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = freq
        noise.inputs['Detail'].default_value = 3
        t.links.new(coord.outputs['Object'],noise.inputs[0])
        ramp = t.nodes.new('ShaderNodeValToRGB')
        r = ramp.color_ramp
        r.elements.remove(r.elements[1])
        r.elements[0].color = rgb(code)
        for k,c in colors:
            r.elements.new(k).color = rgb(c)
        if name == 'Woodland':
            r.interpolation = 'CONSTANT'
        t.links.new(noise.outputs[0],ramp.inputs[0])
        t.links.new(ramp.outputs[0],bs.inputs[0])
        bump = t.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = .18
        bump.inputs['Distance'].default_value = .042
        t.links.new(noise.outputs[0],bump.inputs['Height'])
        t.links.new(bump.outputs[0],bs.inputs['Normal'])
    return m


shell = paint('Indigo chitin','101221',.31,[(.52,'30354d'),(.86,'666480')],5)
ridge = paint('Scute edge','484e68',.32)
pearl = paint('Nacre','76564d',.34,[(.44,'927e72'),(.7,'d8c6a9')],6)
arm = paint('Manipulators','987669',.39,[(.5,'dbc4ae'),(.8,'fff0d4')],5)
red = paint('Gular membrane','411628',.4,[(.5,'783429'),(.8,'a0533d')],7)
dark = paint('Joint','1b1622')
eye = paint('Eye','08051a',.12)
camo = paint('Woodland','43382a',.78,[(.39,'3c462e'),(.48,'505a38'),(.55,'676c47'),(.61,'584631')],1.65)
web = paint('Olive webbing','716d48',.75)
trim = paint('Binding','292e22',.68)
brass = paint('Oxidised brass','bd9860',.32)
steel = paint('Gunmetal','303436',.36)
rifle_mat = paint('M16','212121',.58,units/'weapons/lok_m16_diff.dds')
io.import_meshfile(str(units/'weapons/lok_m16.mesh'),join_materials=False)
gun = next(o for o in sc.objects if o.type=='MESH' and len(o.data.polygons)>20)
gun.data.materials.clear()
gun.data.materials.append(rifle_mat)
gun.parent = None
gun.matrix_world = M.Translation((-.91,-2.14,3.55)) @ M.Rotation(.23,4,'Y') @ M.Rotation(pi/2,4,'Z') @ M.Scale(1.16,4)
for o in list(sc.objects):
    if o != gun:
        bpy.data.objects.remove(o,do_unlink=True)


def finish(o,m):
    o.name = m.name
    o.data.materials.append(m)
    for f in o.data.polygons:
        f.use_smooth = True
    return o


def oval(p,size,m,rot=(0,0,0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,location=p)
    o = finish(bpy.context.object,m)
    o.scale = size
    o.rotation_euler = rot
    return o


def box(p,size,m,b=.055,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p)
    o = finish(bpy.context.object,m)
    o.data.transform(M.Diagonal((*size,1)))
    o.rotation_euler = rot
    bevel = o.modifiers.new('Bound edge','BEVEL')
    bevel.width,bevel.segments = b,3
    o.modifiers.new('Normals','WEIGHTED_NORMAL')
    return o


def tube(m,*knots):
    c = bpy.data.curves.new(m.name,'CURVE')
    c.use_fill_caps = biped
    c.dimensions,c.bevel_depth,c.bevel_resolution = '3D',1,4
    s = c.splines.new('BEZIER')
    s.bezier_points.add(len(knots)-1)
    for v,(x,y,z,r) in zip(s.bezier_points,knots):
        v.co,v.radius = (x,y,z),r
        v.handle_left_type = v.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(m.name,c)
    link(o)
    c.materials.append(m)
    return o


def plate(m,sections):
    # Transverse rings from the central axis out to each pointed cheek.
    n = 28
    verts = [(x,y+w*cos(i*2*pi/n),z+h*sin(i*2*pi/n)) for x,y,z,w,h in sections for i in range(n)]
    faces = [(a+i,a+(i+1)%n,a+n+(i+1)%n,a+n+i) for a in range(0,len(verts)-n,n) for i in range(n)]
    faces += [tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))]
    mesh = bpy.data.meshes.new(m.name)
    mesh.from_pydata(verts,[],faces)
    o = bpy.data.objects.new(m.name,mesh)
    link(o)
    finish(o,m)
    o.modifiers.new('Carapace','SUBSURF').levels = 2


def walking_leg(s):
    # Central hips. One foot forward with a short rear spur for balance.
    step = s*.34
    oval((s*.65,0,2.52),(.53,.59,.56),dark)
    tube(shell,(s*.64,0,2.57,.43),(s*.88,-.09+step,2.16,.47),
         (s*1.04,-.29+step,1.56,.36))
    oval((s*1.04,-.29+step,1.56),(.38,.4,.41),dark)
    oval((s*1.04,-.55+step,1.58),(.39,.24,.46),trim)
    oval((s*1.04,-.62+step,1.6),(.36,.22,.41),camo)
    for j in range(2):
        box((s*1.04,-.843+step,1.54+j*.13),(.36,.04,.05),web,.018)
    tube(shell,(s*1.04,-.26+step,1.53,.32),(s*1.16,.03+step,1.04,.39),
         (s*1.23,.09+step,.48,.31),(s*1.26,-.1+step,.29,.26))
    oval((s*1.24,-.1+step,.29),(.38,.6,.288),shell)
    for toe in (-1,1):
        tube(shell,(s*1.25+toe*.145,-.31+step,.28,.207),
             (s*1.26+toe*.18,-.65+step,.214,.19),
             (s*1.3+toe*.25,-.98+step,.057,.036))
    tube(shell,(s*1.23,.17+step,.36,.19),(s*1.24,.6+step,.06,.053))


# Thorax and articulated abdominal plates
oval((0,.13,3.96),(1.73,1.22,2.13),shell)
oval((0,.15,4.52),(1.88,1.3,1.44),camo)
for j in range(3):
    oval((0,.06,2.31+j*.36),(1.19+j*.12,.97+j*.09,.53),shell)
oval((0,-.04,3.28),(1.69,1.29,.43),trim)
oval((0,-.04,3.32),(1.72,1.31,.29),web)
box((0,-1.34,3.32),(.65,.14,.42),steel)
box((0,-1.42,3.32),(.42,.05,.22),brass)
# Radio pack with top flap, retaining straps and aerial
box((0,1.31,4.41),(2.14,1.03,2.25),camo,.23)
box((0,1.73,4.99),(2.21,.38,.72),web,.12)
box((0,1.9,4.19),(1.46,.27,.68),trim)
for j in range(5):
    box((0,2.05,4+j*.095),(.97,.05,.037),steel,.01)
tube(steel,(.79,1.52,5.42,.09),(.81,1.55,5.87,.06),(.9,1.81,7.23,.019))
oval((0,-.55,5.92),(1.47,.93,1.24),red)
for j in range(6):
    oval((0,-1.29,5.39+j*.18),(.43+j*.076,.23,.157),red)
for s in (-1,1):
    if biped:
        walking_leg(s)
    else:
        # Two pairs of load-bearing crab legs
        for d in (-1,1):
            a,b = (2.24,1.56) if d<0 else (2.03,1.91)
            oval((s*1.14,d*.65,2.48),(.56,.59,.56),dark)
            tube(shell,(s*.97,d*.51,2.37,.38),(s*1.64,d*.94,2.61,.53),(s*a,d*b,2.96,.35))
            oval((s*a,d*b,2.94),(.48,.47,.47),ridge)
            tube(shell,(s*a,d*b,3.03,.39),(s*(a+.28),d*(b+.19),2.21,.45),(s*(a+.54),d*(b+.42),1.04,.24))
            oval((s*(a+.54),d*(b+.42),1.04),(.24,.25,.24),dark)
            tube(shell,(s*(a+.54),d*(b+.42),1.08,.24),(s*(a+.55),d*(b+.55),.57,.18),(s*(a+.34),d*(b+.82),.02,.024))
            oval((s*(a+.16),d*(b+.29),2.79),(.47,.33,.62),trim,(0,-s*.29,0))
            oval((s*(a+.18),d*(b+.38),2.82),(.44,.33,.55),camo,(0,-s*.29,0))
            for j in range(2):
                box((s*(a+.19),d*(b+.708),2.79+j*.13),(.44,.047,.06),web,.018)
    # Shoulder mantle
    oval((s*1.42,.02,5.49),(.99,1.24,.61),shell,(0,s*.32,0))
    oval((s*1.49,.04,5.58),(.97,1.19,.6),camo,(0,s*.35,0))
    tube(trim,(s*.03,-1.32,4.74,.19),(s*.91,-1.24,5.13,.22),(s*1.8,-1.01,5.64,.21),(s*2.35,-.28,5.46,.13))
    tube(web,(s*.03,-1.43,4.78,.125),(s*.91,-1.36,5.16,.14),(s*1.8,-1.13,5.68,.14),(s*2.35,-.35,5.52,.083))
    box((s*1.08,-1.46,5.27),(.38,.13,.32),steel,.033,(0,-s*.53,0))
    box((s*1.08,-1.54,5.27),(.25,.05,.16),web,.02,(0,-s*.53,0))
    box((s*.78,1.87,4.47),(.19,.16,1.96),trim)
    box((s*.78,1.99,4.73),(.27,.1,.31),brass)
    for angle in (.48,.91,1.34,1.77,2.2):
        for r,z,w,h,m in [(1.74,3.44,.42,.81,camo),(1.92,3.62,.21,.38,web),(2.04,3.49,.06,.12,brass)]:
            box((s*r*sin(angle),-.81*r*cos(angle),z),(.53 if m!=brass else .12,w,h),m,.055,(0,0,s*angle))
    for x,z in [(1.48,4.88),(.7,4.39)]:
        oval((s*x,-1.12,z),(.446,.344,.41),trim)
        oval((s*x,-1.24,z),(.395,.326,.355),pearl)
        oval((s*x,-1.35,z),(.347,.27,.32),dark)
box((0,-1.49,4.77),(.47,.15,.46),trim)
for j in range(2):
    tube(brass,(-.16,-1.58,4.76+.14*j,.034),(0,-1.58,4.66+.14*j,.034),(.16,-1.58,4.76+.14*j,.034))

base = set(sc.objects)
# Four tapered arms curling under the receiver, grip, fore-end and magazine
tube(arm,(-1.48,-1.37,4.9,.314),(-1.81,-1.79,4.16,.282),(-1.71,-2.23,3.63,.24),(-1.02,-2.28,3.48,.168),(-.86,-2.14,3.43,.107),(-.95,-1.98,3.48,.045))
tube(arm,(1.48,-1.37,4.9,.314),(1.98,-1.63,4.19,.275),(1.79,-1.78,3.15,.222),(1.22,-2.1,3.00,.169),(1.15,-2.31,3.31,.1),(1.22,-2.21,3.48,.025))
tube(arm,(-.7,-1.4,4.41,.275),(-.49,-1.69,3.84,.215),(-.71,-1.76,3.06,.166),(-.36,-2.08,2.69,.116),(-.13,-2.29,2.86,.038))
tube(arm,(.7,-1.4,4.41,.275),(.48,-1.7,3.68,.213),(.53,-1.94,3.12,.148),(.46,-2.32,3.22,.11),(.55,-2.33,3.48,.04))
rifle_parts = (set(sc.objects)-base) | {gun}


def pincer(s,pose):
    # The arm folds from behind the mantle. Each claw has a fixed hook
    # and a shorter opposing digit hinged on the inside of the palm.
    carrying = pose == 'Carry'
    raised = pose == 'Raised'
    x,y,z = (3.45,-2.62,4.91) if carrying else (3.22,-.31,4.18)
    if raised:
        x,y,z = 3.57,-.55,4.52
    oval((s*1.68,.37,4.42),(.48,.54,.5),dark)
    elbow = (s*2.52,-.72,4.19) if carrying else (s*2.49,.49,3.59)
    tube(shell,(s*1.52,.41,4.51,.39),(s*2.04,.35 if not carrying else -.14,4.16,.39),(*elbow,.31))
    oval(elbow,(.365,.355,.36),red)
    tube(shell,(*elbow,.31),(s*(x-.3),(elbow[1]+y)/2,z-.18,.41),(s*x,y,z,.39))
    oval((s*x,y,z),(.445,.445,.445),shell)
    start = set(sc.objects)
    # Local -Z follows the length of the claw. Rotate the entire palm
    # around its wrist for the open display pose.
    tube(shell,(0,0,.13,.34),(.13,0,-.52,.655),(.26,0,-1.23,.79),
         (.46,0,-1.91,.585),(.63,0,-2.52,.356),
         (.53,0,-3.04,.232),(.18,0,-3.47,.125),(-.21,0,-3.61,.012))
    oval((0,0,.13),(.341,.341,.341),shell)
    tube(ridge,(.57,-.31,-.42,.022),(.88,-.39,-1.17,.064),
         (.94,-.32,-1.9,.05),(.913,-.14,-2.48,.013))
    oval((-.27,0,-1.53),(.418,.48,.43),dark)
    spread = -.095 if carrying else .39
    tube(shell,(-.29,0,-1.54,.37),(-.54-spread*.45,0,-2.05,.306),
         (-.49-spread,0,-2.59,.208),(-.25-spread,0,-3.01,.115),
         (.015-spread,0,-3.22,.013))
    for j in range(3):
        tube(ridge,(.34,0,-2.42-.21*j,.101),(.164-.037*j,0,-2.47-.21*j,.009))
    turn = M.Rotation(0 if carrying else (-.48 if raised else -.33),4,'X')
    if raised:
        turn = M.Rotation(-2.87,4,'X') @ M.Rotation(-.24 if s<0 else -.33,4,'Y')
    mirror = M.Diagonal((s,1,1,1))
    for obj in set(sc.objects)-start:
        obj.matrix_world = M.Translation((s*x,y,z)) @ mirror @ turn @ obj.matrix_basis @ mirror
        if s < 0:
            obj.data.transform(mirror)
            if obj.type=='MESH':
                obj.data.flip_normals()


def equipment_case():
    # The two handles run fore-aft through the jaws.
    y = -2.62
    box((0,y,1.65),(4.79,1.83,1.49),trim,.14)
    box((0,y,2.36),(4.9,1.91,.27),web,.07)
    box((0,y,1.03),(4.9,1.91,.22),steel,.05)
    for s in (-1,1):
        for d in (-1,1):
            box((s*2.88,y+d*.69,2.12),(1.2,.17,.19),steel)
        box((s*3.45,y,2.12),(.23,1.56,.23),steel,.09)
        for x in (1.29,2.16):
            box((s*x,y,1.73),(.22,1.98,1.63),web,.045)
            box((s*x,y-.999,2.1),(.29,.12,.43),steel)
            box((s*x,y-1.07,2.1),(.15,.06,.18),brass)
    for j in range(3):
        box((0,y-.93,1.44+.19*j),(1.54,.06,.08),web,.025)
    box((0,y,2.52),(1.6,.89,.12),steel)
    for x in range(5):
        for j in range(2):
            box(((x-2)*.26,y-.16+.32*j,2.6),(.2,.21,.062),brass if x==0 else web,.015)


def fine_arms(carry):
    for s in (-1,1):
        tube(arm,(s*1.48,-1.37,4.9,.315),(s*1.7,-1.86,4.12,.26),
             (s*1.41,-2.28,3.34,.19),(s*.97,-2.6,3.08,.121),
             (s*.79,-2.82,3.31,.064),(s*.86,-2.83,3.49,.015))
        if carry:
            tube(arm,(s*.7,-1.4,4.41,.267),(s*.58,-1.83,3.86,.213),
                 (s*.29,-2.05,3.44,.151),(s*.39,-2.49,3.04,.1),
                 (s*.52,-2.78,2.64,.04))
        else:
            tube(arm,(s*.7,-1.4,4.41,.267),(s*.45,-1.9,3.74,.202),
                 (s*.38,-2.02,3.08,.155),(s*.65,-2.12,2.57,.092),
                 (s*.53,-2.27,2.33,.038),(s*.39,-2.3,2.37,.012))


def group(name,objects):
    col = bpy.data.collections.new(name)
    sc.collection.children.link(col)
    for obj in objects:
        col.objects.link(obj)
        sc.collection.objects.unlink(obj)
    return col


def select_pose(name):
    for col in poses:
        col.hide_render = col.hide_viewport = col.name != name


if biped:
    poses = []
    for pose in ('Infantry','Raised','Carry'):
        start = set(sc.objects)
        for side in (-1,1):
            pincer(side,pose)
        if pose == 'Carry':
            equipment_case()
        if pose != 'Infantry':
            fine_arms(pose=='Carry')
        poses.append(group(pose,(set(sc.objects)-start) | (rifle_parts if pose=='Infantry' else set())))
    select_pose('Infantry')

# Tilt the face towards the elevated strategy camera.
before = set(sc.objects)
oval((0,.05,.06),(1.85,1.31,1.04),shell)
oval((0,-.96,.29),(.77,.57,.61),pearl)
for s in (-1,1):
    def cheek(m,*sections):
        plate(m,[(s*x,y,z,w,h) for x,y,z,w,h in (sections if s>0 else sections[::-1])])
    cheek(shell,(.12,-.06,0,1.1,.89),(.88,-.17,.03,1.33,1.05),(1.47,-.15,.07,1.03,.82),(1.98,-.21,.1,.76,.44),(2.6,-.38,.13,.34,.19),(3,-.56,.19,.01,.01))
    cheek(pearl,(.12,-1.03,.38,.28,.24),(.22,-1.14,.06,.47,.86),(.52,-1.09,-.085,.58,1.02),(1.07,-.94,-.04,.55,.81),(1.54,-.8,.14,.27,.33),(1.97,-.71,.19,.012,.02))
    tube(ridge,(s*.98,-.36,.63,.24),(s*1.13,.37,.96,.22),(s*1.29,1.12,1.16,.018))
    tube(shell,(s*.82,-1.46,-.25,.126),(s*.9,-1.53,.03,.127),(s*.93,-1.5,.36,.15))
    oval((s*.93,-1.58,.36),(.142,.147,.207),eye)
    oval((s*.89,-1.716,.433),(.034,.023,.043),arm)
    tube(pearl,(s*.27,-1.52,-.65,.084),(s*.235,-1.63,.19,.077),(s*.15,-1.62,.35,.066),(0,-1.6,.41,.057))
    oval((s*.43,-1.59,.48),(.071,.064,.073),shell)
    tube(pearl,(s*.43,-1.58,.48,.058),(s*.47,-1.61,.86,.046),(s*.67,-1.6,1.74,.026),(s*.79,-1.74,2.29,.009))
    tube(shell,(s*.52,-1.61,1.18,.039),(s*.67,-1.6,1.74,.028),(s*.79,-1.74,2.29,.011))
for i in range(10):
    oval((0,-1.42,-.96+.132*i),(.235,.14,.137),red)
for obj in set(sc.objects)-before:
    obj.matrix_world = M.Translation((0,-.22,6.65)) @ M.Rotation(-.31,4,'X') @ obj.matrix_basis

sc.world = bpy.data.worlds.new('Studio')
sc.world.color = (.35,.39,.45)
bpy.ops.mesh.primitive_plane_add(size=2000)
floor = finish(bpy.context.object,paint('Slate','828d91',.94))
for pos,power,tint,size in [((-6,-9,14),2100,(1,.86,.71),6),((6,-6,9),1050,(.72,.84,1),5),((2,6,12),2600,(.8,.91,1),5)]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    light = bpy.context.object
    light.data.energy,light.data.color,light.data.size = power,tint,size
    light.rotation_euler = (V((0,0,4))-light.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
cam = sc.camera = bpy.context.object
cam.data.type = 'ORTHO'
sc.render.engine = 'CYCLES'
sc.cycles.samples = 3 if quick else (24 if biped else 48)
sc.cycles.use_denoising = False
sc.cycles.max_bounces = 3
sc.cycles.sample_clamp_indirect = 2
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.resolution_percentage = 45 if quick else 100


def shot(name,a,e,width=10.4,z=4.46,w=1000,h=1024):
    a,e = radians(a),radians(e)
    vec = V((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))
    cam.location = V((0,-.15,z))+vec*32
    cam.rotation_euler = (-vec).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale = width
    sc.render.resolution_x,sc.render.resolution_y = w,h
    sc.render.filepath = str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)


if biped:
    select_pose('Raised')
    shot('raised',-8,9,13.1,4.46,1310,1040)
    select_pose('Carry')
    shot('carry',22,19,12,4.43,1200,1060)
    select_pose('Infantry')
shot('three',19 if biped else 24,12)
shot('front',0,4)
shot('map',26,48,10.6,4)
shot('back',205,14)
shot('side',90,8)
if not biped:
    shot('face',-16,16,7.8,6.47,1080,900)

if not quick:
    sc.render.filepath = '//three.png'
    cam.location = (12,-29,11)
    cam.rotation_euler = (V((0,0,4.4))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale = 11
    sc.render.resolution_x = sc.render.resolution_y = 1080
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    for img in bpy.data.images:
        if img.name.startswith('lok_m16_diff.dds'):
            img.pack()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/('Kronk_Biped.blend' if biped else 'Kronk.blend')))


def companion(folder,mesh,clip,x,images,scale):
    old = set(sc.objects)
    io.import_meshfile(str(folder/(mesh+'.mesh')),join_materials=False)
    new = [o for o in sc.objects if o not in old]
    rig = next(o for o in new if o.type=='ARMATURE')
    io.import_animfile(str(clip))
    sc.frame_set(1)
    graph = bpy.context.evaluated_depsgraph_get()
    shift = M.Translation((x,0,0))
    for obj,img in zip([o for o in new if o.type=='MESH' and len(o.data.polygons)>20], images):
        data = bpy.data.meshes.new_from_object(obj.evaluated_get(graph),depsgraph=graph)
        data.materials.clear()
        mat = paint(img,'232323',.55,folder/(img+'.dds') if img else None)
        if 'glass' in img:
            mat.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value = .14
        data.materials.append(mat)
        body = bpy.data.objects.new(mesh,data)
        link(body)
        body.matrix_world = shift @ obj.matrix_world
    rifle = gun.copy()
    link(rifle)
    rifle.matrix_world = shift @ rig.matrix_world @ rig.pose.bones['Right_Hand_node'].matrix @ M.Scale(scale,4)
    for o in new:
        bpy.data.objects.remove(o,do_unlink=True)


game = Path('C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV/gfx/models/units')
if not biped:
    companion(units/'infantry_katzen','lok_katzen_infantry',game/'GER_infantry_idle_mg.anim',-6.3,['lok_katzen_infantry_diffuse'],1)
    puff = units/'infantry_puffian'
    companion(puff,'lok_infantry_puffian',puff/'lok_infantry_puffian_idle.anim',6.3,['lok_puffian_infantry_diffuse','','lok_puffian_grenade','lok_puffian_glass'],.72)
    shot('lineup',0,10,19.8,4.4,1980,1040)
