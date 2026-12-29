"""Blender 4.3 -b -P agent_tools/infantry_head_studies.py -- [quick]"""
from pathlib import Path
import bpy,sys
from mathutils import Vector as V
from math import sin,cos,pi,radians
from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as io
root=Path(__file__).resolve().parents[1]
out=root/'agent_tools/output/head_studies'
out.mkdir(parents=True,exist_ok=True)
units=root/'gfx/models/units'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
io.import_meshfile(str(units/'infantry_procione/lok_infantry_procione.mesh'),join_materials=False)
import os
game=Path(os.environ.get("HOI4_ROOT","C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV"))
rig=sc.objects['io_pdx_rig']
io.import_animfile(str(game/'gfx/models/units/GER_infantry_idle_mg.anim'))
sc.frame_set(1)
link=sc.collection.objects.link
mats={}
def paint(c):
    if c in mats:return mats[c]
    m=mats[c]=bpy.data.materials.new(c)
    m.use_nodes=True
    t=m.node_tree
    b=t.nodes.get('Principled BSDF')
    if c.endswith('.dds'):
        tex=t.nodes.new('ShaderNodeTexImage')
        tex.image=bpy.data.images.load(str(next(units.glob('*/'+c))))
        t.links.new(tex.outputs[0],b.inputs[0])
    else:
        m.diffuse_color=[(v/255)**2.2 for v in bytes.fromhex(c)]+[1]
        b.inputs[0].default_value=m.diffuse_color
    b.inputs['Roughness'].default_value=.21 if c in ('131119','ae3267') else .68
    return m

for obj in list(sc.objects):
    if obj.name.startswith('procione_0'):bpy.data.objects.remove(obj,do_unlink=True)
for nm,c in [('2-000','lok_generic_infantry_diffuse.dds'),('1-000','lok_axolin_helmet_rail.dds'),('1-001','lok_sobaki_infantry_diffuse.dds')]:
    sc.objects['procione_'+nm].data.materials[0]=paint(c)
helm=[o for o in sc.objects if o.name.startswith('procione_1')]
black='131119'
cream='f5e6ca'
def pt(x,y,z):return V((s*x,-y,z+6.46))
def mesh(c,verts,faces):
    d=bpy.data.meshes.new(name)
    d.from_pydata(verts,[],faces)
    d.update()
    o=bpy.data.objects.new(name,d)
    col.objects.link(o)
    d.materials.append(paint(c))
    for f in d.polygons:f.use_smooth=True
    o.vertex_groups.new(name=bone).add(range(len(verts)),1,'REPLACE')
    o.modifiers.new('Infantry','ARMATURE').object=rig
    return o

# Cross-sections are listed from base to tip. Transport the side axis along bends.
def sweep(c,points,widths,n=10):
    p=[pt(*a) for a in points]
    v=[]
    u=V((1,0,0))
    for i,(center,w) in enumerate(zip(p,widths,strict=True)):
        axis=(p[min(i+1,len(p)-1)]-p[max(i-1,0)]).normalized()
        if abs(axis.dot(u))>.97:u=V((0,1,0))
        u=(u-axis*axis.dot(u)).normalized()
        h=axis.cross(u)
        a,b=w if isinstance(w,tuple) else (w,w)
        v.extend(center+u*(a*cos(j*2*pi/n))+h*(b*sin(j*2*pi/n)) for j in range(n))
    faces=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(p)-1) for j in range(n)]
    return mesh(c,v,faces+[tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))])
def loft(c,*rows,n=16):
    return sweep(c,[(0,y,z) for z,y,a,b in rows],[(a,b) for z,y,a,b in rows],n)
def ball(c,x,y,z,a,b,h,tilt=0,yaw=0,n=12):
    v=[]
    for i in range(9):
        t=(i-4)*.391
        for j in range(n):
            r=2*pi*j/n
            X,Y,Z=a*cos(t)*cos(r),b*cos(t)*sin(r),h*sin(t)
            X,Z=X*cos(tilt)-Z*sin(tilt),Z*cos(tilt)+X*sin(tilt)
            v.append(pt(x+X*cos(yaw)+Y*sin(yaw),y-X*sin(yaw)+Y*cos(yaw),z+Z))
    return mesh(c,v,[tuple([i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n][::s]) for i in range(8) for j in range(n)])
