"""Read the exported files back and compare them with the intended motion. blender -b -P verify.py -- WORK (needs io_pdx_mesh)"""
import bpy,sys,numpy as np
S=__import__('os').path.abspath(sys.argv[-1]).replace('\\','/');from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx
N='lok_riesigerkatzenpanzer'
import json;rig=json.load(open(S+'/out/rig.json'));G=np.array([[0,1,0],[0,0,1],[-1,0,0.]]);SW=np.array([[1,0,0],[0,0,1],[0,1,0.]])
fin=np.load(S+'/out/final.npz')
for clip in('idle','move','attack'):
    bpy.ops.wm.read_factory_settings(use_empty=True);pdx.import_meshfile(f'{S}/out/{N}.mesh',join_materials=False);pdx.import_animfile(f'{S}/out/{N}_{clip}.anim')
    sc=bpy.context.scene;K=rig['size'];off=np.array([rig['moved'][clip],0,0]);w=np.load(f'{S}/out/w_{clip}.npy');err=0;ms=[o for o in sc.objects if o.type=='MESH']
    for f in ([0,30,95,142,260,330] if clip=='attack' else [0,40,100]):
        sc.frame_set(f+1);dg=bpy.context.evaluated_depsgraph_get();lo=[];hi=[]
        for o in ms:
            m=o.evaluated_get(dg).data;c=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',c);c=c.reshape(-1,3)@np.array(o.matrix_world)[:3,:3].T
            gr={g.index:g.name for g in o.vertex_groups};bn=np.array([gr[v.groups[0].group] if len(v.groups) else '' for v in o.data.vertices])
            if len(o.data.polygons)<2000: continue
            for i,n in enumerate(rig['order']):
                if n.startswith('Flag') or n=='Sturmer' or not (bn==n).any(): continue
                q=(fin['b']==i)&~fin['f'][:,None]&~fin['k'][:,None];p=fin['p'][q].reshape(-1,3)-rig['pivot'][i];p=p@w[f,i,:9].reshape(3,3).T+w[f,i,9:]
                e=(p*K+off)@G.T@SW.T;a=c[bn==n];d=max(np.abs(a.min(0)-e.min(0)).max(),np.abs(a.max(0)-e.max(0)).max())
                if d>.02:print('DIFF',clip,f,n,round(float(d),3))
                err=max(err,d)
    if clip=='idle':
        sc.frame_set(1);bad=0
        for n,(b,l,Q0) in rig['loc'].items():
            o=sc.objects.get('fx_'+n)or next(x for x in sc.objects if x.type=='EMPTY' and x.name.split('.')[0]=='fx_'+n);i=rig['order'].index(b);R0=w[0,i,:9].reshape(3,3)
            M=np.array(o.matrix_world)[:3,:3];M=M/np.linalg.norm(M,axis=0);got=[M@np.array(v) for v in((0,0,-1.),(0,-1.,0),(0,1.,0),(0,0,1.))];want=SW@G@R0@np.array(Q0)[:,0];at=SW@G@((R0@np.array(l)+w[0,i,9:])*K+off);e=np.abs(np.array(o.matrix_world)[:3,3]-at).max()
            AX=globals().setdefault('AX',None)
            if AX is None: globals()['AX']=AX=int(np.argmin([np.abs(g-want).max() for g in got]))
            if np.abs(got[AX]-want).max()>.02 or e>.02: bad+=1;print('DIFF locator',n,got[AX].round(2),want.round(2),round(float(e),3))
        print('VERIFY locators',len(rig['loc']),'wrong',bad,'axis',AX)
    print('VERIFY',clip,'meshes',len(ms),'locators',sum(o.type=='EMPTY' for o in sc.objects),'worst error',round(float(err),4),'bones',[len(o.data.bones) for o in sc.objects if o.type=='ARMATURE'])
