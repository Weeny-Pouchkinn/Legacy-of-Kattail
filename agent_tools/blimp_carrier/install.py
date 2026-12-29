"""Write the armored blimp carrier into the mod folder and check every reference. python install.py WORK, after rig.py. See README.md."""
import sys, json, re, shutil
from pathlib import Path
S = Path(sys.argv[1]); HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parent), str(HERE)]
import blimp_effects as fx
O = HERE.parents[1]; V = Path("C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV"); N = 'lok_armored_blimp_carrier'
U, E, PT = O / 'gfx/models/units/armored_blimp_carrier', O / 'gfx/entities', O / 'gfx/particles/vehicles'
rig = json.load(open(S / 'rig.json')); put = lambda p, t: p.write_bytes(t.replace('\r\n', '\n').replace('\n', '\r\n').encode())
for old in PT.glob('lok_blimp_*.asset'): old.unlink()
for f in (f'{N}.mesh', f'{N}_idle.anim', f'{N}_attack.anim'): shutil.copy(S / f, U / f)
put(U / f'{N}.asset', ''.join(f'animation = {{\n\tname = "{N}_{c}"\n\tfile = "{N}_{c}.anim"\n}}\n' for c in ('idle', 'attack')))
for n in fx.FX: put(PT / f'lok_blimp_{n}.asset', fx.asset(n))
g = ['objectTypes = {', '\tpdxmesh = {', f'\t\tname = "{N}_mesh"', f'\t\tfile = "gfx/models/units/armored_blimp_carrier/{N}.mesh"'] + [f'\t\tanimation = {{ id = "{c}" type = "{N}_{c}" }}' for c in ('idle', 'attack')] + ['\t\tscale = 1.0', '\t}']
for n in fx.FX: g += ['', '\tpdxparticle = {', f'\t\tname = "lok_blimp_{n}_particle"', f'\t\ttype = "lok_blimp_{n}_file"', '\t\tscale = 1', '\t}']
put(E / 'z_lok_armored_blimp_carrier.gfx', '\n'.join(g + ['}', '']))
def ev(t, node, e, snd): return f'\t\tevent = {{ time = {t:g} node = "fx_{node}" particle = "lok_blimp_{e}_particle" keep_particle = yes' + (' light = "mg_muzzle_flash"' if e == 'gun' else '') + (f' sound = {{ soundeffect = "{snd}" }}' if snd else '') + ' }'
fight = [ev(*e) for e in rig['events']]; ENGINES = 'lok_blimp_carrier_engines'; SOUND = O / 'sound/lok_blimp_carrier'; cruise = [f'\t\tevent = {{ trigger_once = yes sound = {{ soundeffect = "{x}" }} }}' for x in ('lok_blimp_carrier_departure', ENGINES)]
a = ['# Armored blimp carrier: model, clips and effects come from agent_tools/blimp_carrier. Edit rig.py or blimp_effects.py there and run install.py again.', 'entity = {', '\tname = "armored_blimp_carrier_entity"', f'\tpdxmesh = "{N}_mesh"', '\tscale = 1.0', '']
for st, cl in (('idle', 'idle'), ('training', 'idle'), ('move', 'idle'), ('retreat', 'idle'), ('attack', 'attack'), ('defend', 'attack'), ('support_attack', 'attack')):
    a += [f'\tstate = {{\n\t\tname = "{st}" animation = "{cl}" animation_blend_time = 0 animation_speed = 1.0'] + (fight if cl == 'attack' else cruise if st in ('move', 'retreat') else []) + ['\t}']
put(E / 'z_lok_armored_blimp_carrier.asset', '\n'.join(a + ['}', '']))
MINE = [U / f'{N}.asset', E / 'z_lok_armored_blimp_carrier.gfx', E / 'z_lok_armored_blimp_carrier.asset', *PT.glob('lok_blimp_*.asset')]
# --- checks
txt = {p: p.read_bytes() for p in MINE}; bad = []
for p, b in txt.items():
    t = re.sub('#.*', '', b.decode()); bad += [f'braces {p.name}'] * (t.count('{') != t.count('}')) + [f'line ends {p.name}'] * (b.count(b'\n') != b.count(b'\r\n'))
al = '\n'.join(b.decode() for b in txt.values()); ent = txt[E / 'z_lok_armored_blimp_carrier.asset'].decode(); gf = txt[E / 'z_lok_armored_blimp_carrier.gfx'].decode(); mesh = (U / f'{N}.mesh').read_bytes()
bad += [f'node {n}' for n in set(re.findall('node = "(.*?)"', ent)) if n[3:] not in rig['loc'] or n.encode() + b'\0' not in mesh]
bad += [f'particle {n}' for n in set(re.findall('particle = "(.*?)"', ent)) if f'name = "{n}"' not in gf]
bad += [f'type {n}' for n in set(re.findall(r'type = "(\w+)"', gf)) if f'name="{n}"' not in al and f'name = "{n}"' not in al]
bad += [f'texture {n}' for n in set(re.findall('file="(.*?dds)"', al)) if not (V / n).exists() and not (O / n).exists()]
bad += [f'mesh texture {n}' for n in {x.decode() for x in re.findall(rb'[\w]+\.dds', mesh)} if len(list((O / 'gfx/models').rglob(n))) != 1]
snd = ''.join(p.read_text('utf8', 'ignore') for p in (V / 'sound').rglob('*.asset')) + (SOUND / 'lok_blimp_carrier_sounds.asset').read_text('utf8'); bad += [f'sound file {n}' for n in re.findall('file = "(.*?)"', (SOUND / 'lok_blimp_carrier_sounds.asset').read_text('utf8')) if not (SOUND / n).exists()]; bad += [f'sound {n}' for n in set(re.findall('soundeffect = "(.*?)"', ent)) if not re.search(rf'name\s*=\s*"?{n}\b', snd)]
bad += [f'late {t}' for t in map(float, re.findall(r'time = ([\d.]+)', ent)) if t >= rig['loop']]
unit = (O / 'common/units/armored_blimp_carrier.txt').read_text('utf8'); bad += ['unit sprite'] * (not re.search(r'sprite = armored_blimp_carrier\b', unit))
bad += [f'defined twice {n}' for n in ('armored_blimp_carrier_entity', f'{N}_mesh') for p in E.glob('*') if p not in MINE and f'"{n}"' in p.read_text('utf8', 'ignore')]
bad += ['compressor by name: the game drops the rest of the file'] * ('compressor = master' in (SOUND / 'lok_blimp_carrier_sounds.asset').read_text('utf8'))
print('INSTALLED events', len(fight), '; problems:', bad or 'none'); sys.exit(bool(bad))
