"""Bones, planes, muzzle points and clips of the armored blimp carrier. python rig.py WORK, from the mod root. See README.md.
Model space in game units: x forward, y left, z up. Game: x left, y up, -z forward."""
import sys, json
from math import sin, cos, pi, radians
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import install_ships as I, install_aircraft as A, vehicle_camo as V
NAME = 'lok_armored_blimp_carrier'; FPS = 20
SCALE, HEIGHT = 1.8, 4.8          # 17.5 units long, for about 300 m. It was 1.6 before; the height is still the first model's
LOOP, CALM, BOB = 24., 6., .24    # attack and idle length, and how far it floats up and down (one wave each 6 seconds)
FIGHT_BACK = 4.5                  # how far it pulls back to fight, like the Riesigerkatzenpanzer. Everything below is measured from the carrier, so the enemy is this much further ahead
PLANE = .85                       # length of a plane: as large as two side by side on the runway allow
G = np.array([[0, 1, 0], [0, 0, 1], [-1, 0, 0.]])
zero, I3, Z, Y = np.zeros(3), np.eye(3), np.array([0, 0, 1.]), np.array([0, 1., 0])
DECK, END = HEIGHT + 1.291 * SCALE, 4.75 * SCALE
# ---------------- meshes
def sections(path):
    out = []
    for r in I.records(Path(path)):
        if len(r) == 4 and r[2] != 's':
            if r[1] == 'p': out.append({})
            n = dict(p=3, n=3, ta=4, u0=2, tri=3).get(r[1])
            if n and out: out[-1][r[1]] = r[3].reshape(-1, n)
    return out
hull = sections('agent_tools/model_sources/armored_blimp_carrier/blimp_carrier.mesh')
raw = [dict(s) for s in hull]
plane = sections('gfx/models/units/heavy_fighter/lok_heavy_fighter.mesh')[0]
for s in hull: s['p'] = (s['p'] * SCALE + [0, HEIGHT, 0]).astype('f4')
k = PLANE / np.ptp(plane['p'][:, 2]); plane['p'] = ((plane['p'] - [0, plane['p'][:, 1].min(), 0]) * k).astype('f4')
# ---------------- planes: two parked in the take-off lane, the others out of sight behind the hangar's inner wall
LANE = .305                      # planes leave along the left half of the runway and land along the right half
PARK = dict(Jet1=(6.7, LANE), Jet2=(4.1, LANE), **{f'Jet{k}': (-1.6 - .4 * (k - 3), 0.) for k in range(3, 8)})
order = ['Root', 'Body', *PARK]; ix = {n: i for i, n in enumerate(order)}
bones = dict(Root=(None, zero), Body=('Root', np.array([0, 0, HEIGHT])), **{n: ('Root', np.array([x, y, DECK])) for n, (x, y) in PARK.items()})
fleet = {q: np.concatenate([plane[q] + ((G @ bones[n][1]).astype('f4') if q == 'p' else 0) for n in PARK]) for q in ('p', 'n', 'ta', 'u0')}
fleet['tri'] = np.concatenate([plane['tri'] + i * len(plane['p']) for i in range(len(PARK))])
def skin(a, who): a['ix'] = np.c_[who, np.full((len(who), 3), -1)]; a['w'] = np.c_[np.ones(len(who)), np.zeros((len(who), 3))].astype('f4')
for s in hull: skin(s, np.full(len(s['p']), ix['Body']))
skin(fleet, np.repeat([ix[n] for n in PARK], len(plane['p'])))
# ---------------- guns: every twin barrel of the model is a small loose part, so its place and direction can be read off it
p = raw[0]['p'].astype(float); q = np.c_[-p[:, 2], p[:, 0], p[:, 1]]; tri = raw[0]['tri']; lab = V.parts(p, tri); lab = np.asarray(lab[0] if isinstance(lab, tuple) else lab)
barrels = []
for i in range(lab.max() + 1):
    v = np.unique(q[tri[lab == i]].reshape(-1, 3).round(5), axis=0)
    if len(v) != 12: continue
    c = (v.min(0) + v.max(0)) / 2; w = np.linalg.svd(v - v.mean(0), full_matrices=False)[2]; L = np.ptp((v - v.mean(0)) @ w[0])
    if not (abs(L - .14) < .004 or abs(L - .083) < .003 or abs(L - .197) < .004): continue
    d = w[0]
    if L > .19: d = d * (1 if d[2] < 0 else -1)                # belly turrets point down
    elif c[2] < .7: d = d * (1 if d[2] < 0 else -1)            # belly side guns too
    else: d = d * (1 if d[2] > 0 else -1)
    barrels.append((c + d * L / 2, d, L))
