"""Kronk infantry design study. Blender 4.3 -b -P agent_tools/kronk_infantry.py [-- biped quick].
Uses the project's io_pdx_mesh extension. Use -- biped for the two-legged variant in output/kronk_biped.
Use -- claws for eight legs or -- claws biped for two, both with the M16 in the pincers.
Use -- claws crown for the short, patterned head on eight legs.
Use -- claws portrait for the darker graphite shell on the refined eight-legged model.
Append refined to either claws command for muted chitin and detailed facial plates.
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
claws = 'claws' in sys.argv
if claws:
    out = out.with_name('kronk_claws_biped' if biped else 'kronk_claws_eight')
crown = claws and not biped and 'crown' in sys.argv
portrait = claws and not biped and not crown and 'portrait' in sys.argv
refined = portrait or crown or (claws and 'refined' in sys.argv)
if refined:
    out = out.with_name(out.name + ('_portrait' if portrait else '_crown' if crown else '_refined'))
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


if portrait:
    shell = paint('Graphite chitin','101016',.33,[(.52,'21202a'),(.86,'393741')],5)
    ridge = paint('Scute edge','3c3942',.34)
    for chitin in (shell,ridge):
        chitin.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value = .27
elif refined:
    shell = paint('Slate chitin','15161f',.36,[(.52,'353745'),(.86,'686779')],5)
    ridge = paint('Scute edge','4d505e',.36)
else:
    shell = paint('Indigo chitin','101221',.31,[(.52,'30354d'),(.86,'666480')],5)
    ridge = paint('Scute edge','484e68',.32)
if portrait:
    pearl = paint('Nacre','554a4b',.33,[(.44,'817470'),(.7,'bdb0a1')],6)
else:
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
    c.use_fill_caps = biped or claws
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


def crab_legs(s):
    # Fan four distinct hip sockets down each flank. The middle two
    # legs reach farther sideways, the outer pairs reach fore and aft.
    for j,(x,y,z,dx,dy) in enumerate(((1.97,-1.84,2.38,.55,-1.02),
                                     (2.76,-.71,2.71,1.14,-.46),
                                     (2.81,.78,2.84,1.17,.48),
                                     (2.08,2.02,2.65,.69,1.1))):
        hip = (s*(1.12 if j in (1,2) else .83),y*.42,2.34)
        knee = (s*x,y,z)
        ankle = (s*(x+.81*dx),y+.81*dy,.89)
        oval(hip,(.41,.4,.41),dark)
        tube(shell,(*hip,.276),((hip[0]+s*x)/2,(hip[1]+y)/2,z-.24,.377),(*knee,.27))
        oval(knee,(.367,.37,.37),ridge)
        tube(shell,(*knee,.319),(s*(x+.43*dx),y+.43*dy,z*.72,.348),(*ankle,.178))
        oval(ankle,(.195,.191,.19),dark)
        tube(shell,(*ankle,.19),(s*(x+dx),y+dy,.45,.137),
             (s*(x+.94*dx),y+1.09*dy,.018,.017))
        # Vary the facing of each guard to follow its shin.
        angle = s*(.48,1.19,1.95,2.59)[j]
        for r,m in ((.21,trim),(.285,camo)):
            oval((s*(x+r*sin(abs(angle))),y-r*cos(angle),z-.137),
                 (.369,.235,.453) if m==trim else (.34,.2,.409),m,(-.36,0,angle))
        for h in (-.06,.06):
            box((s*(x+.478*sin(abs(angle))),y-.478*cos(angle),z-.135+h),
                (.31,.04,.043),web,.014,(-.36,0,angle))


def rifle_grip():
    # Build both jaw pairs in rifle coordinates. X runs towards the muzzle.
    frame = M.Translation((-1.03,-2.61,3.98)) @ M.Rotation(.15,4,'Y')
    gun.matrix_world = frame @ M.Rotation(pi/2,4,'Z') @ M.Scale(1.28,4)
    for s in (-1,1):
        rear = s < 0
        # Rear jaw closes on the pistol grip, forward jaw on the handguard.
        center = (.04,0,-.196) if rear else (2.26,0,.343)
        target = frame @ M.Translation(center)
        wrist = target @ V((s*1.52,1.49,-.27))
        elbow = (s*2.39,-.27,3.91)
        oval((s*1.79,.02,4.52),(.425,.45,.46),dark)
        tube(shell,(s*1.73,.02,4.55,.37),(s*2.15,.04,4.27,.41),(*elbow,.308))
        oval(elbow,(.339,.344,.337),red)
        tube(shell,(*elbow,.29),(s*2.48,-.68,3.68,.37),(*wrist,.296))
        oval(wrist,(.323,.319,.32),dark)
        old = set(sc.objects)
        # Broad fixed hook passes under the weapon and curls up the near side.
        tube(shell,(s*1.52,1.49,-.27,.29),(s*1.28,1.02,-.35,.592),
             (s*.83,.61,-.46,.577),(s*.39,.27,-.51,.347),
             (s*.12,-.09,-.376,.209),(s*.03,-.262,-.11,.148),
             (-s*.04,-.232,.178,.094),(-s*.082,-.137,.322,.012))
        tube(ridge,(s*1.81,.985,-.445,.029),(s*1.49,.527,-.56,.052),
             (s*.95,.15,-.661,.044),(s*.45,-.04,-.626,.016))
        oval((s*.738,.76,-.023),(.328,.35,.32),dark)
        tube(shell,(s*.756,.788,-.054,.302),(s*.32,.618,.13,.235),
             (-s*.062,.392,.11,.159),(-s*.173,.226,.015,.1),
             (-s*.195,.143,-.125,.013))
        for obj in set(sc.objects)-old:
            obj.matrix_world = target @ obj.matrix_basis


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
    elif claws:
        crab_legs(s)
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
    if claws:
        box((s*.82,-1.193,4.455),(.55,.264,.59),trim,.062,(0,0,s*.27))
        box((s*.82,-1.338,4.55),(.535,.11,.285),web,.045,(0,0,s*.27))
        box((s*.82,-1.397,4.48),(.125,.057,.119),brass,.019,(0,0,s*.27))
        continue
    for x,z in [(1.48,4.88),(.7,4.39)]:
        oval((s*x,-1.12,z),(.446,.344,.41),trim)
        oval((s*x,-1.24,z),(.395,.326,.355),pearl)
        oval((s*x,-1.35,z),(.347,.27,.32),dark)
box((0,-1.49,4.77),(.47,.15,.46),trim)
for j in range(2):
    tube(brass,(-.16,-1.58,4.76+.14*j,.034),(0,-1.58,4.66+.14*j,.034),(.16,-1.58,4.76+.14*j,.034))

if claws:
    rifle_grip()
else:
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


if biped and not claws:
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

def shade_cheeks():
    # Keep the ivory bridge and mouth rim distinct from the smoky lower plates.
    mat = pearl.copy()
    mat.name = 'Smoked nacre'
    t = mat.node_tree
    axes = t.nodes.new('ShaderNodeSeparateXYZ')
    t.links.new(t.nodes.new('ShaderNodeTexCoord').outputs['Generated'],axes.inputs[0])
    ramp = t.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = .12
    ramp.color_ramp.elements[1].position = .91
    t.links.new(axes.outputs['Z'],ramp.inputs[0])
    mix = t.nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value = rgb('2b2831')
    base = t.nodes.get('Principled BSDF').inputs['Base Color']
    t.links.new(ramp.outputs[0],mix.inputs[0])
    t.links.new(base.links[0].from_socket,mix.inputs[2])
    t.links.new(mix.outputs[0],base)
    for o in set(sc.objects)-before:
        if o.type=='MESH' and o.active_material==pearl and o.data.name.startswith('Nacre'):
            o.active_material = mat


def facial_plates():
    # Project growth lines and pores onto the actual subdivided shell.
    from mathutils.bvhtree import BVHTree
    graph = bpy.context.evaluated_depsgraph_get()
    surfaces = [(BVHTree.FromObject(o,graph),o.matrix_world.inverted())
                for o in set(sc.objects)-before if o.type=='MESH'
                and o.active_material in (shell,pearl)]

    def surface(x,z):
        start = V((x,-4,z))
        hits = []
        for tree,inv in surfaces:
            hit = tree.ray_cast(inv @ start,inv.to_3x3() @ V((0,1,0)))[0]
            if hit is not None:
                hits.append((inv.inverted() @ hit).y)
        return min(hits)

    def trace(mat,path,radius):
        tube(mat,*[(x,surface(x,z)+.003,z,radius*w) for x,z,w in path])

    lip = paint('Polished nacre','81736b' if portrait else 'c9b299',.3)
    crease = paint('Shell grooves','40383a' if portrait else '806e63',.54)
    socket = paint('Orbital rim','534959',.38)
    for s in (-1,1):
        for j in range(3):
            line = [(s*x,z-j*.089,w) for x,z,w in
                    [(.34+j*.046,-.26-j*.018,.15),(.47,-.37,1),(.72,-.408,1),(.97,-.33,.86),
                     (1.15,-.17,.54),(1.29-j*.046,-j*.032,.08)]]
            trace(crease,line,.011)
            trace(lip,[(x,z-.033,w) for x,z,w in line],.016)
        trace(lip,[(s*x,z,w) for x,z,w in
                   [(.51,.56,.14),(.73,.619,.8),(.95,.604,1),(1.19,.47,.7),(1.43,.27,.12)]],.039)
        for x,z,r in ((.58,.22,.038),(.64,.092,.026),(.53,.113,.021),
                      (1.144,.17,.032),(1.199,.099,.022),(1.245,.19,.018)):
            oval((s*x,surface(s*x,z),z),(r,.018,r*1.17),crease)
        # Recessed orbital surround and dark lower lid under the wet eye.
        oval((s*.93,-1.518,.35),(.207,.122,.259),socket,(0,s*.105,0))
        tube(ridge,(s*.765,-1.552,.35,.017),(s*.8,-1.616,.213,.04),
             (s*.923,-1.636,.158,.046),(s*1.05,-1.597,.21,.03),(s*1.1,-1.536,.34,.007))
        oval((s*.43,-1.554,.48),(.103,.061,.116),lip)
        for j in range(3):
            t = j*.085
            oval((s*(.443+t*.139),-1.6,.623+t),(.063-j*.003,.059,.02),crease)
        trace(ridge,[(s*x,z,w) for x,z,w in
                     [(1.52,.23,.28),(1.76,.217,.85),(2.03,.203,1),(2.4,.201,.58),(2.75,.194,.08)]],.041)
        tube(crease,(s*.213,-1.54,-.74,.008),(s*.183,-1.593,-.18,.026),
             (s*.177,-1.597,.173,.024),(s*.105,-1.585,.31,.016),(0,-1.57,.352,.006))


def crown_head():
    # A ridged dorsal shield with a folded rim. Use the same coordinates
    # for the shell relief and pigment bands so they follow the brow.
    ivory = paint('Chalk shell','857871',.39,[(.45,'bfb3a7'),(.8,'eee3cd')],8)
    rust = paint('Vermilion bands','561f28',.43,[(.47,'8d342e'),(.76,'b75746')],6)
    soot = paint('Pigmented ridges','25202a',.41)
    ash = paint('Lower carapace','28212c',.4,[(.49,'514951'),(.79,'847773')],5)
    horn = paint('Mandible','4e3535',.34,[(.55,'a28475'),(.83,'e5d0ae')],5)
    iris = paint('Amber iris','a49a69',.24)
    glint = paint('Eye reflection','fffbe5',.17)
    oval((0,-.04,.16),(2.34,1.56,.551),ash)
    oval((0,-1.45,.16),(.72,.37,.48),ivory)
    oval((0,.09,-.22),(1.98,1.35,1.15),shell)
    oval((0,-.55,-.36),(1.78,1.02,1.04),ash)
    n,rows = 448,160
    verts,faces,colors = [],[],[]
    for j in range(rows+1):
        r = max(.001,j/rows)
        for k in range(n):
            angle = 2*pi*k/n
            a = abs(sin(angle))
            f = cos(angle)
            ripple = .022*cos(16*angle)+.014*cos(26*angle)
            x = 2.45*r*sin(angle)*(1+.025*cos(12*angle)*r**3)
            y = .03-1.79*r*f
            z = 1.53-1.32*r**1.42+r*(ripple+.086*cos(4*angle))
            z += r**5*(.16*cos(6*angle)+.056*cos(24*angle))
            z += .095*r**6*max(0,f)*cos(12*angle)
            verts.append((x,y,z))
            if j:
                i = (j-1)*n+k
                b = (j-1)*n+(k+1)%n
                faces.append((i,i+n,b+n,b))
                w = r+.047*cos(10*angle)+.018*sin(31*a)+.014*cos(22*angle)
                band = (.31<w<.395 and a<.81) or (.605<w<.758 and a>.105)
                spots = (.455<r<.565 and abs(cos(11*angle))>.85+.12*((r-.51)/.055)**2) or (.82<r<.94 and cos(19*angle)>.77+.21*((r-.88)/.06)**2)
                colors.append(2 if spots or .57<w<.604 else 1 if band else 0)
    faces.append(tuple(range(n)))
    colors.append(0)
    mesh = bpy.data.meshes.new('Dorsal shield')
    mesh.from_pydata(verts,[],faces)
    o = bpy.data.objects.new('Dorsal shield',mesh)
    link(o)
    finish(o,ivory)
    mesh.materials.append(rust)
    mesh.materials.append(soot)
    mesh.polygons.foreach_set('material_index',colors)
    edge = o.modifiers.new('Folded rim','SOLIDIFY')
    edge.thickness = .105
    edge.material_offset = 2
    edge.material_offset_rim = 2
    oval((0,-1.47,-.61),(.69,.31,.71),dark)
    for s in (-1,1):
        # Lateral spines and the dark plates under the eyes.
        tube(ash,(s*1.12,-.63,-.43,.58),(s*1.73,-.53,-.36,.452),
             (s*2.08,-.32,-.045,.276),(s*2.44,-.15,.22,.018))
        tube(soot,(s*.45,-1.5,-1.1,.12),(s*.88,-1.39,-.64,.204),
             (s*1.49,-1.18,-.46,.18),(s*2.06,-.73,-.16,.037))
        tube(horn,(s*.56,-1.59,-.98,.034),(s*.89,-1.57,-.56,.072),
             (s*1.47,-1.33,-.43,.078),(s*1.95,-.91,-.17,.012))
        for j in range(3):
            tube(ash,(s*(1.55+j*.16),-.97+j*.12,.05,.101),
                 (s*(1.68+j*.14),-.93+j*.13,-.25,.072),
                 (s*(1.86+j*.12),-.82+j*.12,-.32,.014))
        # Round eyes in deep sockets with a narrow golden ring.
        oval((s*1.15,-1.32,-.089),(.492,.383,.481),soot)
        oval((s*1.15,-1.49,-.091),(.397,.32,.396),horn)
        oval((s*1.15,-1.605,-.08),(.324,.302,.329),eye)
        oval((s*1.14,-1.845,-.066),(.205,.083,.21),iris)
        oval((s*1.14,-1.881,-.066),(.154,.069,.154),eye)
        oval((s*1.14-.056,-1.94,.007),(.057,.029,.057),glint)
        tube(ivory,(s*.024,-1.747,.331,.17),(s*.53,-1.698,.182,.172),
             (s*.86,-1.573,.277,.121),(s*1.28,-1.411,.329,.092),(s*1.69,-1.16,.286,.018))
        # Overlapping tapered mouthparts around a narrow red seam.
        tube(ivory,(s*.06,-1.75,-.126,.133),(s*.39,-1.78,-.265,.146),
             (s*.604,-1.637,-.538,.099),(s*.458,-1.62,-1.04,.02))
        tube(ash,(s*.458,-1.72,-.422,.144),(s*.378,-1.8,-.893,.149),
             (s*.176,-1.748,-1.33,.034))
        tube(horn,(s*.253,-1.826,-.366,.122),(s*.234,-1.929,-.679,.114),
             (s*.067,-1.926,-1.094,.021))
        tube(rust,(s*.123,-1.876,-.343,.052),(s*.113,-1.946,-.599,.04),
             (s*.033,-1.944,-.97,.009))
        for j in range(3):
            x = .092+.147*j
            tube(ash,(s*x,-1.848,.33-j*.042,.02),(s*x,-1.882,.132-j*.041,.033),
                 (s*(x+.035),-1.809,-.019-j*.045,.009))


# Tilt the face towards the elevated strategy camera.
before = set(sc.objects)
if crown:
    crown_head()
else:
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
    if refined:
        facial_plates()
    if portrait:
        shade_cheeks()
    for i in range(10):
        oval((0,-1.42,-.96+.132*i),(.235,.14,.137),red)
for obj in set(sc.objects)-before:
    obj.matrix_world = M.Translation((0,-.22,6.65)) @ M.Rotation(-.19 if crown else -.31,4,'X') @ obj.matrix_basis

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
sc.cycles.samples = 3 if quick else (24 if biped or claws else 48)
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


if biped and not claws:
    select_pose('Raised')
    shot('raised',-8,9,13.1,4.46,1310,1040)
    select_pose('Carry')
    shot('carry',22,19,12,4.43,1200,1060)
    select_pose('Infantry')
if claws and not biped:
    if refined:
        shot('face',-8 if crown else -12,14,6.55 if crown else 7.23,6.65,1200,940)
    shot('grip',-12,9,7.8,4.27,1248,680)
shot('three',19 if biped else 24,12)
shot('front',0,4)
shot('map',26,48,10.6,4)
shot('back',205,14)
shot('side',90,8)
if not biped and not claws:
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
    filename = 'Kronk_Biped.blend' if biped else 'Kronk.blend'
    if claws:
        filename = 'Kronk_Claws_Biped.blend' if biped else 'Kronk_Claws_Eight.blend'
    if refined:
        filename = filename.replace('.blend','_Portrait.blend' if portrait else '_Crown.blend' if crown else '_Refined.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(out/filename))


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
if not biped and not claws:
    companion(units/'infantry_katzen','lok_katzen_infantry',game/'GER_infantry_idle_mg.anim',-6.3,['lok_katzen_infantry_diffuse'],1)
    puff = units/'infantry_puffian'
    companion(puff,'lok_infantry_puffian',puff/'lok_infantry_puffian_idle.anim',6.3,['lok_puffian_infantry_diffuse','','lok_puffian_grenade','lok_puffian_glass'],.72)
    shot('lineup',0,10,19.8,4.4,1980,1040)
