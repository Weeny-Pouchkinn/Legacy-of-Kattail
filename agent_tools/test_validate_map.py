"""Regression checks for state-history validation without loading map assets."""
import io
import unittest

import numpy as np
from PIL import Image

from validate_map import province_boxes, state_history_count, x_crossing_coordinates
from repair_katzenursk_playtest_map import component, patch_bmp, river_repairs


class ProvinceBoxTests(unittest.TestCase):
    def test_run_endpoints_include_full_solid_rows(self):
        pixels = np.array([[1, 1, 1, 2], [1, 1, 1, 2]], dtype=np.uint32)
        self.assertEqual(province_boxes(pixels), {1: (0, 0, 3, 2), 2: (3, 0, 4, 2)})

    def test_stray_pixel_at_opposite_world_edge_expands_box(self):
        pixels = np.array([[1, 2, 2, 2], [2, 2, 2, 1]], dtype=np.uint32)
        self.assertEqual(province_boxes(pixels)[1], (0, 0, 4, 2))

    def test_vertical_extent_is_not_limited_to_first_run(self):
        pixels = np.array([[1, 1, 2], [2, 1, 2], [2, 1, 1]], dtype=np.uint32)
        self.assertEqual(province_boxes(pixels)[1], (0, 0, 3, 3))


class ProvinceCrossingTests(unittest.TestCase):
    def test_horizontal_wrap_is_checked(self):
        pixels = np.array([[1, 1, 2], [3, 3, 4]], dtype=np.uint32)
        self.assertIn((2, 0), x_crossing_coordinates(pixels))
        self.assertIn((1, 0), x_crossing_coordinates(pixels))

    def test_three_colors_and_vertical_edges_are_valid(self):
        pixels = np.array([[1, 2, 2], [1, 3, 3]], dtype=np.uint32)
        self.assertEqual(x_crossing_coordinates(pixels), [])

    def test_no_vertical_wrap(self):
        pixels = np.array([[1, 1, 2], [1, 1, 1], [3, 3, 4]], dtype=np.uint32)
        self.assertEqual(x_crossing_coordinates(pixels), [])


class RiverRepairTests(unittest.TestCase):
    def test_loop_is_thinned_without_losing_source_or_connectivity(self):
        river = np.full((6, 6), 255, dtype=np.uint8)
        river[1, 1] = 0
        river[1, 2:4] = 4
        river[2, 2:4] = 4
        repaired, changes = river_repairs(river)
        self.assertEqual(1, len(changes))
        self.assertEqual(0, repaired[1, 1])
        self.assertEqual(int((river < 12).sum())-1, len(component(repaired, (1, 1))))
        self.assertEqual(1, int((repaired == 0).sum()))

    def test_bitmap_headers_palettes_and_padding_are_retained(self):
        for mode, shape in [('P', (3, 5)), ('RGB', (3, 5, 3))]:
            image = Image.new(mode, (5, 3))
            if mode == 'P':
                image.putpalette([channel for value in range(256) for channel in (value, value, value)])
            stream = io.BytesIO()
            image.save(stream, format='BMP')
            before = stream.getvalue()
            pixels = np.zeros(shape, dtype=np.uint8)
            pixels[1, 2] = 5
            data = patch_bmp(before, pixels)
            decoded = np.array(Image.open(io.BytesIO(data)))
            self.assertTrue(np.array_equal(pixels, decoded))
            self.assertEqual(len(before), len(data))
            self.assertEqual(before[:54], data[:54])


class StateHistoryTests(unittest.TestCase):
    def test_duplicate_zzz_after_country_history(self):
        self.assertEqual(state_history_count(
            'state = { history = { owner = FRU } manpower = 1 '
            'history = { owner = ZZZ } }'), 2)

    def test_comments_and_quoted_braces_are_not_history_blocks(self):
        self.assertEqual(state_history_count(
            'state = { name = "history = { # }"\n'
            '# history = { owner = ZZZ }\n'
            'history = { owner = FRU } }'), 1)

    def test_dated_effect_does_not_count_as_second_state_history(self):
        self.assertEqual(state_history_count(
            'state = { history = { owner = FRU '
            '100.1.1 = { set_state_flag = history } } }'), 1)

    def test_missing_history(self):
        self.assertEqual(state_history_count('state = { id = 1 }'), 0)


if __name__ == "__main__":
    unittest.main()