mounts = []
while barrels:
    a = barrels.pop(0); near = [b for b in barrels if np.linalg.norm(a[0] - b[0]) < .11 and a[1] @ b[1] > .99]
    if near: b = min(near, key=lambda b: np.linalg.norm(a[0] - b[0])); barrels = [x for x in barrels if x is not b]; a = ((a[0] + b[0]) / 2, a[1], a[2])
    mounts.append((a[0] * SCALE + [0, 0, HEIGHT], a[1], a[2]))
ahead = [m for m in mounts if (m[1][0] > .7 and m[0][0] > 1 and (m[0][2] > HEIGHT + 1 or m[0][0] > 2.5 * SCALE)) or (m[1][0] > .4 and m[0][0] > 2.25 * SCALE and m[0][2] > HEIGHT + 1)]
sides = {s: sorted((m for m in mounts if not any(m is a for a in ahead) and m[1][1] * sy > .6 and m[2] > .1 and m[0][2] > HEIGHT + 1.125 * SCALE), key=lambda m: -m[0][0]) for s, sy in (('L', 1), ('R', -1))}
loc, look = {}, {}               # muzzle or target -> (bone, place), and the direction it looks
belly = [m for m in ahead if m[2] > .19]; upper = sorted((m for m in ahead if m[2] <= .19), key=lambda m: (m[0][1], m[0][0]))
for nm, group in (('belly', belly), ('fore', upper), ('sideL', sides['L']), ('sideR', sides['R'])):
    for i, (c, d, _) in enumerate(group): loc[f'{nm}{i + 1}'] = ('Body', c + d * .06); look[f'{nm}{i + 1}'] = d
print('GUNS ahead', len(belly), 'low', len(upper), 'high; sides', {s: len(m) for s, m in sides.items()})
for n in PARK: loc[n.lower()] = (n, bones[n][1] + [PLANE * .4, 0, .09]); look[n.lower()] = np.array([1., 0, 0])
# Fire lands 12 to 15 ahead of the map position, like the Riesigerkatzenpanzer's
TARGET = [(12.5, -2.5), (13.5, 2.5), (12, -4.2), (12.5, 4.2), (14, -.6), (15, -3), (14.7, 3.2), (12, 1.2)]; TARGET = [(x + FIGHT_BACK, y) for x, y in TARGET]
FLAK = dict(A=[(13, -2.8, 9.6), (14.5, 2.4, 10.4), (12, .6, 11)], L=[(3.5, 9.5, 11), (.5, 11, 12.2), (-2.5, 9, 10.6)], R=[(3, -10, 11.6), (0, -9, 10.7), (-3, -11, 12)])
for i, (x, y) in enumerate(TARGET): loc[f'target{i + 1}'] = ('Root', np.array([x, y, .1]))
FLAK['A'] = [(x + FIGHT_BACK, y, z) for x, y, z in FLAK['A']]
AIM = [(x + FIGHT_BACK, y) for x, y in ((10, 0), (10.8, -2), (10.6, 1.9), (12.2, -.5), (9.2, 1.2), (9.3, -1.3))]   # planes strike closer, where the enemy itself stands (user decision)
for i, (x, y) in enumerate(AIM): loc[f'strike{i + 1}'] = ('Root', np.array([x, y, .1]))
for s, pts in FLAK.items():
    for i, c in enumerate(pts): loc[f'flak{s}{i + 1}'] = ('Root', np.array(c, float))
def aim(n):
    d = np.asarray(look.get(n, (1., 0, 0)), float); d = d / np.linalg.norm(d); l = np.cross(Z, d); l /= np.linalg.norm(l); return np.c_[d, l, np.cross(d, l)]
def quat(M):   # model axes in, game quaternion out
    M = G @ M @ G.T; c = np.array([M[0, 0] - M[1, 1] - M[2, 2], M[1, 1] - M[0, 0] - M[2, 2], M[2, 2] - M[0, 0] - M[1, 1], np.trace(M)]); i = int(c.argmax()); b = np.sqrt(1 + c[i]) / 2; f = .25 / b
    a, d, e = M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]; x, y, z = M[0, 1] + M[1, 0], M[0, 2] + M[2, 0], M[1, 2] + M[2, 1]
    r = np.array([(b, x * f, y * f, a * f), (x * f, b, z * f, d * f), (y * f, z * f, b, e * f), (a * f, d * f, e * f, b)][i]); return r / np.linalg.norm(r)
