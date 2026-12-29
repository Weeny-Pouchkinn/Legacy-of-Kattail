"""A pale livery for the carrier's planes, so they stand out on its grey runway. python livery.py, from the mod root."""
import subprocess
from pathlib import Path
from PIL import Image
import numpy as np
a = np.asarray(Image.open('gfx/models/units/heavy_fighter/lok_heavy_fighter_normal.dds').convert('RGB').resize((512, 512), Image.LANCZOS)).astype(float) / 255
l = a @ [.3, .59, .11]; m = np.median(l[l > .1])
b = np.clip(.60 * (np.maximum(l, .01) / m) ** 1.15, 0, .97)[..., None] * [1.0, .985, .94]   # warm white; dark panel lines, glass and nozzles stay dark
work = Path('agent_tools/cache/blimp_carrier/livery.png'); work.parent.mkdir(parents=True, exist_ok=True); Image.fromarray((b * 255).astype('uint8')).save(work)
subprocess.run(['magick', str(work), '-alpha', 'off', '-define', 'dds:compression=dxt1', '-define', 'dds:mipmaps=9', 'gfx/models/units/armored_blimp_carrier/lok_blimp_carrier_planes_diffuse.dds'], check=True)
