"""Particle effects of the armored blimp carrier: the Riesigerkatzenpanzer's, resized. Used for the game's files and for the preview."""
import copy, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'riesigerkatzenpanzer'))
import effects as R
CURVES, FORCES = R.CURVES, R.FORCES
FX = {}
for name, source, size in (('gun', 'gun', .7), ('side_gun', 'side_gun', .95), ('flak', 'airburst', .36), ('aircraft', 'aircraft', .72), ('rocket', 'rocket', .72), ('impact', 'impact', .8)):
    FX[name] = copy.deepcopy(R.FX[source])
    for p in FX[name]:
        for k in ('vel', 'size', 'pos'): p[k] = tuple(v * size for v in p[k])
        assert not p['box'] and not p['ball']
for p in FX['aircraft']:
    if p['name'] == 'rounds': p['life'] = (.75, .06)   # planes fire from further away than the Riesiger's
def asset(name):
    old = R.FX.get(name); R.FX[name] = FX[name]
    try: return R.asset(name, 1.).replace('lok_riesiger_', 'lok_blimp_')
    finally:
        if old is None: del R.FX[name]
        else: R.FX[name] = old
