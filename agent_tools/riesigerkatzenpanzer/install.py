"""Write the Riesigerkatzenpanzer into the mod folder and check every reference. python install.py WORK, after rig.py. See README.md."""
import sys,json,re,shutil,subprocess
from pathlib import Path
S=Path(sys.argv[1]);HERE=Path(__file__).resolve().parent;sys.path[:0]=[str(HERE),str(HERE.parent)];import effects as fx,unit_layout as L
V=Path("C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV");N='lok_riesigerkatzenpanzer';O=L.ROOT;U=L.UNITS/'riesigerkatzenpanzer';E=L.ENTITIES;PT=O/'gfx/particles/vehicles'
for d in(U,E,PT): d.mkdir(parents=True,exist_ok=True)
for old in PT.glob('lok_riesiger_*.asset'): old.unlink()   # effects that were renamed or dropped
rig=json.load(open(S/'out/rig.json'));put=lambda p,t:p.write_bytes(t.replace('\r\n','\n').replace('\n','\r\n').encode())
for n in[N+'.mesh']+[f'{N}_{c}.anim' for c in('idle','move','attack')]: shutil.copy(S/'out'/n,U/n)
subprocess.run(['magick',str(S/'out'/(N+'.png')),'-alpha','off','-define','dds:compression=dxt1','-define','dds:mipmaps=11',str(U/(N+'_grey.dds'))],check=True)
put(U/(N+'.asset'),''.join(f'animation = {{\n\tname = "{N}_{c}"\n\tfile = "{N}_{c}.anim"\n}}\n' for c in('idle','move','attack')))
for n in fx.FX: put(PT/f'lok_riesiger_{n}.asset',fx.asset(n,rig['size']))
g=['objectTypes = {','\tpdxmesh = {',f'\t\tname = "{N}_mesh"',f'\t\tfile = "gfx/models/units/riesigerkatzenpanzer/{N}.mesh"','']+[f'\t\tanimation = {{ id = "{c}" type = "{N}_{c}" }}' for c in('idle','move','attack')]+[x for i,(d,n_,s_,sh) in enumerate(((N+'_grey.dds','fleet_normal.dds','fleet_spec.dds','PdxMeshAdvanced'),('treads_big_diffuse.dds','treads_big_normal.dds','treads_big_specular.dds','PdxMeshAdvancedAnim'))) for x in('\t\tmeshsettings = {','\t\t\tname = "riesigerkatzenpanzerShape"',f'\t\t\tindex = {i}',f'\t\t\ttexture_diffuse = "{d}"',f'\t\t\ttexture_normal = "{n_}"',f'\t\t\ttexture_specular = "{s_}"',f'\t\t\tshader = "{sh}"','\t\t}')]+['\t\tscale = 1.0','\t}','']
for n in fx.FX: g+=['\tpdxparticle = {',f'\t\tname = "lok_riesiger_{n}_particle"',f'\t\ttype = "lok_riesiger_{n}_file"','\t\tscale = 1','\t}']
put(E/f'z_{N}.gfx','\n'.join(g+['}','']))
def ev(t,node,e,snd=None,loop=False):
    s=f'\t\tevent = {{ time = {t:g} node = "fx_{node}" particle = "lok_riesiger_{e}_particle" '+('keep_particle = no trigger_once = yes' if loop else 'keep_particle = yes')
    if e in('gun','sturmer_flash'): s+=' light = "mg_muzzle_flash"'
    return s+(f' sound = {{ soundeffect = "{snd}" }}' if snd else '')+' }'
loops=lambda *a:[f'\t\tevent = {{ trigger_once = yes sound = {{ soundeffect = "{x}" }} }}' for x in a]
fight=[ev(*e) for e in fx.timeline(rig)];drive=[ev(0,n,e,loop=True) for n,e in fx.MOVE]+loops('lok_riesigerkatzenpanzer_move')
a=['# Riesigerkatzenpanzer: model, clips and effects come from agent_tools/riesigerkatzenpanzer/install.py. Edit effects.py or rig.py there and run it again.','entity = {','\tname = "ultra_heavy_armor_entity"',f'\tpdxmesh = "{N}_mesh"','\tscale = 1.0','']
for st,cl,body in(('idle','idle',loops('land_cruiser_idle_engine_loop')),('training','idle',[]),('move','move',drive),('retreat','move',drive),('attack','attack',fight),('defend','attack',fight),('support_attack','attack',fight)):
    a+=[f'\tstate = {{\n\t\tname = "{st}" animation = "{cl}" animation_blend_time = 0 animation_speed = 1.0']+body+['\t}']
a+=['\tgame_data = {','\t\ttexture_anim_speed = 0.2','\t}','}','']
put(E/f'z_{N}.asset','\n'.join(a))
MINE=[*U.iterdir(),E/f'z_{N}.gfx',E/f'z_{N}.asset',*PT.glob('lok_riesiger_*.asset')]
# --- checks
txt={p:p.read_bytes() for p in MINE if p.suffix in('.gfx','.asset')};bad=[]
for p,b in txt.items():
    t=re.sub('#.*','',b.decode());bad+=[f'braces {p.name}'] if t.count('{')!=t.count('}') else [];bad+=[f'line ends {p.name}'] if b.count(b'\n')!=b.count(b'\r\n') else []
al='\n'.join(b.decode() for b in txt.values());ent=txt[E/f'z_{N}.asset'].decode();gf=txt[E/f'z_{N}.gfx'].decode()
bad+=[f'node {n}' for n in set(re.findall('node = "(.*?)"',ent)) if n[:3]!='fx_' or n[3:] not in rig['loc']]
bad+=[f'particle {n}' for n in set(re.findall('particle = "(.*?)"',ent)) if f'name = "{n}"' not in gf]
bad+=[f'type {n}' for n in set(re.findall(r'type = "(\w+)"',gf)) if f'name="{n}"' not in al and f'name = "{n}"' not in al]
bad+=[f'texture {n}' for n in set(re.findall('file="(.*?dds)"',al)) if not (V/n).exists() and not (O/n).exists()]
snd=''.join(p.read_text('utf8','ignore') for r_ in(V,O) for p in (r_/'sound').rglob('*.asset'));bad+=[f'sound {n}' for n in set(re.findall('soundeffect = "(.*?)"',ent)) if not re.search(rf'name\s*=\s*"?{n}\b',snd)]
bad+=[f'late {t}' for t in map(float,re.findall(r'time = ([\d.]+)',ent)) if t>=rig['loop']]
bad+=[f'name taken {n}' for n in(f'{N}_mesh',) for p in E.glob('*') if p not in MINE and n in p.read_text('utf8','ignore')]
print('INSTALLED',len(MINE),'files',round(sum(x.stat().st_size for x in MINE)/1e6,1),'MB; events',len(fight),'; problems:',bad or 'none');sys.exit(bool(bad))
