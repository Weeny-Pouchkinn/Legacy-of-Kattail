"""One texture layout for all parts. blender --factory-startup -b -P bake.py -- WORK"""
import bpy,sys,time,faulthandler;faulthandler.enable()
import builtins,functools;print=functools.partial(builtins.print,flush=True)
import numpy as np
S=__import__('os').path.abspath(sys.argv[-1]).replace('\\','/');N=4096;t0=time.time()
bpy.ops.wm.open_mainfile(filepath=S+'/riesiger_proto.blend')
sc=bpy.context.scene;base=lambda o:o.name.split('.')[0]
for o in list(sc.objects):
    if o.type!='MESH' or not len(o.data.polygons): bpy.data.objects.remove(o)
SW={'rail','stairrail','ladder','stairtread','stairriser','stairside','rotor','mast','smallgun','siloframe','silonose','podnose','strut','grille','pole'}
obs=list(sc.objects)
for o in obs:
    if o.data.users>1:o.data=o.data.copy()
    o.data.uv_layers[0].name='src';o.data.uv_layers.new(name='atlas')
    o['part']=base(o)
seen={};copies=[]
bake=[]
for o in obs:
    k=base(o)
    if k=='belt' or k in SW: continue
    if k in('heli','chinook','f15c'):
        q=(k,len(o.data.loops))
        if q in seen: copies.append((o,seen[q]));continue
        seen[q]=o
    bake.append(o)
def sel(l):
    bpy.ops.object.select_all(action='DESELECT')
    for o in l:o.select_set(True)
    bpy.context.view_layer.objects.active=l[0]
NAMES=[o.name for o in obs]
for k,o in enumerate(obs):
    a=o.data.attributes.new('oid','INT','FACE');a.data.foreach_set('value',np.full(len(o.data.polygons),k,'i'));o.data.uv_layers.active=o.data.uv_layers['atlas'];o.data.uv_layers['src'].active_render=True
import json;json.dump(NAMES,open(S+'/names.json','w'))
def join(l,n):
    sel(l);bpy.ops.object.join();o=bpy.context.view_layer.objects.active;o.name=n;return o
FL=('heli','chinook','f15c')
srcid={o.name:NAMES.index(q.name) for o,q in copies}
flat=[o for o in obs if base(o) in SW];belts=[o for o in obs if base(o)=='belt'];rest=[o for o,_ in copies]
fl=[o for o in bake if base(o) in FL];mn=[o for o in bake if base(o) not in FL]
FLY=join(fl,'FLY');MAIN=join(mn,'MAIN');bake=[MAIN,FLY]
W={'flagpanel':1.7,'flag':1.6,'runway':1.5,'helipad':1.5,'f15c':2.2,'heli':2.2,'chinook':2.,'roof':1.1,'silohatch':.8,'belly':.3,'spine':.7,'gear':.75,'midgear':.6,'hull':.8,'deckfill':.5,'hangar':.5}
w_=np.array([W.get(n.split('.')[0],1.) for n in NAMES],'f')
def arr(o,l,n,w=2):
    a=np.empty(len(l)*w,'f');l.foreach_get(n,a);return a.reshape(-1,w)
def oid(o):
    a=np.empty(len(o.data.polygons),'i');o.data.attributes['oid'].data.foreach_get('value',a);t=np.empty(len(o.data.polygons),'i');o.data.polygons.foreach_get('loop_total',t);return np.repeat(a,t)
sel(bake);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.1,island_margin=0,scale_to_bounds=False)
bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();bpy.ops.object.mode_set(mode='OBJECT')
for o in bake:
    nz=arr(o,o.data.polygons,'normal',3)[:,2];tt=np.empty(len(nz),'i');o.data.polygons.foreach_get('loop_total',tt);ob=np.empty(len(nz),'i');o.data.attributes['oid'].data.foreach_get('value',ob)
    under=np.array([n.split('.')[0] in('endblock','endcore','stripe','endrim') for n in NAMES])[ob]
    half=np.array([n.split('.')[0] in('endfoot','deckfill','citadel','bigrace','bigring','ring','barbette','house','spine') for n in NAMES])[ob]
    g=np.where(o.name=='FLY',1,np.where(nz<-.9,.22,np.where((nz>.9)&under,.2,np.where((nz>.9)&half,.55,1.))))
    l=o.data.uv_layers['atlas'].data;a=arr(o,l,'uv')*(w_[ob]*g).repeat(tt)[:,None];l.foreach_set('uv',a.ravel())
print('UNWRAP',round(time.time()-t0,1))
sel(bake);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(rotate=True,scale=True,margin_method='FRACTION',margin=.0006,shape_method='AABB');bpy.ops.object.mode_set(mode='OBJECT')
ar=0
for o in bake:
    l=o.data.uv_layers['atlas'].data;a=arr(o,l,'uv');a[:,1]=.016+a[:,1]*.984;l.foreach_set('uv',a.ravel())
    o.data.calc_loop_triangles();t=np.array([q.loops for q in o.data.loop_triangles]);u=a[t];d=u[:,1:]-u[:,:1];ar+=abs(d[:,0,0]*d[:,1,1]-d[:,0,1]*d[:,1,0]).sum()/2
print('PACKED',round(time.time()-t0,1),'fill',round(float(ar),3))
SWI=['light','steel','dark','mid','plate'];
for o in flat:
    if 1:
        m=o.data.materials[0].name;x=(SWI.index(m)+.5)/8
        a=np.tile([x,.006],(len(o.data.loops),1)).astype('f');o.data.uv_layers['atlas'].data.foreach_set('uv',a.ravel())
