'''Run after rebuilding infantry. --check compares the generated combat clips and bindings.'''
import re
import sys
import numpy as np
from scipy.spatial.transform import Rotation
import species_infantry as G
import unit_layout as L

E = G.ROOT / 'gfx/entities'
U = G.UNITS
CHECK = '--check' in sys.argv
SCALE = dict(human=1, puffian=1, vasmar=.76, nekeox=.78, kronk=.8)
TARGET = 10.0  # Forward model units from the map anchor. Tune after a map test.
SHOTS = (6, 9, 12, 24, 27)
GUNS = ('m16','coilgun','railgun')
STATES = ('attack', 'defend', 'support_attack')


def put(path, data):
    if isinstance(data, str):
        data = data.replace('\r\n', '\n').replace('\n', '\r\n').encode()
    if not path.exists() or path.read_bytes() != data:
        assert not CHECK, path
        print(path.relative_to(G.ROOT))
        path.write_bytes(data)


def matrix(r, t):
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = r, t
    return m


def unit(v):
    return v / np.linalg.norm(v)


def human():
    # Original two-link arm IK on the mod's common infantry bind skeleton.
    mesh = G.read((U/'infantry_human/lok_solakean_infantry.mesh').read_bytes())
    bones = G.skeleton(next(G.surfaces(mesh))[0])
    rest, world = {}, {}
    for n, (_, d, _) in bones.items():
        m = np.eye(4)
        m[:3] = d['tx'].reshape(4, 3).T
        rest[n] = np.eye(4) if 'node' in n else np.linalg.inv(m)
        world[n] = rest[n].copy()
        if 'node' in n:
            world[n][:3, :3] = np.eye(3)
    for side, sign in [('Left', 1), ('Right', -1)]:
        arm, fore, roll, hand = [side+x for x in ('Arm','ForeArm','ForeArmRoll','Hand')]
        a, b, c = [rest[n][:3, 3] for n in (arm, fore, hand)]
        wrist = np.array([-.41, 5.66, -1.33] if sign == 1 else [-.86, 5.49, -.94])
        direction = unit(wrist-a)
        pole = np.array([sign*.55, -1, .2])
        l, h, dist = map(np.linalg.norm, (b-a, c-b, wrist-a))
        reach = (l*l-h*h+dist*dist)/(2*dist)
        elbow = a + reach*direction + np.sqrt(l*l-reach*reach)*unit(pole-direction*(pole@direction))
        for joints, start, end, dest, tip in [([arm],a,b,a,elbow), ([fore,roll,hand],b,c,elbow,wrist)]:
            r = Rotation.align_vectors(unit(tip-dest),unit(end-start))[0].as_matrix()
            for n in joints:
                world[n] = matrix(r,dest-r@start)@rest[n]
    world['Right_Hand_node'] = matrix(np.eye(3), [-.78, 5.62, -1.16])
    return bones, world


def pose(s):
    if s == 'human':
        return human()
    base = U/f'infantry_{s}'/f'lok_infantry_{s}'
    bones = G.skeleton(next(G.surfaces(G.read(base.with_suffix('.mesh').read_bytes())))[0])
    info = G.read(base.with_name(base.name+'_attack.anim').read_bytes())[2][0]
    world = {}
    for n, d, _ in info[2]:
        local = matrix(Rotation.from_quat(d['q']).as_matrix()*d['s'][0], d['t'])
        world[n] = world[list(bones)[bones[n][1]['pa'][0]]]@local if world else local
    return bones, world