def eye(x,y,z,r,iris=black,yaw=.4):
    ball('34272a',x,y,z,1.24*r,r*.69,1.14*r,0,yaw)
    ball(iris,x+.013,y+.016,z,r,r*.79,r,0,yaw)
    if iris!=black:ball(black,x+.02,y+.016+r*.61,z,.51*r,r*.35,.7*r)
    ball('ffffff',x+.014,y+.017+r*.77,z+.32*r,r*.2,r*.18,r*.21,n=6)
def both():
    global s
    for s in (1,-1):yield s
    s=1
def ear(x,y,z,outer,inside,w=.16,l=.28):
    sweep(outer,[(x,y,z),(x+.07,y,z+l*.47),(x+.13,y-.03,z+l*.91),(x+.15,y-.06,z+l)],[w*.73,(w,.105),(.075,.054),.008])
    sweep(inside,[(x+.025,y+.081,z+.046),(x+.079,y+.096,z+l*.48),(x+.137,y+.021,z+l*.88)],[.034,(w*.66,.022),.009])
def animal(c):
    loft(c,(-.49,.12,.19,.18),(-.39,.074,.37,.31),(-.19,.05,.49,.46),(.02,.05,.51,.51),(.24,.02,.46,.49),(.43,0,.32,.35))
def tail(panda):
    global bone
    bone='Hip'
    p=[(0,-.32,-2.95),(.19,-.84,-3.15),(.39,-1.23,-3.51),(.63,-1.56,-3.99),(.91,-1.91,-4.32),(1.2,-2.3,-4.42),(1.44,-2.64,-4.32),(1.59,-2.88,-4.06),(1.66,-3.06,-3.81),(1.7,-3.18,-3.65)]
    if not panda:
        p=[(0,-.32,-2.85),(.15,-.85,-3.04),(.32,-1.23,-3.32),(.45,-1.77,-3.46),(.6,-2.22,-3.28),(.7,-2.56,-2.79),(.78,-2.75,-2.15),(.81,-2.99,-1.71),(.83,-3.35,-1.59),(.83,-3.67,-1.84)]
        sweep('583127',p,[.127,.18,.21,.203,.18,.167,.15,.131,.086,.005])
        for j,(x,y,z) in enumerate(p[1:-2],1):
            tangent=(V(p[j+1])-V(p[j-1])).normalized()
            side=tangent.cross(V((1,0,0))).normalized()
            for a in range(7):
                normal=side*cos(a*.898+j)+V((1,0,0))*sin(a*.898+j)
                r=.19-.008*j
                start=V((x,y,z))+normal*r*.61
                sweep('663426' if a%2 else '713e2b',[start,start+tangent*.15+normal*.034,start+tangent*.35+normal*.115],[.083,.076,.002],6)
            sweep('82442a',[(x,y-.068,z-.054),(x+.032,(y+p[j+1][1])*.5-.129,(z+p[j+1][2])*.5-.132)],[.119,.003],7)
    else:
        o=sweep('ad4320',p,[.15,.22,.29,.315,.32,.31,.29,.254,.178,.035],14)
        o.data.materials.append(paint('e5833d'))
        o.data.materials.append(paint('442829'))
        for f in o.data.polygons:f.material_index=2 if f.index>=98 else f.index//14%2
    bone='head'