# ---------------- mesh file
def section(a, shader, files, box):
    lo, hi = box.min(0), box.max(0); c = (lo + hi) / 2; o = A.head(3, 'mesh')
    for q_ in ('p', 'n', 'ta', 'u0'): o += A.prop(q_, a[q_])
    o += A.prop('tri', a['tri'], 'i') + A.prop('boundingsphere', [*c, np.linalg.norm(box - c, axis=1).max()]) + A.head(4, 'aabb') + A.prop('min', lo) + A.prop('max', hi) + A.head(4, 'material') + A.prop('shader', [shader], 's')
    for q_, f in zip(('diff', 'n', 'spec'), files): o += A.prop(q_, [f], 's')
    return o + A.head(4, 'skin') + A.prop('bones', [1], 'i') + A.prop('ix', a['ix'], 'i') + A.prop('w', a['w'])
TEX = [[f'blimp_carrier_{t}_{i}.dds' for t in ('diffuse', 'normal', 'specular')] for i in (1, 2)] + [['lok_blimp_carrier_planes_diffuse.dds', 'fleet_normal.dds', 'fleet_spec.dds']]
data = b'@@b@' + A.prop('pdxasset', [1, 0], 'i') + A.head(1, 'object') + A.head(2, 'armoredBlimpCarrierShape') + b''.join(section(a, 'PdxMeshAdvanced', t, a['p']) for a, t in zip([*hull, fleet], TEX)) + A.head(3, 'skeleton')
for n in order:
    pa, pv = bones[n]; data += A.head(4, n) + A.prop('ix', [ix[n]], 'i') + (A.prop('pa', [ix[pa]], 'i') if pa else b'') + A.prop('tx', [1, 0, 0, 0, 1, 0, 0, 0, 1, *-(G @ pv)])
data += A.head(1, 'locator')
for n, (b, c) in loc.items(): data += A.head(2, 'fx_' + n) + A.prop('p', G @ (c - bones[b][1])) + A.prop('q', quat(aim(n))) + A.prop('pa', [b], 's')
(OUT / (NAME + '.mesh')).write_bytes(data)
print('MESH', [len(a['tri']) for a in (*hull, fleet)], 'triangles', len(order), 'bones', len(loc), 'locators', round(len(data) / 1e6, 2), 'MB')
# ---------------- motion
def R(ax, a):
    ax = np.asarray(ax, float); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return I3 + sin(a) * K + (1 - cos(a)) * K @ K
ease = lambda t, a, b: (lambda s: s * s * (3 - 2 * s))(np.clip((t - a) / (b - a), 0, 1))
bob = lambda t: BOB * sin(2 * pi * t / CALM)
HIDE = -1.7                      # planes turn round here, behind the inner wall
# Every plane flies the same day, one interval after the one before it: wait at the front, take off, attack, circle round, land, turn in the hangar,
# wait in second place, move up. At time 0 the first two stand where they are parked, so the attack begins from the idle picture.
EVERY = LOOP / len(PARK); START, RUN, LAND, ROLL = .5, 1.1, 17., 1.75   # LAND decides where an arrival meets the next departure: here ahead of the bow, well apart
climb = [(10, 1., DECK + .8), (15, 3, 9.7)]                                       # x here is measured from the map position
def line_up(s): return [(32, 3 * s - 1, 10.9), (27, -1.6, 9.6), (19.5, -1.5, 8.4), (13, -.8, DECK + .55)]
def past(s, w):      # round behind the carrier, then along its side at the enemy
    a = [(20, 8, 11.6)] if s > 0 else [(20, 3.5, 12), (22, -3, 13.8), (19, -10, 14.2)]
    return climb + a + [(15, (12 + w) * s, 13 + w / 2), (6, (14 + w) * s, 13.8 + w / 2), (-4, (12 + w) * s, 14 + w / 2), (-12, 8.2 * s, 14.3), (-9.8, 5.6 * s, 13.6), (-4.2, 4.3 * s, 11.2), (1.4, 3.1 * s, 9.2), (7, 1.8 * s, 8), (13, .3 * s, 8.7), (19.5, -2 * s, 11.3), (25, -6 * s, 12.5), (30.5, -6.5 * s, 12)] + line_up(-s)