def run_clip(s, bones, world, tracks):
    # Use the projectile's exact loop rate so repeated launches stay in phase.
    meta = G.read((U/'weapons/lok_rpg7_fire.anim').read_bytes())[2][0][1]
    fps = float(meta['fps'][0])
    assert meta['sa'][0] == 97 and round(.231*fps)==7 and round(.76*fps)==23
    frames = np.arange(97)
    cycles = 3 if s in ('nekeox','vasmar') else 4
    phase = cycles*frames/96
    rows = {n:[t.copy(),q.copy(),size] for n,t,q,size in tracks}

    def basis(n):
        return world[list(bones)[bones[n][1]['pa'][0]]][:3,:3]

    if s == 'human':
        # Swing the thighs in opposite phases and lift the trailing heel.
        soles = []
        for side, sign in [('Left',1),('Right',-1)]:
            thigh, shin, foot = [side+x for x in ('UpLeg','Leg','Foot')]
            lift = np.maximum(0,-sign*np.sin(2*np.pi*phase))
            knee = -.22-.92*lift
            swing = .60*sign*np.cos(2*np.pi*phase)-knee*.42
            for n, angle in [(thigh,swing),(shin,knee),(foot,-swing-knee-.38*lift)]:
                axis = basis(n).T @ [1.,0.,0.]
                rot = Rotation.from_rotvec(angle[:,None]*axis)
                rows[n][1] = (rot*Rotation.from_quat(rows[n][1])).as_quat()
            a,b,c = [world[n][:3,3] for n in (thigh,shin,foot)]
            ankle = a+Rotation.from_euler('x',swing).apply(b-a)
            ankle += Rotation.from_euler('x',swing+knee).apply(c-b)
            soles.append(ankle[:,1]-c[1])
        bob = -np.minimum(*soles)+.09*np.cos(2*np.pi*phase)**4
        rows['Hip'][0][:,1] += bob
    else:
        # Resample each species' gait without importing the gun swing.
        source = U/f'infantry_{s}'/f'lok_infantry_{s}_move.anim'
        info, samples = G.read(source.read_bytes())[2]
        length = int(info[1]['sa'][0])
        ix = (phase%1)*(length-1)
        lo = ix.astype(int)
        frac = (ix-lo)[:,None]
        for k, field in enumerate(('t','q')):
            names = [n for n,a,_ in info[2] if field in a['sa'][0]]
            data = samples[1][field].reshape(length,len(names),3+k)
            for n, values in zip(names,data.swapaxes(0,1)):
                v = values[lo]*(1-frac)+values[lo+1]*frac
                if n.lower().startswith(('leg','shin')):
                    rows[n][k] = v if not k else Rotation.from_quat(v).as_quat()
                elif not k and n == dict(kronk='thorax', puffian='torso').get(s,'root'):
                    bob = v[:,1]-rows[n][0][:,1]
                    if s != 'kronk':
                        rows[n][0][:,1] += bob

    # Move the gripping limbs together. Stabilise aim at launch and at impact.
    tops = {'human':['back_mid'], 'puffian':['ArmUR1','ArmUL1','head'],
            'kronk':[n for n in rows if n!='root' and not n.startswith('leg_')]}
    grip = world['Right_Hand_node'][:3,3]
    kick = np.interp(frames,[0,7,9,12,16,96],[0,0,1,.32,0,0])
    pitch = Rotation.from_euler('x',np.radians(1.05)*kick)
    correction = np.interp(frames,[0,7,23,96],[bob[0],bob[7],bob[23],bob[0]])
    delta = grip-pitch.apply(grip)
    delta[:,1] -= correction
    if s == 'kronk':
        delta[:,1] += bob
    delta[:,2] += .095*kick
    for n in tops.get(s,['torso']):
        pos = world[n][:3,3]
        rows[n][0] += (pitch.apply(pos)+delta-pos)@basis(n)
        turn = Rotation.from_matrix(basis(n))
        rows[n][1] = (turn.inv()*pitch*turn*Rotation.from_quat(rows[n][1])).as_quat()
    for n,(t,q,size) in rows.items():
        assert np.allclose(t[0],t[-1]) and np.allclose(q[0],q[-1]), n
    return G.clip_file([(n,*v) for n,v in rows.items()],97,fps)