def build():
    if name=='Red panda':
        animal('b5481c')
        for _ in both():
            ear(.555,.115,.026,'fff1d6','50332d',.19,.385)
            ball(cream,.356,.349,-.147,.193,.105,.132,.38,.72)
            ball('6d2617',.234,.486,-.115,.075,.05,.166,.49,.42)
            ball(cream,.228,.492,.081,.099,.042,.049,.21,.4)
            eye(.218,.492,-.023,.069)
            ball(cream,.081,.574,-.254,.147,.162,.126)
        ball('231c20',0,.709,-.203,.107,.079,.065)
        tail(True)
    elif name=='Kapy':
        animal('94613e')
        sweep('b68050',[(0,.15,-.14),(0,.48,-.17),(0,.76,-.218),(0,.868,-.21),(0,.89,-.21)],[(.46,.36),(.398,.336),(.34,.282),(.28,.225),(.18,.16)],16)
        ball('76513e',0,.837,-.117,.277,.104,.167)
        ball('38231e',0,.862,-.386,.156,.051,.041)
        for _ in both():
            ball('835637',.54,.088,.12,.121,.09,.154,-.49)
            ball('472b24',.56,.159,.124,.079,.03,.095,-.49)
            eye(.367,.426,.022,.066,yaw=.85)
            ball('2e201b',.136,.924,-.078,.047,.021,.036)
    elif name=='Platypus':
        animal('65402b')
        for _ in both():eye(.32,.435,-.01,.058,yaw=.72)
        ball('45454b',0,.519,-.121,.318,.106,.166)
        for dz,c in [(-.075,'262329'),(0,'494c56')]:
            sweep(c,[(0,.39,-.14+dz),(0,.64,-.183+dz),(0,.91,-.24+dz),(0,1.086,-.27+dz),(0,1.16,-.266+dz),(0,1.183,-.26+dz)],[(.305,.129),(.262,.108),(.328,.084),(.295,.069),(.18,.055),(.06,.025)],16)
        for _ in both():ball(black,.112,1.031,-.19,.03,.041,.016)
    elif name=='Mole':
        animal('332a2b')
        sweep('433535',[(0,.12,-.12),(0,.43,-.14),(0,.668,-.183),(0,.886,-.216)],[.407,.31,.18,.089],16)
        ball('dc7783',0,.89,-.216,.127,.097,.083)
        for _ in both():
            eye(.316,.398,-.066,.034)
            ball('702e40',.051,.971,-.22,.032,.018,.02)
            for i in range(3):sweep('c4ac9e',[(.145,.711,-.21),(.31,.836,-.18-i*.055),(.46,.867,-.134-i*.126)],[.009,.006,.001],5)
    elif name=='Bird':
        animal('193652')
        for _ in both():
            for i in range(3):
                sweep(['375c79','2b506c','26455d'][i],[(.28,.302,-.085-i*.086),(.416,.141,-.179-i*.087),(.464,-.176,-.29-i*.094)],[.121,.107,.002])
            ball('887f73',.297,.433,-.025,.189,.069,.156,.2,.65)
            eye(.301,.46,-.019,.103,'508cae',.57)
        sweep('302c30',[(0,.33,-.218),(0,.661,-.287),(0,.871,-.367)],[(.279,.159),(.187,.099),.027])
        sweep('645a53',[(0,.357,-.105),(0,.563,-.115),(0,.787,-.189),(0,.936,-.309),(0,.934,-.469)],[(.227,.212),(.234,.182),(.156,.13),(.082,.083),.006])
        for _ in both():ball(black,.114,.723,-.049,.029,.052,.022)

    elif name=='Macaquian':
        animal('743722')
        sweep('846b59',[(0,.33,.041),(0,.539,-.031),(0,.683,-.237),(0,.717,-.427),(0,.69,-.512)],[(.208,.189),(.181,.157),(.158,.159),(.216,.133),(.146,.086)])
        ball('39231f',0,.762,-.423,.187,.094,.034)
        ball('997967',0,.735,-.474,.167,.115,.06)
        for _ in both():
            sweep('89472c',[(.318,.067,-.04),(.584,.027,.035),(.85,-.031,.163)],[.15,(.124,.092),.004])
            sweep('492620',[(.436,.177,.019),(.61,.119,.063),(.78,.018,.128)],[.049,.056,.003])
            for i in range(4):
                sweep(['a35127','743321'][i%2],[(.34,.265,-.095*i),(.395,.222,-.128-.094*i),(.36,.09,-.31-i*.098)],[.13,.124,.003])
            ball('b38564',.261,.447,.014,.166,.081,.172,.12,.485)
            eye(.297,.489,-.047,.062)
            eye(.202,.542,.076,.056)
            ball('342625',.101,.694,-.022,.032,.029,.047)
        tail(False)
    elif name=='Hiveform':
        loft('97aba0',(-.48,.294,.092,.098),(-.28,.181,.32,.351),(.02,.064,.47,.491),(.34,0,.406,.43))
        for i in range(3):
            ball('ba9874',0,.519-i*.021,-.251-i*.074,.195-i*.033,.083,.061)
        for _ in both():
            for i in range(3):
                sweep(['ead49d','c09b63','708778'][i],[(.285,.138,-.053-i*.109),(.522,.026,.031-i*.141),(.809-.07*i,-.196,.294-.18*i)],[.162,.125,.003])
            ball('e0cab1',.299,.392,-.044,.219,.113,.209,-.58,.73)
            ball('552442',.316,.414,-.041,.191,.111,.184,-.58,.73)
            ball('ae3267',.337,.44,-.039,.176,.105,.161,-.58,.73)
            ball('fda4ca',.357,.531,.023,.058,.019,.036,-.45,.68)
            sweep('83998c',[(.108,.446,-.247),(.228,.442,-.299),(.081,.513,-.49)],[.091,.066,.005])
            for j in range(2):
                sweep('889183',[(.31,.38,.069),(.5+.13*j,.53-.22*j,.298),(.65+.24*j,.495-.4*j,.66),(.716+.31*j,.33-.4*j,.932),(.67+.34*j,.221-.39*j,1.049)],[.075,.061,.042,.026,.004])
        sweep('d4c8ae',[(0,.521,.206),(0,.55,-.024),(0,.573,-.246)],[(.116,.069),(.094,.067),.021])
    else:
        elf=name=='Haranian'
        rav=name=='Ravkan'
        skin='d09a7d' if elf else '56534b' if rav else '999293'
        shade='613c37' if elf else '27262a' if rav else '50484c'
        loft(skin,(-.468,.307,.124,.113),(-.408,.228,.226,.221),(-.259,.109,.339,.396),(-.094,.06,.414,.478),(.043,.043,.423,.46),(.154,.041,.444,.501),(.36,0,.394,.43))
        loft(skin,(-.224,.526,.075,.05),(-.173,.539,.095,.102),(-.117,.536,.062,.088),(.102,.483,.043,.058),n=10)
        ball('8d4a44' if elf else shade,0,.486,-.296,.132,.029,.029)
        ball(skin,0,.479,-.322,.097,.024,.021)
        for _ in both():
            ball(shade,.049,.603,-.194,.024,.018,.012)
            ball(shade,.181,.46,-.013,.126,.055,.061,.179,.49)
            ball('eee1cb' if elf else '2b2525',.18,.476,-.014,.095,.047,.04,.16,.45)
            eye(.173 if elf else .164,.515 if elf else .498,-.005,.041 if elf else .053,'496880' if elf else '6de9e5' if rav else 'bfcb42')
            sweep(shade,[(.064,.531,.078 if elf else .043),(.225,.475,.102),(.36,.34,.084)],[.011,.022 if elf else .065,.005])
            if elf or rav:
                sweep(skin,[(.32,.036,-.126),(.544,.009,-.079),(.802,-.15,.095)],[.134,.099,.004])
                sweep(shade,[(.464,.122,-.099),(.566,.088,-.061),(.736,-.068,.047)],[.048,.053,.001])
            if rav:
                sweep('27272a',[(.322,.092,.112),(.694,.122,.303),(.953,-.087,.312),(1.044,-.452,.184),(.944,-.794,.054),(.86,-.996,.088)],[.179,.18,.142,.094,.057,.003])
                sweep('948059',[(.065,.51,.079),(.31,.377,.176),(.567,.262,.245)],[.031,.068,.011])
                for i in range(3):
                    sweep('393838',[(.27-i*.097,.275+i*.061,-.318),(.219-i*.085,.272+i*.054,-.469),(.161-i*.068,.249+i*.064,-.583-i*.066)],[.088,.071,.003])
            elif elf:
                for i in range(5):
                    sweep(['233149','334969','263754','405571','293f5d'][i],[(.314+i*.026,.295-i*.051,.279),(.363+i*.024,.322-i*.045,.026),(.376+i*.018,.306-i*.048,-.307),(.35+i*.019,.313-i*.056,-.562),(.326+i*.02,.39-i*.078,-.818+i*.064)],[(.072,.122),(.066,.091),(.052,.085),(.037,.052),.002])
                for i in range(6):
                    x=.03+i*.053
                    sweep(['344967','293f60','415471'][i%3],[(x+.063,.48-x*x,.324),(x,.559-x*x,.19),(x-.036,.568-x*x,.114+.39*x*x)],[.059,(.056,.03),(.027,.009)])
            else:
                sweep('827e82',[(.296,.185,-.197),(.463,.096,-.038),(.588,-.094,.149),(.606,-.326,.296),(.51,-.563,.373)],[.174,.218,.193,.112,.018])
                sweep('49474b',[(.265,.37,-.228),(.48,.28,-.052),(.64,.065,.185),(.645,-.278,.347)],[.012,.035,.038,.004])
                for i in range(2):
                    x=.106+i*.153
                    sweep(skin,[(x,.491-i*.088,-.277),(x+.032,.511-i*.057,-.439),(x+.039,.522,-.618+i*.066),(x+.028,.59,-.812+i*.109)],[.053,.035,.025,.015])
                    sweep('aec74b',[(x+.028,.59,-.812+i*.109),(x+.018,.622,-.898+i*.109)],[.018,.006])
        if elf:ball('23334d',0,-.157,-.099,.461,.359,.533)
        if rav:sweep('947957',[(0,.549,.062),(0,.609,.194),(0,.696,.356)],[.041,.053,.003])