def slant(s, w):     # out to one side, then in at an angle
    a = [(21, 8.5, 12), (24, 15, 13.6)] if s > 0 else [(20, 3.5, 12.2), (22.5, -3, 14.2), (22, -12, 14.8)]
    return climb + a + [(17, (21.5 + w) * s, 14.6), (8, (22 + w) * s, 14.8), (-.4, 20.4 * s, 14.4), (2.2, 15.2 * s, 12.2), (5, 9.8 * s, 9.9), (8, 4 * s, 8.2), (11.6, -1.8 * s, 9), (18.5, -7.5 * s, 11.3), (27, -9 * s, 12.2)] + line_up(-s)
TRIP = dict(zip(PARK, (past(1, 0), slant(-1, 0), slant(1, 0), past(-1, 0), past(1, 2.5), slant(-1, 3.5), past(-1, 2.5))))
def fly(n):
    """Place and turn of a plane in every frame."""
    k = list(PARK).index(n); F = int(LOOP * FPS); first = (-k * EVERY * FPS) % F; ts = (first % 1 + np.arange(F)) / FPS   # its own clock
    front, second = PARK['Jet1'][0], PARK['Jet2'][0]; ta = START + RUN
    pts = np.array([(END, LANE, DECK)] + [(x + FIGHT_BACK, y, z) for x, y, z in TRIP[n]] + [(END - .3, -LANE, DECK)], float); seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; T = LAND - ta
    # even speed in the air, but slower just after take-off and before touchdown
    s = np.linspace(0, 1, 2001); v = .45 + .55 * ease(s, 0, .1) * (1 - .9 * ease(s, .84, 1)); c = np.r_[0, np.cumsum((v[1:] + v[:-1]) / 2)]; c /= c[-1]; tk = ta + T * np.interp(seg / seg[-1], c, s)
    path = CubicSpline(tk, pts, bc_type=((1, (4.5, 0, .2)), (1, (-5.5, 0, -.35)))); back = LAND + ROLL; out = LOOP - 2 * EVERY + 1.7
    pos = np.zeros((F, 3)); yaw = np.full(F, np.nan)
    for i, t in enumerate(ts):
        if t < ta: u = max(0, t - START) / RUN; pos[i] = (front + (END - front) * u * u, LANE, DECK); yaw[i] = 0
        elif t < LAND: pos[i] = path(t)
        elif t < back: u = (t - LAND) / ROLL; x = HIDE + (END - .3 - HIDE) * (1 - u) ** 1.7; pos[i] = (x, -LANE * ease(x, 1.5, 3.9), DECK); yaw[i] = pi
        else: x = HIDE + (second - HIDE) * ease(t, out, LOOP - EVERY - .15) + (front - second) * ease(t, LOOP - EVERY + 1.3, LOOP - EVERY + 2.7); pos[i] = (x, LANE * ease(x, 1.7, 3.9), DECK)
    cyc = lambda a: np.gradient(np.concatenate([a[-3:], a, a[:3]]), 1 / FPS, axis=0)[3:-3]
    vel = cyc(pos); acc = cyc(vel); up = (ts >= ta) & (ts < LAND); yaw[up] = np.arctan2(vel[up, 1], vel[up, 0])
    good = ~np.isnan(yaw); yaw[good] = np.unwrap(yaw[good]); end = 2 * pi * round((yaw[good][-1] + pi * np.sign(yaw[good][-1])) / (2 * pi)); late = ts >= out - .1
    yaw[late] = end + np.where(vel[late, 0] > .3, np.arctan2(vel[late, 1], np.maximum(vel[late, 0], .3)), 0)
    good = ~np.isnan(yaw); yaw = np.interp(ts, ts[good], yaw[good]); left = np.c_[-np.sin(yaw), np.cos(yaw)]; clear = np.array([ease(z, DECK + .25, DECK + 1.6) for z in pos[:, 2]]) * up
    roll = gaussian_filter1d(np.clip(-(acc[:, :2] * left).sum(1) * .075, -1.15, 1.15) * clear, 2.5); sp = np.linalg.norm(vel[:, :2], axis=1); pitch = gaussian_filter1d(np.where(up & (sp > 1), -np.arctan2(vel[:, 2], np.maximum(sp, 1)), 0), 1.5) * up
    turns = np.array([R(Z, yaw[i]) @ R(Y, pitch[i]) @ R((1, 0, 0), roll[i]) for i in range(F)])
    low = np.array([1 - ease(z, DECK + .3, DECK + 2.) if abs(x) < 12 else 0. for x, z in pos[:, ::2]]); low = np.where(up, low, 1.)
    turn_ = lambda a: (lambda b: np.concatenate([b, b[:1]]))(a[(np.arange(F) + int(first)) % F])
    pos, turns, low = turn_(pos), turn_(turns), turn_(low); pos[:, 2] += low * np.array([bob(i / FPS) for i in range(F + 1)])
    print(n, 'length', round(seg[-1]), 'speed', round(np.linalg.norm(vel, axis=1).max(), 1), 'mean', round(seg[-1] / T, 1)); return pos, turns
