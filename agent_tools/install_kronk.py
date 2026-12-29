"""Install the Kronk baked by kronk_bake.py. Regenerate power armor entities before install_camo.unit_entities()."""
from pathlib import Path
import subprocess
import numpy as np
from scipy.spatial.transform import Rotation
import species_infantry as G
import unit_layout as L

stage = Path(__file__).resolve().parent/'output/kronk_game'
folder = G.UNITS/'infantry_kronk'
folder.mkdir(exist_ok=True)
geo = np.load(stage/'geometry.npz')
motion = np.load(stage/'motion.npz')
controls = motion['names'].tolist()
swap = np.eye(3)[[0,2,1]]
names = ['root']+[s.lower().replace('-1','r').replace(' ','_') for s in controls]+['Right_Hand_node']
assert len(names)==len(set(names))<=50
pivot = np.zeros((len(names),3))
for i in range(len(controls)):
    pivot[i+1] = geo['pos'][geo['bone']==i].mean(0)
pivot[-1] = motion['hand'][:3,3]
stem = 'lok_infantry_kronk'
diff = 'lok_kronk_infantry_diffuse.dds'


def text(path,s):
    path.write_bytes(s.replace('\r\n','\n').replace('\n','\r\n').encode())


def mesh():
    # Split the UV seams and keep each rigid part on its authored controller.
    keys = np.c_[geo['tri'].ravel(),geo['uv'].reshape(-1,2)]
    corners,back = np.unique(keys,axis=0,return_inverse=True)
    ids = corners[:,0].astype(int)
    uv = corners[:,1:]*(1,-1)+(0,1)
    p,n = geo['pos'][ids]@swap,geo['norm'][ids]@swap
    tri = back.reshape(-1,3)[:,::-1]
    d1,d2 = (uv[tri[:,j]]-uv[tri[:,0]] for j in (1,2))
    e1,e2 = (p[tri[:,j]]-p[tri[:,0]] for j in (1,2))
    sign = np.sign(d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0])
    direction = (e1*d2[:,1:]-e2*d1[:,1:])*sign[:,None]
    tangent = np.zeros_like(p)
    for i in range(3):
        np.add.at(tangent,tri[:,i],direction)
    tangent -= n*(tangent*n).sum(1,keepdims=True)
    weak = np.linalg.norm(tangent,axis=1)<1e-7
    tangent[weak] = np.cross(n[weak],np.eye(3)[np.abs(n[weak]).argmin(1)])
    tangent /= np.linalg.norm(tangent,axis=1,keepdims=True)
    ix = np.full((len(ids),4),-1,'i4')
    ix[:,0] = geo['bone'][ids]+1
    flat = lambda a: np.asarray(a,dtype='f4').ravel()
    mid = (p.min(0)+p.max(0))/2
    data = dict(p=flat(p),n=flat(n),ta=flat(np.c_[tangent,np.ones(len(p))]),u0=flat(uv),
                tri=tri.astype('i4').ravel(),boundingsphere=flat([*mid,np.linalg.norm(p-mid,axis=1).max()]))
    slots = dict(shader=['PdxMeshAdvanced'],diff=[diff],n=[G.FLAT],spec=['lok_axolin_matte.dds'])
    surface = ['mesh',data,[
        ['aabb',dict(min=flat(p.min(0)),max=flat(p.max(0))),[]],
        ['material',slots,[]],['skin',dict(bones=np.array([4],'i4'),ix=ix.ravel(),w=flat(ix>=0)),[]]]]
    bones = []
    for i,name in enumerate(names):
        props = dict(ix=np.array([i],'i4'),tx=flat([*np.eye(3).ravel(),*(-pivot[i]@swap)]))
        if i:
            props['pa'] = np.array([0],'i4')
        bones.append([name,props,[]])
    shape = ['kronk_body',{},[surface,['skeleton',{},bones]]]
    (folder/(stem+'.mesh')).write_bytes(G.write(['',dict(pdxasset=np.array([1,0],'i4')),
        [['object',{},[shape]],['locator',{},[]]]]))
    print(len(names),'bones',len(p),'vertices',len(tri),'triangles')


def move(r,t):
    m = np.eye(4)
    m[:3,:3],m[:3,3] = r,t
    return m


def rotate(axis,t):
    return Rotation.from_euler(axis,t).as_matrix()


def at(point,rot):
    return move(rot,point-rot@point)


