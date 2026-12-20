"""Static checks for the OLC change. Run from the mod root."""
import re, glob, os, sys, subprocess
sys.path.insert(0, os.path.dirname(__file__))
from pdx import balance

GAME = r'C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV'
problems = []
def bad(msg): problems.append(msg)

def text(p):
    return open(p, encoding='utf-8-sig', errors='replace').read()

def strip_comments(t):
    out = []
    for line in t.split('\n'):
        in_str = False; cut = len(line)
        for i, ch in enumerate(line):
            if ch == '"': in_str = not in_str
            elif ch == '#' and not in_str: cut = i; break
        out.append(line[:cut])
    return '\n'.join(out)

new_files = ['common/script_constants/lok_olc_constants.txt', 'common/modifier_definitions/lok_olc_modifier_definitions.txt',
             'common/dynamic_modifiers/lok_olc_dynamic_modifiers.txt', 'common/scripted_triggers/lok_olc_triggers.txt',
             'common/scripted_effects/lok_olc_effects.txt', 'common/scripted_guis/lok_olc_guis.txt',
             'interface/lok_olc.gui', 'interface/lok_olc.gfx', 'events/lok_olc_events.txt',
             'interface/lok_state_actions.gui', 'common/scripted_triggers/lok_state_actions_triggers.txt',
             'common/scripted_effects/lok_state_actions_effects.txt',
             'common/scripted_localisation/lok_olc_scripted_loc.txt',
             'common/scripted_effects/lok_ott_effects.txt', 'common/scripted_triggers/lok_ott_triggers.txt']
changed = subprocess.run(['git', 'diff', '--name-only'], capture_output=True, text=True).stdout.split('\n')
check_files = [f for f in set(new_files + changed) if f and os.path.exists(f) and f.endswith(('.txt', '.gui', '.gfx'))]

# 1. brace balance
for f in check_files:
    b = balance(text(f))
    if b != 0: bad('unbalanced braces (%d): %s' % (b, f))

# definitions
effects, triggers = set(), set()
for f in glob.glob('common/scripted_effects/*.txt'):
    effects |= set(re.findall(r'^([A-Za-z_][\w]*) = \{', strip_comments(text(f)), re.M))
for f in glob.glob('common/scripted_triggers/*.txt'):
    triggers |= set(re.findall(r'^([A-Za-z_][\w]*) = \{', strip_comments(text(f)), re.M))

# 2. calls of lok_olc / lok_* scripted effects and triggers in new + changed files
names = set()
for f in check_files:
    t = strip_comments(text(f))
    for n in re.findall(r'\b(lok_[a-z_0-9]+) = yes', t):
        names.add((n, f))
for n, f in sorted(names):
    if n not in effects and n not in triggers:
        bad('undefined scripted effect/trigger %s in %s' % (n, f))

# 3. constants
const_keys = set(re.findall(r'^\t(\w+) = ', text('common/script_constants/lok_olc_constants.txt'), re.M))
for f in check_files:
    for k in re.findall(r'constant:lok_olc\.(\w+)', strip_comments(text(f))):
        if k not in const_keys: bad('missing constant %s (%s)' % (k, f))
for k in const_keys:
    if re.search(r'\d', k): bad('constant key with digit: %s' % k)

# 4. localisation keys
loc = {}
for f in glob.glob('localisation/**/*.yml', recursive=True):
    for m in re.finditer(r'^\s*([A-Za-z0-9_.\-]+):\d*\s*"(.*)"', text(f), re.M):
        loc.setdefault(m.group(1), m.group(2))
need = set()
gui = strip_comments(text('interface/lok_olc.gui'))
sa_gui = strip_comments(text('interface/lok_state_actions.gui'))
need |= set(re.findall(r'(?:text|pdx_tooltip|buttonText) = "([^"]+)"', gui + sa_gui))
need |= set(re.findall(r'localization_key = "?([\w.]+)', strip_comments(text('common/scripted_localisation/lok_olc_scripted_loc.txt'))))
need.add('olc_texticon') if False else None
ev = strip_comments(text('events/lok_olc_events.txt'))
need |= set(re.findall(r'(?:title|desc|name) = (lok_olc\.\d+\.\w)', ev))
for f in check_files:
    need |= set(re.findall(r'custom_effect_tooltip = ([\w.]+)', strip_comments(text(f))))
need |= set(re.findall(r'^(\w+) = \{', strip_comments(text('common/modifier_definitions/lok_olc_modifier_definitions.txt')), re.M))
need |= set(re.findall(r'^(\w+) = \{', strip_comments(text('common/dynamic_modifiers/lok_olc_dynamic_modifiers.txt')), re.M))
need |= {'sp_lok_orbital_rocketry',
         'LOK_SP_ORBITAL_ROCKETRY_DESC', 'LOK_SP_ORBITAL_ROCKETRY_OUTPUT_TT', 'orbital_logistics_short'}
for k in sorted(need):
    if k not in loc: bad('missing loc key %s' % k)
