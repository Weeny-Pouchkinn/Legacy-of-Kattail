"""Focus Icon Generator: text and drawn layers, group transforms, stretching, undo and redo."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import copy
import tempfile
import tkinter as tk
import unittest

import numpy as np
from PIL import Image

import focus_icon_model as fim
import layer_art
from focus_icon_ui import FocusIconGenerator

WORLD = SimpleNamespace(docs=SimpleNamespace(revision=0))


def renderer():
    return fim.Renderer(SimpleNamespace(world=WORLD))


def ink_box(image):
    ys, xs = np.where(np.asarray(image)[..., 3] > 127)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def lines(*strokes):
    layer = fim.Layer("draw", color="#ff0000", line_width=4, outline=False)
    draw = renderer()
    for points in strokes:
        fim.add_stroke(layer, points, (88, 100), draw.geometry)
    return layer


class LayerArtTests(unittest.TestCase):
    def icon(self, *layers):
        return renderer().render(fim.Composition(layers=list(layers)))[0]

    def test_a_line_lands_where_it_was_drawn(self):
        self.assertEqual(ink_box(self.icon(lines([(20, 30), (60, 30)]))), (18, 28, 62, 32))

    def test_new_lines_leave_earlier_lines_in_place(self):
        layer = lines([(20, 30), (60, 30)])
        layer.angle, layer.scale, layer.stretch_x, layer.skew, layer.mirror = 30, 1.5, 0.8, 0.3, True
        before = np.asarray(self.icon(layer)).astype(int)
        fim.add_stroke(layer, [(80, 70)], (88, 100), renderer().geometry)
        after = np.asarray(self.icon(layer)).astype(int)
        self.assertGreater(after[70, 80, 3], 200)
        self.assertLess(np.abs(after - before)[:55, :, 3].mean(), 6)

    def test_a_line_can_be_removed_by_pointing_at_it(self):
        layer = lines([(20, 30), (60, 30)], [(20, 60), (60, 60)])
        geometry = renderer().geometry
        self.assertFalse(fim.remove_stroke(layer, 40, 45, 1, (88, 100), geometry))
        self.assertTrue(fim.remove_stroke(layer, 40, 31, 1, (88, 100), geometry))
        self.assertEqual(ink_box(self.icon(layer)), (18, 58, 62, 62))

    def test_text_renders_in_an_installed_font_and_grows_with_scale(self):
        font = layer_art.default_font()
        if not font:
            self.skipTest("no installed fonts")
        layer = fim.Layer("text", text="HH", font=font, font_size=20, color="#00ff00", outline=False, x=5, y=5)
        x0, y0, x1, y1 = ink_box(self.icon(layer))
        layer.stretch_x = 2
        a0, b0, a1, b1 = ink_box(self.icon(layer))
        self.assertAlmostEqual((a1 - a0) / (x1 - x0), 2, delta=0.15)
        self.assertAlmostEqual(b1 - b0, y1 - y0, delta=1)
        layer.font = "no such font"
        self.assertIn("not installed", fim.problems(fim.Composition(layers=[layer]))[0])
        layer.text = " "                                    # nothing typed: nothing drawn
        self.assertIsNone(self.icon(layer).getbbox())

    def test_new_kinds_survive_a_setup(self):
        comp = fim.Composition(layers=[lines([(1, 2), (3, 4)]), fim.Layer("text", text="a\nb", font="Arial", skew=.2)])
        with tempfile.TemporaryDirectory() as tmp, patch.object(fim, "SETUP_DIR", Path(tmp)):
            self.assertEqual(fim.load_setup(fim.save_setup(comp, "x")).layers, comp.layers)

    def test_stretched_shape_covers_the_stretched_circle(self):
        mask = np.ones((40, 40), bool)
        layer = fim.Layer("shape", x=50, y=44, radius=20, stretch_x=1.5, stretch_y=0.5, auto_fit=False, flow_out=0)
        flat, (angle, size, x, y) = fim.stretched_shape(mask, fim.manual_placement(mask, layer), layer)
        self.assertEqual((flat.shape, angle, size, x, y), ((13, 40), 0, 60, 20, 34))


class GroupTransformTests(unittest.TestCase):
    """Every point of every layer has to follow the group's own matrix."""

    def check(self, matrix, uniform=1.0):
        geometry = renderer().geometry
        about = np.array([10.0, 20.0])
        for start in (fim.Layer("shape", x=40, y=30, radius=20, rotation=25, stretch_x=1.4),
                      self.drawing(angle=40, stretch_y=1.3), self.drawing(angle=-75, skew=0.4, mirror=True)):
            layer, geo = copy.deepcopy(start), geometry(start)
            fim.transform_layer(layer, start, geo, matrix, about, geometry, uniform)
            wanted = about + (fim.layer_corners(start, geo) - about) @ matrix.T
            got = fim.layer_corners(layer, geometry(layer))
            self.assertLess(np.abs(got - wanted).max(), 0.8, (start.kind, matrix))     # boxes are whole pixels
            yield start, layer

    @staticmethod
    def drawing(**values):
        layer = lines([(20, 20), (80, 60)])
        for key, value in values.items():
            setattr(layer, key, value)
        return layer

    def test_resize_keeps_proportions_and_scales_the_outline(self):
        for start, layer in self.check(np.eye(2) * 2, 2):
            self.assertEqual((layer.stretch_x, layer.stretch_y, layer.skew),
                             (start.stretch_x, start.stretch_y, start.skew))
            self.assertEqual(layer.outline_width, start.outline_width * 2)

    def test_stretch_and_turn(self):
        for matrix in (np.diag([1.7, 1]), np.diag([1, 0.5]), fim.turn_matrix(33)):
            for start, layer in self.check(matrix):
                self.assertEqual(layer.scale, start.scale)


class EditorTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.attributes("-alpha", 0)
        self.root.geometry("1200x900")
        self.errors = []
        self.root.report_callback_exception = lambda *exc: self.errors.append(exc)
        nothing = lambda *a: None
        store = SimpleNamespace(localisations=dict, neutral_name=lambda t, loc: t)
        app = SimpleNamespace(world=None, save=nothing, discard=nothing, character_store=store)
        self.gen = gen = FocusIconGenerator(self.root, app)
        gen.data = SimpleNamespace(world=WORLD, all_tags=list, ideologies=list)
        gen.renderer = fim.Renderer(gen.data)
        self.folder = tempfile.TemporaryDirectory()
        path = Path(self.folder.name) / "box.png"
        Image.new("RGBA", (20, 10), (255, 0, 0, 255)).save(path)
        gen.comp = fim.Composition(layers=[fim.Layer("image", image=str(path), x=10, y=10),
                                           fim.Layer("image", image=str(path), x=60, y=50)])
        gen.selection = [0]
        gen._present = gen._snapshot()
        self.root.update()
        gen.zoom.set(4)
        gen.view = [20, 60]
        gen.sync_all()

    def tearDown(self):
        self.root.update()
        self.gen.record()                                   # no timer left behind
        self.root.destroy()
        self.folder.cleanup()
        self.assertEqual(self.errors, [])

    def drag(self, start, end, state=0):
        """Press, move and release at icon coordinates."""
        at = [SimpleNamespace(x=p[0] * 4 + 20, y=p[1] * 4 + 60, state=state) for p in (start, end)]
        self.gen.press(at[0])
        if start != end:
            self.gen.motion(at[1])
        self.gen.release(at[1])

    def boxes(self):
        return [tuple(round(v, 1) for v in (l.x, l.y, *self.gen.geometry(l)[2:4])) for l in self.gen.comp.layers]

    def test_shift_click_and_group_drag_undo_and_redo(self):
        self.drag((70, 55), (70, 55), state=1)
        self.assertEqual(self.gen.selection, [0, 1])
        self.drag((70, 55), (75, 57))
        self.assertEqual(self.boxes(), [(15, 12, 20, 10), (65, 52, 20, 10)])
        self.gen.undo()
        self.assertEqual(self.boxes(), [(10, 10, 20, 10), (60, 50, 20, 10)])
        self.assertEqual(self.gen.selection, [0, 1])
        self.gen.redo()
        self.assertEqual(self.boxes(), [(15, 12, 20, 10), (65, 52, 20, 10)])
        self.assertEqual(str(self.gen.redo_button.cget("state")), "disabled")

    def test_group_corner_resizes_the_whole_arrangement(self):
        self.gen.select([0, 1])                             # the group's box is 10,10 to 80,60
        self.drag((80, 60), (150, 110))
        self.assertEqual(self.boxes(), [(10, 10, 40, 20), (110, 90, 40, 20)])
        self.assertEqual({l.stretch_x for l in self.gen.comp.layers}, {1})

    def test_group_side_stretches_one_way(self):
        self.gen.select([0, 1])
        self.drag((80, 35), (150, 90))
        self.assertEqual(self.boxes(), [(10, 10, 40, 10), (110, 50, 40, 10)])

    def test_single_sides_stretch_and_corners_keep_proportions(self):
        self.drag((30, 15), (40, 40))                       # right side: width only
        self.assertEqual(self.boxes()[0], (10, 10, 30, 10))
        self.drag((25, 10), (25, 0))                        # top side: height only, bottom stays
        self.assertEqual(self.boxes()[0], (10, 0, 30, 20))
        self.drag((40, 20), (70, 40))                       # corner: both
        self.assertEqual(self.boxes()[0], (10, 0, 60, 40))
        for _ in range(3):
            self.gen.undo()
        self.assertEqual(self.boxes()[0], (10, 10, 20, 10))

    def test_click_in_a_group_picks_one_layer(self):
        self.gen.select([0, 1])
        self.drag((20, 15), (20, 15))
        self.assertEqual(self.gen.selection, [0])

    def test_group_buttons_and_undo_after_removal(self):
        self.gen.select([0, 1])
        self.gen.duplicate_layer()
        self.assertEqual((len(self.gen.comp.layers), self.gen.selection), (4, [2, 3]))
        self.gen.remove_layer()
        self.gen.undo()
        self.assertEqual(len(self.gen.comp.layers), 4)
        self.gen.undo()
        self.assertEqual(len(self.gen.comp.layers), 2)
        self.gen.undo()                                     # nothing left: no change
        self.assertEqual(len(self.gen.comp.layers), 2)

    def test_draw_and_type(self):
        self.gen.add_drawing()
        self.drag((20, 70), (50, 70))
        self.drag((20, 80), (50, 80))
        self.assertEqual(len(self.gen.layer().strokes), 2)
        self.gen.undo()
        self.assertEqual(len(self.gen.layer().strokes), 1)
        if layer_art.default_font():
            self.gen.add_text()
            left = self.gen.geometry(self.gen.layer())[0]
            self.gen.text_box.delete("1.0", "end")
            self.gen.text_box.insert("1.0", "Longer\ntext")
            self.root.update()
            self.assertEqual(self.gen.layer().text, "Longer\ntext")
            self.assertAlmostEqual(self.gen.geometry(self.gen.layer())[0], left, delta=0.6)
            self.gen.undo()
            self.assertEqual(self.gen.layer().text, "Text")

    def test_the_layer_list_scrolls_and_keeps_its_place(self):
        self.gen.comp.layers += [copy.deepcopy(self.gen.comp.layers[0]) for _ in range(20)]
        self.gen.select([0])
        self.root.update()
        self.assertGreater(self.gen.tree.yview()[0], 0)      # the bottom layer was scrolled into view
        self.assertTrue(self.gen.tree.cget("yscrollcommand"))


if __name__ == "__main__":
    unittest.main()