names=['Yinjite','Macaquian','Hiveform','Ravkan','Haranian','Red panda','Kapy','Platypus','Mole','Bird']
cols=[]
for name in names:
    col=bpy.data.collections.new(name)
    sc.collection.children.link(col)
    cols.append(col)
    bone='head'
    s=1
    ball({'Mole':'332a2b','Haranian':'d09a7d','Bird':'193652','Hiveform':'61776f','Yinjite':'827e82','Ravkan':'413f3c'}.get(name,'543326'),0,0,-.352,.27,.237,.366)
    build()
    for part in helm:
        o=part.copy()
        col.objects.link(o)
        o.location.z=-.131+{'Macaquian':.043,'Hiveform':.106,'Ravkan':.078,'Haranian':.048}.get(name,.013)
for part in helm:bpy.data.objects.remove(part,do_unlink=True)
sc.world=bpy.data.worlds.new('Studio')
sc.world.color=(.43,.49,.59)
for loc,power,size,color in [((-4,-5,11),945,4,(1,.88,.76)),((4,2,9),1030,3,(.69,.84,1)),((4,-6,6),345,4,(1,.94,.87))]:
    l=bpy.data.lights.new('Softbox','AREA')
    o=bpy.data.objects.new('Softbox',l)
    link(o)
    o.location=loc
    l.energy,l.size,l.color=power,size,color
    o.rotation_euler=(V((0,0,6))-o.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('Portrait',bpy.data.cameras.new('Portrait'))
link(cam)
sc.camera=cam
cam.data.type='ORTHO'
sc.render.engine='CYCLES'
quick='quick' in sys.argv
sc.cycles.samples=2 if quick else 6
sc.cycles.use_denoising=True
sc.cycles.max_bounces=2
sc.render.film_transparent=True
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.render.image_settings.file_format='PNG'
bpy.context.view_layer.update()
head=rig.pose.bones['head']
mat=head.matrix@head.bone.matrix_local.inverted()
center=mat@V((0,-.04,6.45))
assert all(m.node_tree.nodes.get("Image Texture").image.size[0] for c,m in mats.items() if c.endswith(".dds"))
def select(i):
    for j,c in enumerate(cols):c.hide_render=c.hide_viewport=i!=j
def view(angle,width,target,pixels,up=.11):
    d=V((sin(angle),-cos(angle),up)).normalized()
    cam.location=target+d*14
    cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=width
    sc.render.resolution_x=sc.render.resolution_y=pixels
select(0)
view(.52,2.52,center,640)
used={m for o in sc.objects if o.type=="MESH" for m in o.data.materials}
for m in list(bpy.data.materials):
    if m not in used:bpy.data.materials.remove(m,do_unlink=True)
images={n.image for m in used for n in m.node_tree.nodes if n.type=="TEX_IMAGE"}
for tex in list(bpy.data.images):
    if tex not in images and tex.source=="FILE":bpy.data.images.remove(tex,do_unlink=True)
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.file.pack_all()
assert len(cols)==10 and all(c.objects for c in cols)
assert len(images)==3 and all(tex.packed_file for tex in images)
for c in cols:
    assert all(any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers) for o in c.objects)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Infantry.blend'))
for i,name in enumerate(names):
    select(i)
    for k,(angle,width,target) in enumerate([(.52,2.52,center),(1.48,2.74,center),(1.54,8.48,V((0,0,3.54)))]):
        if quick and k:continue
        if "subset" in sys.argv and str(i) not in sys.argv[sys.argv.index('subset')+1:]:continue
        view(angle,width,target,300 if quick else 512)
        sc.render.filepath=str(out/f'{i}-{k}.png')
        bpy.ops.render.render(write_still=True)
