"""Read the installed files back in Blender and compare them with the intended motion. blender -b -P verify.py -- WORK (needs io_pdx_mesh; run one at a time)"""
import bpy,sys,json,os,numpy as np
S=os.path.abspath(sys.argv[-1]).replace('\\','/');from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx
U=os.path.abspath('gfx/models/units/armored_blimp_carrier').replace('\\','/')+'/lok_armored_blimp_carrier';rig=json.load(open(S+'/rig.json'));sk=np.load(S+'/skin.npz');G=np.array([[0,1,0],[0,0,1],[-1,0,0.]]);SW=np.array([[1,0,0],[0,0,1],[0,1,0.]]);bad=0
for clip,frames in(('idle',(0,30,90)),('attack',(0,30,60,100,170,250,330,400,440,470,480))):
    bpy.ops.wm.read_factory_settings(use_empty=True);pdx.import_meshfile(U+'.mesh',join_materials=False);pdx.import_animfile(f'{U}_{clip}.anim');sc=bpy.context.scene;W=np.load(f'{S}/w_{clip}.npy').astype(float);ms=[o for o in sc.objects if o.type=='MESH'];worst=0;seen=set()
    for f in frames:
        sc.frame_set(f+1);dg=bpy.context.evaluated_depsgraph_get()
        for o in ms:
            m=o.evaluated_get(dg).data;c=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',c);c=c.reshape(-1,3)@np.array(o.matrix_world)[:3,:3].T+np.array(o.matrix_world)[:3,3];gr={g.index:g.name for g in o.vertex_groups};bn=np.array([gr[v.groups[0].group] for v in o.data.vertices])
            for n in set(bn):
                i=rig['order'].index(n);want=[]
                for k in range(3):
                    q=sk[f'ix{k}'][:,0]==i
                    if q.any(): want.append((k,(sk[f'p{k}'][q]@G-rig['pivot'][i])@W[f,i,:9].reshape(3,3).T+W[f,i,9:]))
                a=c[bn==n];e=min(max(np.abs(a.min(0)-w.min(0)).max(),np.abs(a.max(0)-w.max(0)).max()) for w in[v@G.T@SW.T for _,v in want]);worst=max(worst,e);seen.add(n)
    print('VERIFY',clip,'meshes',len(ms),'bones',sorted(seen),'worst difference',round(float(worst),4));bad+=worst>.02
    if clip=='idle':
        sc.frame_set(1);miss=0
        for n,(b,l,Q) in rig['loc'].items():
            o=sc.objects.get('fx_'+n);i=rig['order'].index(b);at=SW@G@(np.array(l)+W[0,i,9:]);M=np.array(o.matrix_world);d=M[:3,:3]/np.linalg.norm(M[:3,:3],axis=0);want=SW@G@np.array(Q)[:,0]
            miss+=np.abs(M[:3,3]-at).max()>.02 or min(np.abs(d@v-want).max() for v in(np.array([0,-1.,0]),np.array([0,0,-1.])))>.02
        print('VERIFY locators',len(rig['loc']),'wrong',miss);bad+=miss
print('RESULT','bad' if bad else 'good')