def launcher(s, scale):
    bones, world = pose(s)
    hand = world['Right_Hand_node']
    # Pitch the tube so the existing animated rocket and impact locator hit ground together.
    rpg = G.read((U/'weapons/lok_rpg7.mesh').read_bytes())
    point = G.sub(G.sub(rpg,'locator')[0],'impact_fire')[0][1]['p']
    size = np.linalg.norm(hand[:3, 0])
    angle = np.arctan2(-point[1],-point[2])-np.arcsin(hand[1,3]/(size*np.linalg.norm(point[1:])))
    hand[:3,:3] = size*Rotation.from_euler('x',angle).as_matrix()
    hit = hand@np.r_[point,1]
    shift = -TARGET/scale-hit[2]
    assert shift > 0 and abs(hit[1]) < .001
    print(s, 'back', round(shift*scale,2), 'impact', round((hit[2]+shift)*scale,2))
    tracks = []
    for n, (_, d, _) in bones.items():
        m = world[n].copy()
        if 'pa' in d:
            m = np.linalg.solve(world[list(bones)[d['pa'][0]]],m)
        else:
            m[2,3] += shift
        size = np.linalg.norm(m[:3,0])
        t = np.tile(m[:3,3],(97,1))
        q = Rotation.from_matrix(m[:3,:3]/size)
        if n == 'head':
            q = q*Rotation.from_euler('x',.007*np.sin(np.linspace(0,2*np.pi,97)))
        else:
            q = Rotation.from_quat(np.tile(q.as_quat(),(97,1)))
        tracks.append((n,t,q.as_quat(),size))
    stem = f'lok_infantry_{s}'
    folder = U/f'infantry_{s}'
    key = stem+'_rpg'
    put(folder/(key+'.anim'), G.clip_file(tracks,97,30))
    path = folder/(stem+'.asset')
    text = path.read_text() if path.exists() else ''
    put(folder/(key+'_run.anim'),run_clip(s,bones,world,tracks))
    for clip in (key,key+'_run'):
        row = f'animation = {{ name = "{clip}" file = "{clip}.anim" }}'
        if row not in text:
            text += row+'\n'
    put(path,text)


def bind_meshes():
    rigs = {'generic_western_european_mg_infantry_mesh':'human'}
    for path in E.glob('z_lok_infantry*.asset'):
        for block in L.blocks(path.read_text(), 'entity'):
            if 'clone = "anti_tank_entity"' in block:
                rigs[L.value(block,'pdxmesh')] = 'human'
    for s in SCALE:
        if s != 'human':
            rigs[f'lok_infantry_{s}_mesh'] = s
    rigs['lok_infantry_kronk_grey_mesh'] = 'kronk'
    for path in [E/'infantry.gfx', *E.glob('z_lok_infantry*.gfx')]:
        text = path.read_text()
        for block in L.blocks(text,'pdxmesh'):
            name = L.value(block,'name')
            if name in rigs:
                rig = rigs.pop(name)
                for action, suffix in [('aim',''),('run','_run')]:
                    row = f'animation = {{ id = "lok_rpg_{action}" type = "lok_infantry_{rig}_rpg{suffix}" }}'
                    if row not in block:
                        assert f'id = "lok_rpg_{action}"' not in block
                        updated = block.replace('animation = {',row+'\n\t\tanimation = {',1)
                        text = text.replace(block,updated)
                        block = updated
        if text != path.read_text():
            put(path,text)
    assert not rigs, rigs


def rpg(base, name):
    text = base.replace(L.value(base,'name')+'"',name+'"',1)
    for state in L.blocks(base,'state'):
        if L.value(state,'name') in STATES:
            action = 'run' if L.value(state,'name') == 'attack' else 'aim'
            text = text.replace(state,'state = { name = "'+L.value(state,'name')+'" animation = "lok_rpg_'+action+'" animation_blend_time = 0 }')
    return re.sub(r'Right_Hand_node = "[^"]+"','Right_Hand_node = "lok_rpg7_entity"',text)