# $key$ references inside our loc
ours = text('localisation/english/lok_olc_l_english.yml') + text('localisation/english/replace/LOK_special_projects_l_english.yml')
for k in set(re.findall(r'\$([A-Za-z_][\w]*)\$', ours)):
    if k not in loc: bad('loc references unknown $%s$' % k)
# lok_ variables shown in our loc must be written somewhere in script
script_all = ''.join(strip_comments(text(f)) for f in ['common/scripted_effects/lok_olc_effects.txt', 'common/scripted_effects/lok_ott_effects.txt'])
for v in set(re.findall(r'\[\?(?:ROOT|THIS)\.(lok_[a-z_0-9]+?)(?:_@ROOT)?(?:\^num)?\|', text('localisation/english/lok_olc_l_english.yml'))):
    if not re.search(r'\b%s(_@ROOT)?\b' % re.escape(v), script_all) and v not in ('lok_colony_targets', 'lok_colonizers'):
        bad('loc shows variable never written: %s' % v)

# 5. sprites used in our GUI exist
sprites = set()
for d in ['interface', os.path.join(GAME, 'interface')]:
    for f in glob.glob(os.path.join(d, '*.gfx')):
        sprites |= set(re.findall(r'name\s*=\s*"?(GFX_\w+)', text(f)))
for s in set(re.findall(r'(?:quadTextureSprite|spriteType) = "(GFX_\w+)"', gui + sa_gui)) | {'GFX_olc_texticon'}:
    if s not in sprites: bad('missing sprite %s' % s)
for tf in re.findall(r'texturefile = "([^"]+)"', text('interface/lok_olc.gfx')):
    if not os.path.exists(tf): bad('missing texture %s' % tf)
for tf in re.findall(r'texturefile = "([^"]+)"', text('interface/LOK_special_project_icons.gfx')):
    if not os.path.exists(tf) and not os.path.exists(os.path.join(GAME, tf)): bad('missing texture %s' % tf)

# 6. removed identifiers must not be referenced by script anywhere
removed = ['calculate_orbital_logistics_capacity', 'attrition_space_rockets', 'damage_muno_colonies', 'damage_xenon_colonies',
           'calculate_muno_colonies_stats', 'calculate_xenon_colonies_stats', 'calculate_all_space_colonies_stats',
           'calculate_flusion_mission_success_odds', 'calculate_muno_mission_success_odds', 'calculate_xenon_mission_success_odds',
           'lok_orbital_logistics_extra', 'orbital_logistics_spare', 'space_exp', 'muno_exp', 'xenon_exp', 'flusion_exp',
           'experimental_rockets', 'rocket_engines', 'light_chemical_rocket', 'heavy_chemical_rocket', 'improved_rocket_engines',
           'reusable_light_chemical_rocket', 'reusable_heavy_chemical_rocket', 'advanced_rocket_engines', 'nerva_heavy_rocket',
           'lok_reusable_heavy_chemical_rocket_0', 'space_folder', 'lok_space_state_surveyed_by', 'LOK_space']
for f in glob.glob('common/**/*.txt', recursive=True) + glob.glob('events/*.txt') + glob.glob('history/**/*.txt', recursive=True) + glob.glob('interface/*.gui'):
    t = strip_comments(text(f))
    for r in removed:
        if re.search(r'\b%s' % re.escape(r), t):
            bad('reference to removed %s in %s' % (r, f))

# 7. targeted var spelling
for f in check_files:
    for m in re.findall(r'\w+@ROOT', strip_comments(text(f))):
        if not m.endswith('_@ROOT') and 'modifier@' not in m: bad('odd targeted name %s in %s' % (m, f))

# 8. scripted GUI element references vs GUI files
for sg_file, gui_text in [('common/scripted_guis/lok_olc_guis.txt', gui),
                          ('common/scripted_guis/lok_state_view_stuff.txt', sa_gui)]:
    sg = text(sg_file)
    if 'state_view' in sg_file:
        i = sg.index('\tlok_state_actions = {'); sg = sg[i:sg.index('\n\t}', i)]
    els = set(re.findall(r'name = "([^"]+)"', gui_text))
    refs = re.findall(r'^\t\t\t(\w+?)_(?:click|shift_click|right_click|visible|click_enabled) = \{', sg, re.M)
    refs += re.findall(r'^\t\t\t(\w+) = \{ frame', sg, re.M)
    for r in sorted(set(refs) - els):
        if r != 'lok_olc_reason_projects':   # commented out in the GUI on purpose
            bad('%s references missing element %s' % (sg_file, r))
    for btn in re.findall(r'buttonType = \{\s*name = "([^"]+)"', gui_text):
        if btn + '_click' not in sg: bad('button without click effect: %s' % btn)
# 9. text icon used in loc must be a defined sprite
if '\u00a3olc_texticon\u00a3' in text('localisation/english/lok_olc_l_english.yml') and 'GFX_olc_texticon' not in sprites:
    bad('GFX_olc_texticon not defined')

print('\n'.join(problems) if problems else 'ALL CHECKS PASSED')
print('checked files:', len(check_files))
