"""Gives every Muno and Xenon state exactly one mineral resource (deterministic, seeded by state id).

Muno: metals and fissiles, no fossil fuels. Xenon: the same plus oil.
Each state picks one resource by weight, then an amount in [min, max] (the doubled ranges the
user asked for on 2026-11-29). Any existing resources block in a moon state is replaced.
Dry run by default; --apply writes. Run from the mod root.
"""
import csv, glob, os, random, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from pdx import read, write, balance

# resource: (weight, min, max)
TABLE = {
    'muno': {'steel': (25, 12, 36), 'aluminium': (15, 8, 24), 'tungsten': (12, 8, 24),
             'chromium': (15, 10, 30), 'fissiles': (8, 6, 20)},
    'xenon': {'oil': (20, 12, 32), 'steel': (20, 10, 30), 'aluminium': (15, 8, 24),
              'tungsten': (15, 8, 24), 'chromium': (12, 10, 30), 'fissiles': (6, 6, 20)},
}

cont = {}
for r in list(csv.reader(open('map/definition.csv', encoding='utf-8', errors='replace'), delimiter=';'))[1:]:
    if len(r) > 7 and r[0].isdigit():
        cont[int(r[0])] = r[7]

apply = '--apply' in sys.argv
totals = {'muno': {}, 'xenon': {}}
counts = {'muno': 0, 'xenon': 0}
for f in sorted(glob.glob('history/states/*.txt')):
    t, b, c = read(f)
    m = re.search(r'provinces\s*=\s*\{([^}]*)\}', t)
    if not m:
        continue
    cs = {cont.get(int(p)) for p in m.group(1).split()}
    moon = 'muno' if cs == {'13'} else 'xenon' if cs == {'14'} else None
    if not moon:
        continue
    sid = int(re.search(r'\bid\s*=\s*(\d+)', t).group(1))
    rng = random.Random(9000 + sid)
    names = list(TABLE[moon])
    res = rng.choices(names, weights=[TABLE[moon][n][0] for n in names])[0]
    amount = rng.randint(TABLE[moon][res][1], TABLE[moon][res][2])
    totals[moon][res] = totals[moon].get(res, 0) + amount
    counts[moon] += 1
    # drop any existing resources block, then insert the single deposit after state_category
    t2 = re.sub(r'^[ \t]*resources\s*=\s*\{[^}]*\}[ \t]*\n', '', t, flags=re.M)
    cat = re.search(r'^([ \t]*)state_category\s*=[^\n]*\n', t2, re.M)
    ind = cat.group(1) or '\t'
    block = '%sresources = {\n%s\t%s = %d.0\n%s}\n' % (ind, ind, res, amount, ind)
    t2 = t2[:cat.end()] + block + t2[cat.end():]
    assert balance(t2) == balance(t)
    if apply and t2 != t:
        write(f, t2, b, c)
print('states:', counts, '(applied)' if apply else '(dry run)')
for moon in totals:
    print(moon, dict(sorted(totals[moon].items())))
