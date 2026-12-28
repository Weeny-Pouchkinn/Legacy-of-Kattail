"""Write the flags, colours and names of the noble houses that leave a collapsing Cat Kingdom.

The flag is the Tailsbaden one with the substate colour of the house on both sides and an Old English
initial in the middle. Colours come from LOK_substates_map_mode.txt, names from CKG_l_english.yml.

    python agent_tools/generate_house_flags.py          # flags, cosmetic.txt and names
    python agent_tools/generate_house_flags.py --check  # only report what is out of date

Needs numpy, Pillow and the Windows font Old English Text MT. Run it again after changing a house.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONT = 'C:/Windows/Fonts/OLDENGL.TTF'
COSMETIC = ROOT / 'common/countries/cosmetic.txt'
NAMES = ROOT / 'localisation/english/national_attributes/LOK_countries_l_english.yml'
START, END = '# Noble houses (generate_house_flags.py)', '# End of the noble houses'
INITIALS = {112: 'K'}  # Knights of the Feline Frontier. Everyone else uses the first letter after House Von
SIDE_COLOUR = (145, 98, 66)  # the brown of gfx/flags/TAI_neutrality.tga
SIZES = {'': (82, 52), 'medium': (41, 26), 'small': (10, 7)}


def read(path):
    return path.read_text(encoding='utf-8-sig')


def houses():
    """{id: (name key, name, (r, g, b))}"""
    mapmode = re.sub(r'#[^\n]*', '', read(ROOT / 'common/map_modes/LOK_substates_map_mode.txt'))
    colour = r'\s*set_temp_variable = \{ %s = ([\d.]+) \}'
    found = re.findall(r'substate_id = (\d+) \} \} \}' + ''.join(colour % c for c in ('red', 'green', 'blue')), mapmode)
    colours = {int(i): tuple(round(float(x) * 255) for x in rgb) for i, *rgb in found}
    keys = re.findall(r'CKG_overmighty_house_id = (\d+) \} \} localization_key = (\w+) ',
                      read(ROOT / 'common/scripted_localisation/CKG_nobles_scripted_loc.txt'))
    loc = read(ROOT / 'localisation/english/countries/CKG_l_english.yml')
    return {int(i): (key, re.search(rf'(?mi)^ {key}:\d* "([^"]+)"', loc)[1], colours[int(i)]) for i, key in keys}


def draw(colour, letter):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    base = np.asarray(Image.open(ROOT / 'gfx/flags/TAI_neutrality.tga').convert('RGB')).astype(float)
    # How much of each column is side colour, taken from a row without the emblem
    side = ((255 - base[1]) / (255 - np.array(SIDE_COLOUR))).mean(1).clip(0, 1)
    width, height = SIZES['']
    image = np.full((height, width, 3), 255.0) + (np.array(colour) - 255) * side[None, :, None]
    scale = 16
    mask = Image.new('L', (width * scale, height * scale))
    pen = ImageDraw.Draw(mask)
    left, top, right, bottom = pen.textbbox((0, 0), letter, font=ImageFont.truetype(FONT, 40 * scale))
    fit = min(22 * scale / (right - left), 30 * scale / (bottom - top))
    font = ImageFont.truetype(FONT, int(40 * scale * fit))
    left, top, right, bottom = pen.textbbox((0, 0), letter, font=font)
    pen.text((width * scale / 2 - (left + right) / 2, height * scale / 2 - (top + bottom) / 2), letter, fill=255, font=font)
    ink = np.asarray(mask.resize((width, height), Image.LANCZOS)).astype(float)[..., None] / 255
    return Image.fromarray((image * (1 - ink)).round().clip(0, 255).astype('uint8')).convert('RGBA')


def replace(path, new_text, bom):
    data = new_text.replace('\r\n', '\n').replace('\n', '\r\n').encode('utf-8')
    path.write_bytes((b'\xef\xbb\xbf' if bom else b'') + data)


def main():
    check = '--check' in sys.argv
    table = houses()
    stale = []
    block = '\n'.join([START] + [f'TAI_HOUSE_{i} = {{ color = rgb {{ {r} {g} {b} }} color_ui = rgb {{ {r} {g} {b} }} }}'
                                 for i, (_, _, (r, g, b)) in sorted(table.items())] + [END]) + '\n'
    old = read(COSMETIC)
    new = re.sub(re.escape(START) + r'.*?' + re.escape(END) + r'\n', '', old, flags=re.S).rstrip('\n') + '\n\n' + block
    if old != new:
        stale.append(COSMETIC.name)
        if not check:
            replace(COSMETIC, new, COSMETIC.read_bytes().startswith(b'\xef\xbb\xbf'))
    lines = ''
    for i, (key, name, _) in sorted(table.items()):
        house = name.startswith('House ')
        adjective = re.sub(r'(?i)^House Von ', '', name)
        lines += f' TAI_HOUSE_{i}:0 "${key}$"\n TAI_HOUSE_{i}_ADJ:0 "{adjective}"\n TAI_HOUSE_{i}_DEF:0 "{"" if house else "the "}${key}$"\n'
    old = read(NAMES)
    new = re.sub(r'(?m)^ TAI_HOUSE_\d+\w*:.*\n', '', old)
    assert new.count('\n TAI_MONARCH_authoritarian_democratic:') == 1
    new = new.replace('\n TAI_MONARCH_authoritarian_democratic:', '\n' + lines + ' TAI_MONARCH_authoritarian_democratic:')
    if old != new:
        stale.append(NAMES.name)
        if not check:
            replace(NAMES, new, True)
    for i, (_, name, colour) in table.items():
        flag = None
        for folder, size in SIZES.items():
            path = ROOT / 'gfx/flags' / folder / f'TAI_HOUSE_{i}.tga'
            if check:
                if not path.exists():
                    stale.append(str(path.relative_to(ROOT)))
                continue
            if flag is None:
                flag = draw(colour, INITIALS.get(i) or re.sub(r'(?i)^House Von ', '', name)[0])
            (flag if size == flag.size else flag.resize(size, 1)).save(path)
    print(f'{len(table)} houses,', ('out of date: ' + ', '.join(stale)) if check and stale else 'up to date' if check else 'written')
    return bool(check and stale)


if __name__ == '__main__':
    sys.exit(main())
