"""The driving sound: base game engines slowed down to a giant's pitch, over a generated earth rumble. python engine_sound.py [OUT_FOLDER]

Everything wraps round (joins are crossfaded, noise and echoes are made with the FFT), so each file loops without a seam."""
import sys
import warnings
from pathlib import Path
import numpy as np
from scipy.io import wavfile
SOUNDS = Path("C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV/sound/animations")
OUT = Path(__file__).resolve().parents[2] / "sound/lok_riesigerkatzenpanzer"
RATE, SECONDS = 44100, 16
N = RATE * SECONDS
FREQ = np.fft.rfftfreq(N, 1 / RATE)
T = np.arange(N) / RATE
LEVEL = 10 ** (-11 / 20)   # about as loud as the base game's land cruiser engine


def band(signal, low, high, slope=4):
    f = np.maximum(FREQ, 1e-3)
    return np.fft.irfft(np.fft.rfft(signal) / np.sqrt((1 + (low / f) ** (2 * slope)) * (1 + (f / high) ** (2 * slope))), N)


def unit(x):
    return x / x.std()


def recording(name, speed, shift=0.):
    """A base game loop played at a fraction of its speed, repeated a whole number of times round the file."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rate, x = wavfile.read(SOUNDS / f"{name}.wav")
    x = x.astype(float).mean(1) if x.ndim > 1 else x.astype(float)
    x = x[int(.05 * rate):-int(.05 * rate)]
    fade = int(.6 * rate)
    ramp = np.linspace(0, np.pi / 2, fade)
    body = x[:-fade].copy()
    body[:fade] = x[:fade] * np.sin(ramp) + x[-fade:] * np.cos(ramp)
    turns = max(1, round(SECONDS * speed / (len(body) / rate)))
    at = (np.arange(N) * turns * len(body) / N + shift * len(body)) % len(body)
    return unit(np.interp(at, np.arange(len(body) + 1), np.r_[body, body[0]]))


def noise(rng, low, high):
    return unit(band(rng.normal(size=N), low, high))


def swell(rng, low, high, slowest, fastest):
    """A slow, irregular rise and fall that repeats with the loop."""
    x = sum(rng.uniform(.5, 1) * np.sin(2 * np.pi * (k * T / SECONDS + rng.random())) for k in range(slowest, fastest + 1))
    return low + (high - low) * (x - x.min()) / np.ptp(x)


def loop(seed):
    rng = np.random.default_rng(seed)
    pick = lambda n: f"{rng.integers(1, n + 1):02}"
    engine = unit(recording(f"land_cruiser_moving_engine_loop_{pick(4)}", .56, rng.random())
                  + .5 * recording(f"land_cruiser_moving_engine_loop_{pick(4)}", .8, rng.random())
                  + .55 * recording(f"land_cruiser_idle_engine_loop_{pick(6)}", .8, rng.random())
                  + .3 * band(recording(f"tank_engine_medium_loop_{pick(4)}", .6, rng.random()), 60, 1500))
    # the earth: a deep roll, a tremble above it that small speakers can still play, and heavy settling thuds
    roll = unit(noise(rng, 24, 60) * swell(rng, .4, 1.3, 3, 14) + .6 * noise(rng, 60, 170) * swell(rng, .3, 1.2, 5, 24))
    hits = np.zeros(N)
    for at in np.arange(22) + rng.uniform(-.3, .3, 22):
        hits[int(at * N / 22) % N] += rng.uniform(.4, 1)
    t = np.arange(int(1.2 * RATE)) / RATE
    ring = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((33, 1, .22), (49, .8, .16), (71, .4, .1))) * np.minimum(t / .003, 1)
    thud = unit(np.fft.irfft(np.fft.rfft(hits) * np.fft.rfft(ring, N), N))
    # its tracks, slowed until they grind instead of squeal
    tracks = unit(band(recording(f"land_cruiser_moving_treads_loop_{pick(6)}", .5, rng.random()), 80, 1400, 2))
    mix = unit(band(engine + .5 * roll + .4 * thud + .22 * tracks, 27, 6000, 2))
    mix = unit(band(np.tanh(.5 * mix), 27, 7000, 2))   # a touch of overdrive, as from something very loud
    mix *= LEVEL
    return mix * min(1, .97 / np.abs(mix).max())


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    out.mkdir(parents=True, exist_ok=True)
    for k in (1, 2, 3):
        wavfile.write(out / f"lok_riesigerkatzenpanzer_move_{k:02}.wav", RATE, (loop(40 + k) * 32767).round().astype("<i2"))
