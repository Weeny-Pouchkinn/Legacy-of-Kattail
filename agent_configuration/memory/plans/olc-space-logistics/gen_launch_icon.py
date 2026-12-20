"""Generates gfx/interface/olc/lok_olc_launch_button.png: a square button with a rocket.
Run from the mod root."""
from PIL import Image, ImageDraw

SIZE = 26
SS = 8
B = SIZE * SS

def rocket_upright():
    """Rocket pointing up on a transparent canvas (supersampled)."""
    img = Image.new('RGBA', (B, B), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = B / 2
    bw = B * 0.20            # body width
    top = B * 0.12
    body_top = B * 0.30
    body_bot = B * 0.70
    # flame
    d.polygon([(cx - bw * 0.35, body_bot), (cx + bw * 0.35, body_bot), (cx, B * 0.92)], fill=(255, 150, 30, 255))
    d.polygon([(cx - bw * 0.18, body_bot), (cx + bw * 0.18, body_bot), (cx, B * 0.83)], fill=(255, 230, 120, 255))
    # fins
    d.polygon([(cx - bw / 2, body_bot - B * 0.14), (cx - bw / 2 - B * 0.11, body_bot + B * 0.04),
               (cx - bw / 2, body_bot)], fill=(205, 55, 45, 255))
    d.polygon([(cx + bw / 2, body_bot - B * 0.14), (cx + bw / 2 + B * 0.11, body_bot + B * 0.04),
               (cx + bw / 2, body_bot)], fill=(205, 55, 45, 255))
    # body
    d.rounded_rectangle([cx - bw / 2, body_top, cx + bw / 2, body_bot], radius=bw * 0.2, fill=(232, 236, 242, 255))
    # nose cone
    d.polygon([(cx - bw / 2, body_top + SS), (cx + bw / 2, body_top + SS), (cx, top)], fill=(205, 55, 45, 255))
    # window
    r = bw * 0.22
    wy = body_top + (body_bot - body_top) * 0.32
    d.ellipse([cx - r, wy - r, cx + r, wy + r], fill=(70, 150, 230, 255), outline=(40, 44, 52, 255), width=SS)
    return img

def main():
    bg = Image.new('RGBA', (B, B), (0, 0, 0, 0))
    d = ImageDraw.Draw(bg)
    d.rounded_rectangle([SS, SS, B - SS, B - SS], radius=B * 0.18, fill=(44, 50, 60, 255),
                        outline=(150, 156, 166, 255), width=2 * SS)
    # soft top-to-bottom shading inside the square
    shade = Image.new('RGBA', (B, B), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for y in range(2 * SS, B - 2 * SS):
        a = int(40 * (1 - y / B))
        sd.line([(2 * SS, y), (B - 2 * SS, y)], fill=(255, 255, 255, a))
    mask = Image.new('L', (B, B), 0)
    ImageDraw.Draw(mask).rounded_rectangle([3 * SS, 3 * SS, B - 3 * SS, B - 3 * SS], radius=B * 0.15, fill=255)
    shade.putalpha(Image.composite(shade.getchannel('A'), Image.new('L', (B, B), 0), mask))
    bg.alpha_composite(shade)
    rk = rocket_upright().rotate(-40, resample=Image.BICUBIC, center=(B / 2, B / 2))
    bg.alpha_composite(rk)
    bg.resize((SIZE, SIZE), Image.LANCZOS).save('gfx/interface/olc/lok_olc_launch_button.png')
    print('done')

if __name__ == '__main__':
    main()