def posture(name,u):
    # Legs remain planted during breathing and squat drills. Death folds them beneath the abdomen.
    phase = u*2*np.pi
    drop = name=='death'
    squat = name=='training'
    f = u*u*(3-2*u) if drop else .5-.5*np.cos(phase)
    height = -1.52*f if drop else -.74*f if squat else -.043*f
    m = move(np.eye(3),(0,0,height))
    upper = at(np.array([0,0,3.2]),rotate('x',.59*f if drop else .17*f if squat else .012*f))
    poses = np.stack([m@upper]*len(controls))
    poses[controls.index('Abdomen')] = m
    for side in (-1,1):
        for j,(x,y,z,dx,dy) in enumerate(((1.97,-1.84,2.38,.55,-1.02),(2.76,-.71,2.71,1.14,-.46),
                                         (2.81,.78,2.84,1.17,.48),(2.08,2.02,2.65,.69,1.1))):
            h = np.array([side*(1.12 if j in (1,2) else .83),y*.42,2.34])
            k = np.array([side*x,y,z])
            a = np.array([side*(x+.81*dx),y+.81*dy,.89])
            h2 = h+m[:3,3]
            a2 = a+np.array([-side*.94*f,-y*.26*f,0]) if drop else a
            norm = np.linalg.norm
            dist = norm(a2-h2)
            v = (a2-h2)/dist
            l,r = norm(k-h),norm(k-a)
            along = (l*l-r*r+dist*dist)/(2*dist)
            pole = k-(a+h)*.5
            pole -= v*(pole@v)
            k2 = h2+v*along+pole/norm(pole)*np.sqrt(l*l-along*along)
            for part,p,q,b,c in [('thigh',h,k,h2,k2),('shin',k,a,k2,a2)]:
                axis = np.cross(q-p,c-b)
                angle = np.arctan2(norm(axis),(q-p)@(c-b))
                rot = Rotation.from_rotvec(axis*angle/max(norm(axis),1e-12)).as_matrix()
                poses[controls.index(f'Leg {side} {j} {part}')] = move(rot,b-rot@p)
            poses[controls.index(f'Leg {side} {j} toe')] = move(np.eye(3),a2-a)
    return poses


def clips():
    # Remove the tracking shot's forward travel. HOI4 moves the entity on the map.
    samples = motion['poses']
    result = {}
    for key,start,count,period in [('move',0,24,24),('charge_mg_shoot',72,36,18),('attack',144,36,0)]:
        poses = samples[start:start+count].copy()
        if period:
            poses[:,:,1,3] += (1.72*np.arange(count)/period)[:,None]
        result[key] = poses
    result['retreat'] = result['move'][::-1]
    for key,count in [('idle',72),('training',48),('death',36)]:
        result[key] = np.array([posture(key,u) for u in np.linspace(0,1,count,endpoint=key=='death')])
    return result


def animate(key,poses,shift):
    if key!='death':
        poses = np.concatenate((poses,poses[:1]))
    world = np.tile(np.eye(4),(len(poses),len(names),1,1))
    world[:,1:-1] = poses
    world[:,1:-1,:3,3] += np.einsum('fnij,nj->fni',poses[:,:,:3,:3],pivot[1:-1])
    hand = motion['hand'].copy()
    hand[:3,:3] /= 1.28
    world[:,-1] = poses[:,controls.index('Rifle and pincers')]@hand
    world[:,0,0,3] = shift
    tracks = []
    for i,n in enumerate(names):
        q = Rotation.from_matrix(swap@world[:,i,:3,:3]@swap).as_quat()
        for j in range(1,len(q)):
            if q[j-1]@q[j]<0:
                q[j]*=-1
        tracks.append((n,world[:,i,:3,3]@swap,q,1.28 if i==len(names)-1 else 1.))
    return G.clip_file(tracks,len(poses),fps=24)


def install():
    mesh()
    actions = clips()
    rows = []
    for prefix,shift in [('',0.),('transport_',3.85)]:
        for key,poses in actions.items():
            name = stem+'_'+prefix+key
            textrow = f'animation = {{ name = "{name}" file = "{name}.anim" }}'
            rows.append(textrow)
            (folder/(name+'.anim')).write_bytes(animate(key,poses,shift))
    text(folder/(stem+'.asset'),'\n'.join(rows)+'\n')
    grey = 'lok_kronk_grey_uniform.dds'
    for look,filename in [('woodland',diff),('desert',diff[:-4]+'_desert.dds'),('snow',diff[:-4]+'_snow.dds'),('grey',grey)]:
        subprocess.run(['magick',str(stage/'maps'/(look+'.png')),'-alpha','off','-define','dds:compression=dxt1',
                        '-define','dds:mipmaps=9',str(folder/filename)],check=True)
    gfx = ['objectTypes = {']
    assets = []
    # Mirror the established Puffian state mappings, including charge and M16 events.
    template = L.read(L.entity_file('infantry_puffian','.asset')).split('# Generated by')[0].strip()
    assert template.count('entity = {')==6
    for palette in ('','grey_'):
        base = stem+'_'+palette
        for prefix in ('','transport_'):
            gfx.extend(['\tpdxmesh = {',f'\t\tname = "{base}{prefix}mesh"',
                        f'\t\tfile = "gfx/models/units/infantry_kronk/{stem}.mesh"'])
            gfx.extend(f'\t\tanimation = {{ id = "{key}" type = "{stem}_{prefix}{key}" }}' for key in actions)
            if palette:
                gfx.append(L.colours(folder/(stem+'.mesh'),{diff:grey}).lstrip('\n'))
            gfx.append('\t}')
        assets.append(template.replace('lok_infantry_puffian_',base))
    text(L.entity_file('infantry_kronk','.gfx'),'\n'.join(gfx+['}'])+'\n')
    path = L.entity_file('infantry_kronk','.asset')
    current = L.read(path) if path.exists() else ''
    extra = current[current.index('# Generated by'):] if '# Generated by' in current else ''
    text(path,'\n\n'.join(assets)+'\n'+('\n'+extra if extra else ''))
    text(folder/'credits.txt','Kronk infantry\n\nOriginal Legacy of Kattail mesh, rig, camouflage and motion, based on the Kronk portrait reference.\nSee CREDITS.txt and agent_tools/install_kronk.py.\n')


if __name__=='__main__':
    install()