JETS = {n: fly(n) for n in PARK}
def attack(i): return {'Body': ((0, 0, bob(i / FPS)), I3), **{n: (JETS[n][0][i] - bones[n][1], JETS[n][1][i]) for n in PARK}}
def idle(i): b = (0, 0, bob(i / FPS)); return {n: (b, I3) for n in ('Body', *PARK)}
def write(clip, frames, pose, back=0.):
    shift = np.array([-back, 0, 0]); T, Q, W = {n: [] for n in order}, {n: [] for n in order}, []
    for i in range(frames):
        ps = pose(i); row = []
        for n in order:   # every bone hangs on Root, which stays still
            d, M = ps.get(n, (zero, I3)); w = bones[n][1] + np.asarray(d); g = quat(M)
            if Q[n] and g @ Q[n][-1] < 0: g = -g
            T[n].append(G @ (w + (shift if n == 'Root' else 0))); Q[n].append(g); row.append(np.r_[M.ravel(), w + shift])
        W.append(row)
    tracks = []
    for n in order:
        t, g = np.array(T[n]), np.array(Q[n]); tracks.append((n, t if np.ptp(t, 0).max() > 1e-5 else t[:1], g if np.ptp(g, 0).max() > 1e-6 else g[:1]))
        assert np.abs(t[0] - t[-1]).max() < 2e-3 and abs(g[0] @ g[-1]) > .99999, (clip, n, t[0], t[-1], g[0], g[-1])
    b = A.anim_file(FPS, tracks); (OUT / f'{NAME}_{clip}.anim').write_bytes(b); np.save(OUT / f'w_{clip}.npy', np.array(W, 'f4')); print('CLIP', clip, frames, 'frames', round(len(b) / 1e3), 'kB')
write('idle', int(CALM * FPS) + 1, idle); write('attack', int(LOOP * FPS) + 1, attack, FIGHT_BACK)
# ---------------- when everything fires: (time, node, effect, sound)
ev = []
for v, t in enumerate((1.2, 5.6, 9.4, 13.2, 17.0, 20.6)):        # ahead: belly guns at the ground, upper guns as flak
    for i, n in enumerate([f'belly{1 + i % len(belly)}' for i in range(2)] + [f'fore{i + 1}' for i in range(v % 2, len(upper), 2)]):
        a = round(t + .16 * i, 2); ev.append((a, n, 'gun' if n[0] == 'b' else 'side_gun', 'heavy_armour_fire' if i == 0 else 'light_armour_fire' if i == 3 else None))
    ev += [(round(t + .55, 2), f'target{(5, 2, 1, 8, 7, 6)[v]}', 'impact', 'explosion_big'), (round(t + .85, 2), f'target{(8, 5, 6, 2, 1, 5)[v]}', 'impact', None)] + [(round(t + .9 + .25 * j, 2), f'flakA{(v + j) % 3 + 1}', 'flak', None) for j in range(2)]