for o in rest:
    a=arr(FLY,FLY.data.uv_layers['atlas'].data,'uv')[oid(FLY)==srcid[o.name]].ravel();o.data.uv_layers['atlas'].data.foreach_set('uv',a)
bpy.ops.wm.save_as_mainfile(filepath=S+'/atlas.blend')
# ---- bake
sc.render.engine='CYCLES';pr=bpy.context.preferences.addons['cycles'].preferences;dev='CPU'
for d in ():
    try:
        pr.compute_device_type=d;pr.get_devices()
        if any(x.type==d for x in pr.devices):
            for x in pr.devices:x.use=x.type==d
            dev=d;sc.cycles.device='GPU';break
    except Exception:pass
print('DEVICE',dev)
def img(n,s,flt=True):
    i=bpy.data.images.new(n,s,s,float_buffer=flt);i.colorspace_settings.name='Non-Color';return i
def target(i):
    for m in bpy.data.materials:
        if not m.use_nodes:continue
        nt=m.node_tree;n=nt.nodes.get('BAKE') or nt.nodes.new('ShaderNodeTexImage');n.name='BAKE';n.image=i
        for q in nt.nodes:q.select=False
        n.select=True;nt.nodes.active=n
def save(i,n):
    a=np.empty(i.size[0]*i.size[1]*4,'f');i.pixels.foreach_get(a);np.save(f'{S}/out/{n}.npy',a.reshape(i.size[1],i.size[0],4)[...,:3].astype('float16'))
for m in bpy.data.materials:
    if m.use_nodes:
        for n in list(m.node_tree.nodes):
            if n.type=='TEX_IMAGE' and not n.inputs[0].is_linked:
                u=m.node_tree.nodes.new('ShaderNodeUVMap');u.uv_map='src';m.node_tree.links.new(u.outputs[0],n.inputs[0])
            if n.type=='BSDF_PRINCIPLED':n.inputs['Metallic'].default_value=0
sel(bake);sc.render.bake.margin=4;sc.render.bake.use_clear=True
sc.render.bake.use_pass_direct=sc.render.bake.use_pass_indirect=False;sc.render.bake.use_pass_color=True
sc.cycles.samples=4;i=img('col',N);target(i);bpy.ops.object.bake(type='DIFFUSE',margin=4);save(i,'col');print('COLOR',round(time.time()-t0,1))
fly=[FLY];obs=[*bake,*flat,*belts,*rest];hid=[FLY,*rest,*[o for o in flat if base(o)=='rotor']]
if sc.world is None:sc.world=bpy.data.worlds.new('w')
sc.world.light_settings.distance=1.6
i=img('ao',2048);target(i);sc.cycles.samples=48
for o in hid:o.hide_render=True
sel([o for o in bake if o not in fly]);bpy.ops.object.bake(type='AO',margin=3)
for o in hid:o.hide_render=False
for o in obs:
    if o not in hid:o.hide_render=True
sel(fly);sc.render.bake.use_clear=False;bpy.ops.object.bake(type='AO',margin=3,use_clear=False);save(i,'ao');print('AO',round(time.time()-t0,1))
for o in obs:o.hide_render=False
# position, height normal and edges through emission
def emit(kind):
    for m in bpy.data.materials:
        if not m.use_nodes:continue
        nt=m.node_tree;L=nt.links.new
        e=nt.nodes.get('EM') or nt.nodes.new('ShaderNodeEmission');e.name='EM';g=nt.nodes.new('ShaderNodeNewGeometry')
        if kind=='pos':
            v=nt.nodes.new('ShaderNodeVectorMath');v.operation='MULTIPLY_ADD';v.inputs[1].default_value=(1/30,)*3;v.inputs[2].default_value=(.5,)*3;L(g.outputs['Position'],v.inputs[0]);L(v.outputs[0],e.inputs[0])
        else:
            b=nt.nodes.new('ShaderNodeBevel');b.samples=6;b.inputs[0].default_value=.05;d=nt.nodes.new('ShaderNodeVectorMath');d.operation='DOT_PRODUCT';L(b.outputs[0],d.inputs[0]);L(g.outputs['True Normal'],d.inputs[1])
            c=nt.nodes.new('ShaderNodeCombineXYZ');s=nt.nodes.new('ShaderNodeSeparateXYZ');L(g.outputs['True Normal'],s.inputs[0]);L(d.outputs['Value'],c.inputs[0]);a=nt.nodes.new('ShaderNodeMath');a.operation='MULTIPLY_ADD';a.inputs[1].default_value=.5;a.inputs[2].default_value=.5;L(s.outputs[2],a.inputs[0]);L(a.outputs[0],c.inputs[1]);L(c.outputs[0],e.inputs[0])
        out=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0];L(e.outputs[0],out.inputs[0])
sel(bake);sc.render.bake.use_clear=True
emit('pos');i=img('pos',2048);target(i);sc.cycles.samples=1;bpy.ops.object.bake(type='EMIT',margin=4);save(i,'pos');print('POS',round(time.time()-t0,1))
emit('edge');i=img('edge',2048);target(i);sc.cycles.samples=16;bpy.ops.object.bake(type='EMIT',margin=3);save(i,'edge');print('EDGE',round(time.time()-t0,1))
