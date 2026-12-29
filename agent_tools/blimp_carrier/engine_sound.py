"""The carrier's movement sound: jets over slow propellers, layered from the base game's recordings. python engine_sound.py, from the mod root."""
import warnings
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample
warnings.simplefilter('ignore')
SOURCE = Path("C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV/sound/animations"); OUT = Path('sound/lok_blimp_carrier'); OUT.mkdir(exist_ok=True)
RATE, LENGTH = 44100, 12; N = RATE * LENGTH; T = np.arange(N) / RATE; NAME, BURST = 'lok_blimp_carrier_engines', 'lok_blimp_carrier_departure'
def layer(name, pitch, start):
    """A recording at another pitch, joined end to end round the whole loop with soft seams."""
    r, x = wavfile.read(SOURCE / f'{name}.wav'); assert r == RATE; x = (x if x.ndim == 1 else x.mean(1)) / 32768.; x = resample(x, int(len(x) / pitch)); f = min(RATE // 2, len(x) // 4)
    pieces = int(np.ceil(N / (len(x) - f))); step = N / pieces; x = x[:int(step) + f]
    w = np.ones(len(x)); s = np.sin(np.linspace(0, np.pi / 2, f)); w[:f], w[-f:] = s, s[::-1]; out = np.zeros(N)
    for k in range(pieces): np.add.at(out, (np.arange(len(x)) + int(k * step) + int(start * RATE)) % N, x * w)
    return out / np.sqrt((out ** 2).mean())
def bands(x, low, high):
    """Keep a range of pitches. Works round the loop, so it leaves no seam."""
    q = np.fft.rfftfreq(N, 1 / RATE); return np.fft.irfft(np.fft.rfft(x) / np.sqrt((1 + (low / np.maximum(q, 1e-3)) ** 4) * (1 + (q / high) ** 4)), N)
def beat(per_loop, depth, phase=0.): return 1 - depth * (.5 + .5 * np.cos(2 * np.pi * per_loop * T / LENGTH + phase))   # whole beats per loop
def engines(v):
    rng = np.random.default_rng(v); at = lambda: rng.uniform(0, LENGTH)
    props = (layer('airplane_heavy_idle_03', .70 + .02 * v, at()) + layer('airplane_heavy_idle_02', .78 - .02 * v, at()) * .8) * beat(66 + 6 * v, .5) + layer('airplane_heavy_idle_04', .64, at()) * .6 * beat(54, .45, 1)
    jets = layer('airplane_jet_idle_03', .84 + .03 * v, at()) + layer('airplane_jet_idle_04', 1.12 - .03 * v, at()) * .8
    drift = 3 * np.sin(2 * np.pi * T / LENGTH) + 1.5 * np.sin(2 * np.pi * 3 * T / LENGTH + v)   # the turbines hunt a little round their speed
    whine = sum(a * np.sin(2 * np.pi * round(h * LENGTH) * T / LENGTH + drift * h / 900) for h, a in ((1180, 1.), (1197, .8), (2360, .35), (3130, .22)))
    rush = bands(rng.standard_normal(N), 900, 4200); rush /= rush.std()
    x = bands(props, 38, 2600) + bands(jets, 180, 6500) * .85 + whine * .085 * beat(5, .5) + rush * .12 * beat(3, .4, 2)
    x = np.tanh(x / np.sqrt((x ** 2).mean()) * .27 * 1.15) / 1.05; return x
for v in range(3):
    x = engines(v); wavfile.write(OUT / f'{NAME}_0{v + 1}.wav', RATE, (x * 32767).astype('<i2'))
    seam = abs(x[0] - x[-1]); usual = np.percentile(np.abs(np.diff(x)), 99.5); E = np.abs(np.fft.rfft(x)) ** 2; q = np.fft.rfftfreq(N, 1 / RATE); share = [round(float(E[(q >= a) & (q < b)].sum() / E.sum()), 2) for a, b in ((0, 150), (150, 600), (600, 2500), (2500, 22050))]
    lev = [round(float(np.sqrt((s ** 2).mean())), 3) for s in np.array_split(x, 8)]; print('SOUND', v + 1, 'peak', round(float(np.abs(x).max()), 2), 'level', lev, 'seam', round(float(seam), 3), 'usual step', round(float(usual), 3), 'energy <150, <600, <2500, above', share); assert seam <= usual * 1.5 and max(lev) < min(lev) * 1.6
for v in range(3):   # one burst as it sets off: the engines run up, then sink into the loop
    x = engines(v); n = int(3.6 * RATE); u = np.arange(n) / RATE; speed = .62 + .5 * np.clip(u / 1.3, 0, 1) ** .7 - .1 * np.clip((u - 1.6) / 2, 0, 1); y = np.interp(np.cumsum(speed), np.arange(N), x)
    y *= np.clip(u / .05, 0, 1) * (.55 + .45 * np.clip(u / .9, 0, 1)) * np.where(u < 1.7, 1, np.cos(np.clip((u - 1.7) / 1.9, 0, 1) * np.pi / 2) ** 1.5); y *= .93 / np.abs(y).max(); wavfile.write(OUT / f'{BURST}_0{v + 1}.wav', RATE, (y * 32767).astype('<i2'))
    print('BURST', v + 1, 'level by half second', [round(float(np.sqrt((s ** 2).mean())), 2) for s in np.array_split(y, 7)])
t = '# The armored blimp carrier while it moves: jets and propellers, made by agent_tools/blimp_carrier/engine_sound.py from base game recordings\ncategory = {\n\tname = "Lok_Blimp_Carrier"\n\tsoundeffects = {\n\t\t' + NAME + '\n\t\t' + BURST + '\n\t}\n\tcompressor = {\n\t\tenabled = yes\n\t\tpregain = 4.0\n\t\tpostgain = 1.5\n\t\tratio = 10.0\n\t\tthreshold = -9.0\n\t\tattacktime = 0.03\n\t\treleasetime = 0.0\n\t}\n}\n\nsoundeffect = {\n\tname = ' + NAME + '\n\tfalloff = falloff_100\n\tsounds = {\n' + ''.join(f'\t\tsound = {NAME}_0{v}\n' for v in (1, 2, 3)) + '\t}\n\tmax_audible = 2\n\tmax_audible_behaviour = fail\n\tis3d = yes\n\tloop = yes\n\trandom_sound_when_looping = no\n\tvolume = 0.4\n\tfade_in = 0.8\n\tfade_out = 0.8\n}\n' + ''.join(f'\nsound = {{\n\tname = "{NAME}_0{v}"\n\tfile = "{NAME}_0{v}.wav"\n}}\n' for v in (1, 2, 3))
t += '\nsoundeffect = {\n\tname = ' + BURST + '\n\tfalloff = falloff_100\n\tsounds = {\n' + ''.join(f'\t\tsound = {BURST}_0{v}\n' for v in (1, 2, 3)) + '\t}\n\tmax_audible = 2\n\tmax_audible_behaviour = fail\n\tis3d = yes\n\tvolume = 0.8\n}\n' + ''.join(f'\nsound = {{\n\tname = "{BURST}_0{v}"\n\tfile = "{BURST}_0{v}.wav"\n}}\n' for v in (1, 2, 3))
(OUT / 'lok_blimp_carrier_sounds.asset').write_bytes(t.replace('\n', '\r\n').encode())
