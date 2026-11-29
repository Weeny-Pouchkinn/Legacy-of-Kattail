"""Check geographic naming collisions and immediate cardinal neighbours."""
import unittest

import numpy as np
from pyproj import Proj

from restore_moon_state_names import cardinal_neighbour, match_names


class MoonNameTests(unittest.TestCase):
    def test_cardinals_stop_at_the_first_state(self):
        labels = np.array([[7, 8, 8], [2, 1, 3], [4, 4, 4]])
        self.assertEqual(cardinal_neighbour(labels, [1, 1], 0, -1), 8)
        self.assertEqual(cardinal_neighbour(labels, [1, 1], 0, 1), 4)
        self.assertEqual(cardinal_neighbour(labels, [1, 1], 1, 0), 3)
        self.assertEqual(cardinal_neighbour(labels, [1, 1], -1, 0), 2)

    def test_east_west_wraps_within_the_moon(self):
        labels = np.zeros((2, 1472), dtype=int)
        labels[:, :700], labels[:, 700:] = 1, 2
        self.assertEqual(cardinal_neighbour(labels, [0, 0], -1, 0), 2)
        self.assertEqual(cardinal_neighbour(labels, [1471, 0], 1, 0), 1)

    def test_north_south_does_not_wrap(self):
        labels = np.ones((2, 1472), dtype=int)
        self.assertIsNone(cardinal_neighbour(labels, [40, 0], 0, -1))
        self.assertIsNone(cardinal_neighbour(labels, [40, 1], 0, 1))

    def test_colliding_old_centres_still_keep_both_names(self):
        source = {10: {'point': [2, 0]}, 20: {'point': [3, 0]}}
        current = {1: {'pixels': [np.array([1, 2, 3]), np.array([0, 0, 0])], 'centroid': [2, 0]},
                   2: {'pixels': [np.array([4, 5, 6]), np.array([0, 0, 0])], 'centroid': [5, 0]}}
        self.assertEqual(match_names(source, current, [10, 20], [1, 2]), {10: 1, 20: 2})

    def test_van_der_grinten_latitude_is_not_a_linear_disk_stretch(self):
        projection = Proj('+proj=vandg +R=1')
        x, y = projection(0, 45)
        self.assertAlmostEqual(x, 0)
        self.assertAlmostEqual(y / np.pi, np.tan(np.pi / 12), places=7)
        lon, lat = projection(x, y, inverse=True)
        self.assertAlmostEqual(lon, 0)
        self.assertAlmostEqual(lat, 45)


if __name__ == '__main__':
    unittest.main()
