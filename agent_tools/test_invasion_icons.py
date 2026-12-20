"""Regression checks for ownership, geography, fitting and compositing boundaries."""
from io import BytesIO
import unittest

import numpy as np
from PIL import Image

from generate_invasion_icons import (
    SCALE, crop_wrapped, effective_owner, encode_image, extend_layer,
    fit_shape, parse, read_color, render,
)


class InvasionIconTests(unittest.TestCase):
    def test_owner_ignores_comments_nested_effects_and_future_dates(self):
        text = '''owner = SAR
        # owner = WSF
        if = { owner = DOM }
        99.1.1 = { owner = KUS }
        101.1.1 = { owner = NEK }
        '''
        self.assertEqual(effective_owner(text, parse(text), '100.1.1.12'), 'KUS')

    def test_seam_unwrap_preserves_islands_holes_and_area(self):
        mask = np.zeros((10, 30), dtype=bool)
        mask[2:8, 27:] = True
        mask[2:8, :3] = True
        mask[4, 0] = False  # Lake stays empty.
        mask[1, 6] = True  # Detached island stays detached.
        shape = np.asarray(crop_wrapped(mask))
        self.assertEqual(shape.shape, (7, 10))
        self.assertEqual(np.count_nonzero(shape), np.count_nonzero(mask))
        self.assertEqual(shape[3, 3], 0)
        self.assertEqual(shape[0, 9], 255)

    def test_fit_keeps_north_and_uniform_scale(self):
        shape = Image.new('L', (40, 20), 255)
        fitted, placement = fit_shape(shape, (100, 88), (18, 9, 78, 64), 0)
        left, top, right, bottom = fitted.getbbox()
        self.assertEqual(placement['rotation_degrees_ccw'], 0)
        self.assertEqual((right - left) / (bottom - top), 2)
        self.assertLessEqual(right, 78 * SCALE)
        self.assertGreaterEqual(top, 9 * SCALE)

    def test_colors_use_map_color_and_support_typed_triplets(self):
        for source, expected in [('color = rgb { 28 224 169 }', (28, 224, 169)),
                                 ('color = hsv { 0 1 1 }', (255, 0, 0)),
                                 ('color = hsv360 { 120 100 100 }', (0, 255, 0))]:
            self.assertEqual(read_color(source, parse(source)), expected)

    def test_grime_extends_beyond_original_oval_without_filling_lakes(self):
        texture = Image.new('RGBA', (10, 10))
        texture.putpixel((5, 5), (90, 90, 90, 255))
        mask = Image.new('L', (100, 88), 255)
        mask.putpixel((20, 30), 0)
        extended = extend_layer(texture, mask, 'grime')
        self.assertGreater(extended.getpixel((1, 1))[3], 0)
        self.assertEqual(extended.getpixel((20, 30))[3], 0)

    def test_gun_cutoff_preserves_background_and_has_antialiasing(self):
        layers = {name: Image.new('RGBA', (100, 88)) for name in
                  ('BACKGROUND', 'COUNTRY CUTOFF MASK', 'TOP LAYER SHADING', 'GRIME MASK')}
        layers['GRIME MASK'].paste((255, 255, 255, 255), (18, 9, 78, 70))
        layers['TOP LAYER SHADING'].paste((0, 0, 0, 30), (18, 9, 78, 70))
        layers['COUNTRY CUTOFF MASK'].paste((0, 0, 255, 255), (0, 62, 100, 88))
        output, _ = render(Image.new('L', (50, 50), 255), (200, 80, 30), layers, 0)
        alpha = np.asarray(output)[:, :, 3]
        self.assertTrue(np.any((alpha[61:64] > 0) & (alpha[61:64] < 255)))
        self.assertTrue(np.all(alpha[66:] == 0))

    def test_dds_is_lossless_rgba(self):
        image = Image.new('RGBA', (100, 88), (27, 223, 168, 127))
        image.putpixel((0, 0), (0, 0, 0, 0))
        with Image.open(BytesIO(encode_image(image, 'DDS'))) as decoded:
            np.testing.assert_array_equal(np.asarray(image), np.asarray(decoded))


if __name__ == '__main__':
    unittest.main()