def kronk():
    # Keep events on the 24 fps body timeline. The attached guns are silent meshes.
    path = U/'infantry_kronk/lok_infantry_kronk.mesh'
    for clip in path.parent.glob('lok_infantry_kronk_*.anim'):
        data = G.read(clip.read_bytes())
        info, samples = data[2]
        if '_transport_' in clip.name:
            # Keep escorts at the same distance from the vehicle after scaling.
            root = info[2][0][1]
            assert 't' not in root['sa'][0]
            root['t'] = np.array([3.85/SCALE['kronk'],0.,0.])
            put(clip,G.write(data))
        if clip.stem.endswith(('_attack','_charge_mg_shoot')):
            assert info[1]['fps'][0] == 24 and info[2][-1][0] == 'Right_Hand_node'
            pitch = samples[1]['q'].reshape(37,-1,4)[:,-1,0]
            assert tuple(np.flatnonzero(np.diff(pitch)>.02)+1) == SHOTS, clip
    mesh = G.read(path.read_bytes())
    loc = G.sub(mesh,'locator')[0][2]
    loc[:] = [l for l in loc if not l[0].startswith('lok_kronk_muzzle_')]
    rows = []
    for gun in GUNS:
        weapon = G.read((U/f'weapons/lok_{gun}.mesh').read_bytes())
        d = G.sub(G.sub(weapon,'locator')[0],'muzzle')[0][1].copy()
        d['pa'] = ['Right_Hand_node']
        loc.append(['lok_kronk_muzzle_'+gun,d,[]])
        rows.append(f'entity = {{ name = "lok_{gun}_kronk_right_entity" pdxmesh = "lok_{gun}_mesh" }}')
    put(path,G.write(mesh))
    return rows


def armed(base, name, gun):
    text = base.replace(L.value(base,'name')+'"',name+'"',1)
    text = text.replace('scale = 1.0','scale = 0.8')
    text = re.sub(r'Right_Hand_node = "[^"]+"',f'Right_Hand_node = "lok_{gun}_kronk_right_entity"',text)
    for state in L.blocks(base,'state'):
        action = L.value(state,'name')
        if action in STATES:
            clip = 'charge_mg_shoot' if action == 'attack' else 'attack'
            rows = [f'state = {{ name = "{action}" animation = "{clip}" animation_blend_time = 0']
            for shot in SHOTS:
                rows.append(f'\t\tevent = {{ time = {shot/24:g} node = "lok_kronk_muzzle_{gun}" particle = "rifle_muzzle_particle" keep_particle = yes light = "muzzle_flash" sound = {{ soundeffect = infantry_rifle_attack }} }}')
            text = text.replace(state,'\n'.join(rows)+'\n\t}')
    return text


def entities():
    path = E/'units_artillery.asset'
    text = path.read_text()
    base = next(b for b in L.blocks(text,'entity') if L.value(b,'name') == 'anti_tank_entity')
    text = text.replace(base,rpg(base,'anti_tank_entity'))
    # Both poses use the same launch and impact locators.
    start = text.index('name = "lok_rpg7_entity"')
    end = text.index('name = "anti_tank_entity"',start)
    put(path,text[:start]+text[start:end].replace('"crouch"','"fire"').replace('"impact_crouch"','"impact_fire"')+text[end:])
    for s in ('vasmar','nekeox','puffian','kronk'):
        path = E/f'z_lok_infantry_{s}.asset'
        text = path.read_text()
        blocks = {L.value(b,'name'):b for b in L.blocks(text,'entity')}
        if s == 'kronk':
            rows = kronk()
            for prefix in ('lok_infantry_kronk_', 'lok_infantry_kronk_grey_'):
                base = blocks[prefix+'entity']
                for gun in GUNS:
                    name = prefix+('' if gun=='m16' else gun+'_')+'entity'
                    rows.append(armed(base,name,gun))
                rows.append(rpg(armed(base,prefix+'entity','m16'),prefix+'anti_tank_entity'))
                rows.append(blocks[prefix+'transport_entity'])
                rows.append(f'entity = {{ clone = "{prefix}coilgun_entity" name = "{prefix}transport_coilgun_entity" pdxmesh = "{prefix}transport_mesh" }}')
            text = '\n'.join(rows)+'\n\n'+text[text.index('# Generated by'):]
        else:
            name = f'lok_infantry_{s}_anti_tank_entity'
            text = text.replace(blocks[name],rpg(blocks[f'lok_infantry_{s}_entity'],name))
        put(path,text)


def install():
    for s, scale in SCALE.items():
        launcher(s,scale)
    bind_meshes()
    entities()


if __name__ == '__main__':
    install()