for v, (t, s) in enumerate(((3.2, 'L'), (4.3, 'R'), (7.6, 'R'), (11.2, 'L'), (14.8, 'R'), (15.6, 'L'), (19.0, 'L'), (22.0, 'R'))):   # half a side at a time
    for i, m in enumerate(range(v // 2 % 2, len(sides[s]), 2)): ev.append((round(t + .13 * i, 2), f'side{s}{m + 1}', 'side_gun', 'light_armour_fire' if i % 3 == 0 else None))
    ev += [(round(t + .6 + .28 * j, 2), f'flak{s}{(v + j) % 3 + 1}', 'flak', 'explosion_big' if j == 0 and v % 3 == 0 else None) for j in range(2)]
for n in PARK:   # planes fire when their rounds, which leave 14 degrees below the nose, would reach the enemy
    pos, M = JETS[n]; d = M @ np.array([cos(radians(14)), 0, -sin(radians(14))]); reach = pos[:, 2] / np.maximum(-d[:, 2], 1e-6); hit = pos + d * reach[:, None]; ok = (d[:, 2] < -.1) & (reach < 21) & (np.abs(hit[:, 0] - 10.5 - FIGHT_BACK) < 3.2) & (np.abs(hit[:, 1]) < 4) & (pos[:, 2] > DECK + .4)
    fr = np.nonzero(ok)[0]; runs = [r for r in np.split(fr, np.nonzero(np.diff(fr) > 6)[0] + 1) if len(r) > 5] if len(fr) else []; mid_ = [r[len(r) // 2] for r in runs]; print(n, 'strafes', [(float(r[0] / FPS), float(r[-1] / FPS)) for r in runs], 'hits', [(hit[m, :2] - [FIGHT_BACK, 0]).round(1).tolist() for m in mid_]); assert runs or '-d' in sys.argv, n
    for r in runs:
        t = r[0] / FPS; ev.append((t, n.lower(), 'aircraft', 'mechanized_units_mg_fire')); m = r[len(r) // 2]; ev.append((m / FPS, n.lower(), 'rocket', None))
        near = 1 + int(np.argmin([np.hypot(*(hit[m, :2] - c)) for c in AIM])); ev.append((round((m / FPS + .6) % LOOP, 2), f'strike{near}', 'impact', 'explosion_big'))
ev.sort(key=lambda e: e[0])
json.dump(dict(loop=LOOP, order=order, pivot=[bones[n][1].tolist() for n in order], loc={n: [b, (c - bones[b][1]).tolist(), aim(n).tolist()] for n, (b, c) in loc.items()}, events=ev), open(OUT / 'rig.json', 'w'))
np.savez(OUT / 'skin.npz', **{f'{q_}{i}': a[q_] for i, a in enumerate((*hull, fleet)) for q_ in ('p', 'n', 'u0', 'tri', 'ix')})
print('EVENTS', len(ev))
foe = [s for s in sections('gfx/models/units/atomic_tank/lok_atomic_tank.mesh') if 'tri' in s]; print('STAND-IN', *(np.ptp(s['p'], 0).round(1) for s in foe))   # only for the preview
np.savez(OUT / 'foe.npz', p=np.concatenate([s['p'][s['tri']] for s in foe]).reshape(-1, 3))
# ---------------- planes against the hull and each other
from scipy.spatial import cKDTree
rg = np.random.default_rng(0); P = np.concatenate([a['p'][a['tri']] for a in hull]).astype(float) @ G; ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1); c = rg.choice(len(P), 60000, p=ar / ar.sum()); u = rg.random((len(c), 2)); u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]
H = cKDTree(P[c, 0] + (P[c, 1] - P[c, 0]) * u[:, :1] + (P[c, 2] - P[c, 0]) * u[:, 1:]); S = np.unique((plane['p'].astype(float) @ G).round(2), axis=0); close, pairs = {}, {}
for i in range(0, int(LOOP * FPS), 2):
    C = {n: S @ JETS[n][1][i].T + JETS[n][0][i] for n in PARK}
    for n in PARK:
        x = JETS[n][0][i]
        if x[2] > DECK + .5 or x[0] > END + .5: d = H.query(C[n] - [0, 0, bob(i / FPS)])[0].min(); close[n] = min(close.get(n, (9, 0)), (round(float(d), 2), i / FPS))
    for a in PARK:
        for b in PARK:
            if a < b and max(JETS[a][0][i][2], JETS[b][0][i][2]) > DECK + .4 and np.linalg.norm(JETS[a][0][i] - JETS[b][0][i]) < 2.5:
                d = cKDTree(C[a]).query(C[b])[0].min(); pairs[a, b] = min(pairs.get((a, b), (9, 0)), (round(float(d), 2), i / FPS))
print('CLEARANCE in the air to the hull', close); print('CLOSEST planes in the air', dict(sorted(pairs.items(), key=lambda x: x[1])[:8]))
