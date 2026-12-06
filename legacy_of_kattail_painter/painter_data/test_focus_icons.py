"""Focus Icon Generator model: naming, .gfx merge, layer rules, setups, warps, spans."""
from pathlib import Path
from unittest.mock import patch
import json
import tempfile
import unittest

import numpy as np
from PIL import Image

import focus_icon_model as fim
from model import parse


SAMPLE_GFX = (
    'spriteTypes = {\r\n'
    '\tSpriteType = {\r\n\t\tname = "KEEP_ME"\r\n\t\ttexturefile = "gfx/a.tga"\r\n\t}\r\n'
    '\tSpriteType = {\r\n\t\tname = "LOK_x_AAA"\r\n\t\ttexturefile = "gfx/old.tga"\r\n\t}\r\n'
    '\tSpriteType = {\r\n\t\tname = "LOK_x_AAA_shine"\r\n\t\ttexturefile = "gfx/old.tga"\r\n'
    '\t\teffectFile = "gfx/FX/buttonstate.lua"\r\n\t}\r\n'
    '}\r\n')


class NamingTests(unittest.TestCase):
    def test_batch_and_bespoke_names(self):
        rows = fim.batch_outputs("attack_2", ["AAA", "BBB"])
        self.assertEqual(rows[0], ("AAA", "LOK_attack_2_AAA",
                                   "gfx/interface/goals/country_targets/attack_2/LOK_attack_2_AAA.tga"))
        self.assertEqual(fim.bespoke_output("LOK_develop_chalsace"),
                         ("LOK_develop_chalsace", "gfx/interface/goals/country_targets/LOK_develop_chalsace.tga"))

    def test_output_folder_inside_goals(self):
        self.assertEqual(fim.bespoke_output("LOK_x", "KUS")[1], "gfx/interface/goals/KUS/LOK_x.tga")
        self.assertEqual(fim.batch_outputs("attack_1", ["AAA"], "KUS")[0][2],
                         "gfx/interface/goals/KUS/attack_1/LOK_attack_1_AAA.tga")
        with self.assertRaises(ValueError):
            fim.bespoke_output("LOK_x", "../escape")
        self.assertEqual(fim.GFX_FILE, "interface/lok_national_focus_icons.gfx")

    def test_icon_types_name_size_and_place_icons(self):
        self.assertEqual(fim.bespoke_output("KUS_spirit", "", "idea"),
                         ("GFX_idea_KUS_spirit", "gfx/interface/ideas/KUS_spirit.tga"))
        self.assertEqual(fim.bespoke_output("GFX_idea_KUS_spirit", "KUS", "idea"),       # prefix not doubled
                         ("GFX_idea_KUS_spirit", "gfx/interface/ideas/KUS/KUS_spirit.tga"))
        self.assertEqual(fim.batch_outputs("claims", ["AAA"], "", "decision")[0],
                         ("AAA", "GFX_decision_LOK_claims_AAA", "gfx/interface/decisions/claims/LOK_claims_AAA.tga"))
        self.assertEqual(fim.bespoke_output("cat", "", "decision_category")[0], "GFX_decision_category_cat")
        self.assertEqual({k: v.size for k, v in fim.ICON_TYPES.items()},
                         {"focus": (100, 88), "idea": (60, 68), "decision": (33, 32), "decision_category": (52, 40)})
        self.assertEqual(fim.icon_type("decision").gfx, "interface/lok_decisions.gfx")
        out = fim.merge_sprites("", [("GFX_idea_x", "gfx/interface/ideas/x.tga")], shine=False)
        self.assertEqual(fim.sprite_names(out), ["GFX_idea_x"])
        self.assertIn(chr(13) + chr(10), out)                          # new sprite files get CRLF

    def test_type_switch_scales_layers_and_empties_mismatched_background(self):
        comp = fim.default_composition("focus")
        comp.layers.append(fim.Layer("flag", tag="AAA", x=20, y=10, scale=1.0))
        fim.convert_type(comp, "idea")
        self.assertEqual((comp.icon_type, comp.background, comp.output_folder), ("idea", "", ""))
        self.assertAlmostEqual(comp.layers[1].x, 12.0)
        self.assertLess(comp.layers[1].scale, 1.0)
        self.assertEqual(fim.problems(comp), [])              # an empty background is fine

    def test_bad_names_are_refused(self):
        for bad in ("", "has space", "../x", "a-b"):
            with self.assertRaises(ValueError):
                fim.check_name(bad)


class GfxMergeTests(unittest.TestCase):
    def test_replaces_same_names_and_keeps_others(self):
        out = fim.merge_sprites(SAMPLE_GFX, [("LOK_x_AAA", "gfx/new.tga"), ("LOK_x_BBB", "gfx/b.tga")])
        names = fim.sprite_names(out)
        self.assertEqual(names.count("LOK_x_AAA"), 1)
        self.assertEqual(names.count("LOK_x_AAA_shine"), 1)
        self.assertIn("KEEP_ME", names)
        self.assertIn("LOK_x_BBB_shine", names)
        self.assertNotIn("gfx/old.tga", out)
        self.assertIn("\r\n", out)
        self.assertNotIn("\n", out.replace("\r\n", ""))   # CRLF kept
        parse(out.replace("\r\n", "\n"))                     # still valid script

    def test_names_match_whatever_the_case(self):
        out = fim.merge_sprites(SAMPLE_GFX, [("lok_X_aaa", "gfx/new.tga")])
        lowered = [n.lower() for n in fim.sprite_names(out)]
        self.assertEqual(lowered.count("lok_x_aaa"), 1)
        self.assertEqual(lowered.count("lok_x_aaa_shine"), 1)
        text, removed = fim.remove_sprites(SAMPLE_GFX, ["LOK_X_AAA", "keep_me"])
        self.assertEqual(sorted(n for n, _ in removed), ["KEEP_ME", "LOK_x_AAA"])
        self.assertEqual(fim.sprite_names(text), ["LOK_x_AAA_shine"])

    def test_creates_a_file_from_nothing(self):
        out = fim.merge_sprites("", [("LOK_new", "gfx/n.tga")])
        self.assertEqual(fim.sprite_names(out), ["LOK_new", "LOK_new_shine"])
        self.assertIn('animationtexturefile = "gfx/interface/goals/shine_overlay.dds"', out)


class LayerRuleTests(unittest.TestCase):
    def comp(self, *layers):
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            Image.new("RGBA", (100, 88)).save(f.name)
        self.addCleanup(Path(f.name).unlink)
        return fim.Composition(background=f.name, layers=list(layers))

    def test_batch_mode_follows_dynamic_layers(self):
        self.assertFalse(self.comp(fim.Layer("shape", tag="AAA")).is_batch)
        self.assertTrue(self.comp(fim.Layer("shape", dynamic=True)).is_batch)

    def test_one_dynamic_layer_per_kind(self):
        c = self.comp(fim.Layer("shape", dynamic=True), fim.Layer("shape", dynamic=True),
                      fim.Layer("flag", dynamic=True))
        problems = fim.problems(c)
        self.assertTrue(any("dynamic country shape" in p for p in problems))
        self.assertFalse(any("dynamic flag" in p for p in problems))

    def test_fixed_layers_need_a_target(self):
        problems = fim.problems(self.comp(fim.Layer("flag"), fim.Layer("shape")))
        self.assertEqual(len([p for p in problems if "choose" in p.lower()]), 2)
        self.assertEqual(fim.problems(self.comp(fim.Layer("shape", states=[1, 2]))), [])

    def test_dict_round_trip_ignores_unknown_fields(self):
        c = self.comp(fim.Layer("flag", tag="AAA", mirror=True), fim.Layer("image", image="x.png", x=3))
        data = c.to_dict()
        data["layers"][0]["future_field"] = 1
        back = fim.Composition.from_dict(json.loads(json.dumps(data)))
        self.assertEqual(back.layers[0].tag, "AAA")
        self.assertTrue(back.layers[0].mirror)
        self.assertEqual(back.layers[1].x, 3)


class SetupTests(unittest.TestCase):
    def test_setup_copies_static_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            bg, piece = tmp / "bg.png", tmp / "gun.png"
            Image.new("RGBA", (100, 88), (9, 9, 9, 255)).save(bg)
            Image.new("RGBA", (10, 10), (200, 0, 0, 255)).save(piece)
            comp = fim.Composition(background=str(bg), layers=[fim.Layer("image", image=str(piece)),
                                                               fim.Layer("shape", dynamic=True)])
            with patch.object(fim, "SETUP_DIR", tmp / "setups"):
                folder = fim.save_setup(comp, "conquer")
                bg.unlink(); piece.unlink()                 # originals gone: the setup is self-contained
                back = fim.load_setup(folder)
                self.assertEqual(fim.setup_names(), ["conquer"])
            self.assertTrue(Path(back.background).is_file())
            self.assertTrue(Path(back.layers[0].image).is_file())
            self.assertTrue(back.layers[1].dynamic)


class WarpTests(unittest.TestCase):
    def test_perspective_maps_the_corners(self):
        quad = [(2, 3), (60, 5), (58, 40), (4, 44)]
        h = fim.perspective_unit_square(quad)
        for (u, v), target in zip([(0, 0), (1, 0), (1, 1), (0, 1)], quad):
            x, y, w = h @ np.array([u, v, 1.0])
            self.assertAlmostEqual(x / w, target[0])
            self.assertAlmostEqual(y / w, target[1])

    def test_bezier_patch_hits_its_corners(self):
        grid = np.array([[x * 10, y * 7] for y in range(4) for x in range(4)], float)
        corners = fim.bezier_patch(grid, np.array([0, 1, 1, 0.0]), np.array([0, 0, 1, 1.0]))
        np.testing.assert_allclose(corners, [[0, 0], [30, 0], [30, 21], [0, 21]])

    def test_puppet_without_deformation_is_identity(self):
        original = np.array([[0, 0], [10, 0], [0, 10], [10, 10]], float)
        tris = np.array([[0, 1, 2], [1, 3, 2]])
        pts = np.array([[2, 3], [8, 8], [5, 1]], float)
        np.testing.assert_allclose(fim.puppet(pts, original, original, tris), pts)

    def test_bundled_templates_render_and_mirror(self):
        flag = Image.new("RGB", (82, 52), (200, 30, 30))
        flag.paste((30, 30, 200), (0, 0, 41, 52))            # blue hoist half
        for name in fim.template_names():
            t = fim.flag_template(name)
            out = t.render(flag)
            self.assertEqual(out.shape[:2], (t.size[1], t.size[0]))
            self.assertGreater(out[..., 3].max(), 0.9)
            mirrored = t.render(flag, mirror=True)
            self.assertEqual(mirrored.shape, out.shape)

    def test_outline_pads_and_darkens_the_edge(self):
        layer = np.zeros((10, 10, 4), np.float32)
        layer[3:7, 3:7] = (1, 1, 1, 1)
        out = fim.outlined(layer)
        p = fim.OUTLINE_PAD + 1                            # default width 1 px
        self.assertEqual(out.shape[:2], (10 + 2 * p, 10 + 2 * p))
        self.assertGreater(out[p + 2, p + 2, 3], 0.5)     # just outside the square: outline
        self.assertLess(out[p + 2, p + 2, :3].max(), 0.5)


class TransformAndOutputTests(unittest.TestCase):
    def test_rotation_keeps_content_and_grows_canvas(self):
        layer = np.zeros((10, 20, 4), np.float32)
        layer[...] = (1, 0, 0, 1)
        out = fim.rotate_rgba(layer, 90)
        self.assertEqual(out.shape[:2], (20, 10))
        self.assertAlmostEqual(float(out[..., 3].sum()), 200, delta=20)
        self.assertIs(fim.rotate_rgba(layer, 0), layer)

    def test_geometry_is_centred_on_the_unrotated_box(self):
        renderer = fim.Renderer.__new__(fim.Renderer)
        renderer._images = {}
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            Image.new("RGBA", (40, 20)).save(f.name)
        self.addCleanup(Path(f.name).unlink)
        cx, cy, w, h, angle = renderer.geometry(fim.Layer("image", image=f.name, x=10, y=5, scale=0.5, angle=30))
        self.assertEqual((cx, cy, w, h, angle), (20, 10, 20, 10, 30))
        self.assertEqual(renderer.geometry(fim.Layer("shape", x=4, y=6, radius=9, rotation=-5)), (4, 6, 18, 18, -5))

    def test_write_outside_mirrors_the_mod_layout(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(fim, "OUTSIDE_DIR", Path(tmp)):
            items = [(s, p, Image.new("RGBA", (100, 88))) for _, s, p in fim.batch_outputs("diplo", ["AAA", "BBB"])]
            folder = fim.write_outside(items, "diplo")
            self.assertTrue((folder / "gfx/interface/goals/country_targets/diplo/LOK_diplo_BBB.tga").is_file())
            gfx = (folder / "interface/lok_national_focus_icons_diplo.gfx").read_bytes().decode("utf-8")
            self.assertEqual(fim.sprite_names(gfx), ["LOK_diplo_AAA", "LOK_diplo_AAA_shine",
                                                     "LOK_diplo_BBB", "LOK_diplo_BBB_shine"])
            self.assertIn("\r\n", gfx)

    def test_only_listed_tags_skip_filters_but_not_excludes(self):
        d = object.__new__(fim.MapData)
        d.world = type("W", (), {"country_paths": {"AAA": "", "BBB": "", "SPC": ""}})()
        d.all_tags = lambda: ["AAA", "BBB", "SPC"]
        d.non_playable = lambda: {"SPC"}
        d.territory = lambda tag, cores_fallback=True: ({1}, "owned")
        d.span = lambda provinces: 0.9                # everything looks elongated
        d.flag = lambda tag, ideology="ruling": object()
        comp = fim.Composition(layers=[fim.Layer("shape", dynamic=True)], include=["SPC", "AAA", "XXX"], exclude=["AAA"])
        tags, skipped = d.batch_tags(comp)
        self.assertEqual(tags, ["SPC"])                  # only listed tags, filters skipped
        self.assertEqual(skipped, {"AAA": "excluded", "XXX": "unknown tag"})
        comp.include = []
        self.assertEqual(d.batch_tags(comp)[0], [])        # every tag again: all elongated or space


class FlagFillAndSavedShapeTests(unittest.TestCase):
    def test_batch_flag_fill_makes_a_batch(self):
        fixed = fim.Layer("shape", tag="AUR", fill="flag")
        self.assertFalse(fim.Composition(layers=[fixed]).is_batch)
        fixed.fill_tag = "KUS"
        self.assertFalse(fim.Composition(layers=[fixed]).is_batch)
        fixed.fill_tag = fim.BATCH_TAG
        self.assertTrue(fim.Composition(layers=[fixed]).is_batch)
        self.assertIn("flag of batch tag", fixed.label())

    def test_saved_shape_round_trip(self):
        layer = fim.Layer("shape", states=[218, 225], fill="flag", fill_tag="AUR", outline_width=2, x=40)
        with tempfile.TemporaryDirectory() as tmp, patch.object(fim, "SAVED_SHAPE_DIR", Path(tmp)):
            fim.save_shape(layer, "greater_chalsace")
            self.assertEqual(fim.saved_shape_names(), ["greater_chalsace"])
            back = fim.load_shape("greater_chalsace")
        self.assertEqual((back.states, back.fill_tag, back.outline_width, back.x), ([218, 225], "AUR", 2, 40))
        self.assertEqual(back.name, "greater_chalsace")
        with self.assertRaises(ValueError):
            fim.save_shape(fim.Layer("flag"), "nope")


class LibraryAndMaskTests(unittest.TestCase):
    def pdn(self, folder, image):
        """A minimal Paint.NET file: PDN3 header whose thumbnail is the full image."""
        import base64
        import io
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        xml = (f'<pdnImage width="{image.width}" height="{image.height}" layers="1"><custom>'
               f'<thumb png="{base64.b64encode(buf.getvalue()).decode()}" /></custom></pdnImage>').encode()
        path = folder / "frame.pdn"
        path.write_bytes(b"PDN3" + len(xml).to_bytes(3, "little") + xml + b"\x00\x01rest")
        return path

    def test_pdn_reads_the_flattened_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            img = Image.new("RGBA", (100, 88), (120, 30, 40, 255))
            got = fim.open_image(self.pdn(Path(tmp), img))
            self.assertEqual(got.size, (100, 88))
            self.assertEqual(got.getpixel((5, 5)), (120, 30, 40, 255))

    def test_library_finds_the_same_pixels_in_another_format(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(fim, "LIBRARY_DIR", Path(tmp) / "lib"):
            tmp = Path(tmp)
            img = Image.new("RGBA", (10, 8), (1, 2, 3, 255))
            png = tmp / "a.png"
            img.save(png)
            self.assertIsNone(fim.library_duplicate(png))
            saved = fim.library_add("images", self.pdn(tmp, img), "Same thing")
            self.assertEqual(fim.library_duplicate(png), saved)
            self.assertEqual([n for n, _ in fim.library_entries("images")], ["Same thing"])
            with self.assertRaises(FileExistsError):
                fim.library_add("images", png, "Same thing")

    def test_mask_paint_reveal_and_soft_or_sharp_levels(self):
        layer = fim.Layer("shape")
        fim.paint_mask(layer, (20, 30), 10, 10, 4)
        big = fim.mask_array(layer, (20, 30))
        self.assertEqual(big.shape, (20 * fim.SS, 30 * fim.SS))
        self.assertAlmostEqual(float(big[40, 40]), 1.0)
        fim.paint_mask(layer, (20, 30), 10, 10, 2, hide=False)
        self.assertAlmostEqual(float(fim.mask_array(layer, (20, 30))[40, 40]), 0.0)
        layer.mask_soft = False
        _, sharp = fim.mask_levels(layer, (20, 30))
        self.assertTrue(set(np.unique(sharp)) <= {0.0, 1.0})
        layer.mask_soft = True
        _, soft = fim.mask_levels(layer, (20, 30))
        self.assertTrue(((soft > 0) & (soft < 1)).any())
        fim.paint_mask(layer, (20, 30), 10, 10, 9, hide=False)
        self.assertEqual(layer.mask, "")                    # fully revealed: nothing stored

    def test_cut_edge_outline_option(self):
        layer = np.zeros((40, 40), bool)
        layer[5:35, 5:35] = True
        common = dict(placement=(0, 30, 5, 5), canvas=(40, 40), fill_rgb=(200, 200, 200))
        style = fim.Layer("shape", outline_width=2)
        cut = np.zeros((40 * fim.SS, 40 * fim.SS), np.float32)
        cut[20 * fim.SS:] = 1                                # hide the lower half
        clean = fim.render_shape(layer, layer=style, **common).copy()
        clean[..., 3] *= 1 - (cut.reshape(40, fim.SS, 40, fim.SS).mean((1, 3)))
        traced = fim.render_shape(layer, layer=style, cut=cut, **common)
        row = 20                                             # just past the cut line: the outline grows into it
        self.assertLess(clean[row, 20, 3], 0.2)              # clean cut: nothing there
        self.assertGreater(traced[row, 20, 3], 0.8)          # traced cut: the dark outline
        self.assertLess(traced[row, 20, :3].max(), 0.2)


class SpanTests(unittest.TestCase):
    def data(self, columns):
        """MapData stub whose provinces cover the given [lo, hi] columns of a 100-wide map."""
        d = object.__new__(fim.MapData)
        lo = np.array([c[0] for c in columns] + [100], np.int32)
        hi = np.array([c[1] for c in columns] + [-1], np.int32)
        d._columns = (lo, hi, 100)
        d._lookup_size = len(lo)
        return d

    def test_seam_crossing_country_is_not_elongated(self):
        d = self.data([(0, 4), (95, 99)])
        self.assertAlmostEqual(d.span({0, 1}), 0.10)

    def test_band_round_the_world_is_elongated(self):
        d = self.data([(0, 40), (35, 80), (75, 99)])
        self.assertEqual(d.span({0, 1, 2}), 1.0)
        self.assertGreaterEqual(d.span({0, 1}), fim.ELONGATED_SPAN)


class SidewaysPoleTests(unittest.TestCase):
    def test_flag_never_tints_the_pole(self):
        template = fim.flag_template("Flag Sideways")
        seg = template.spec["bare"][0]
        for mirror in (False, True):
            out = template.render(Image.new("RGB", (3, 2), (255, 0, 0)), 1.0, mirror=mirror)
            for s in np.linspace(0.05, 0.95, 40):
                x, y = np.add(seg["from"], s * np.subtract(seg["to"], seg["from"]))
                if mirror:
                    x = template.size[0] - x
                r, g, b, a = out[int(y), int(x)]
                if a > 0.5:
                    self.assertLess(r - (g + b) / 2, 0.08, (mirror, x, y))


class AssignIconTests(unittest.TestCase):
    def assign(self, text, kind, code, sprite):
        nodes = dict(fim._target_nodes(text, kind))
        out = fim.set_assignment(text, nodes[code], fim.ASSIGN_KEY[kind], fim.assigned_value(sprite, kind))
        parse(out)
        return out

    def test_focus_icon_is_replaced_in_place(self):
        text = "focus_tree = {\r\n\tfocus = {\r\n\t\tid = A\r\n\t\ticon = OLD # keep\r\n\t\tx = 1\r\n\t}\r\n}\r\n"
        self.assertEqual(self.assign(text, "focus", "A", "LOK_new"), text.replace("OLD", "LOK_new"))

    def test_missing_assignment_goes_after_id_with_the_block_indent(self):
        text = "focus_tree = {\n\tfocus = {\n\t\tid = A # c\n\t\tx = 1\n\t}\n}\n"
        out = self.assign(text, "focus", "A", "LOK_new")
        self.assertIn("\t\tid = A # c\n\t\ticon = LOK_new\n\t\tx = 1", out)

    def test_extra_and_dynamic_assignments_collapse_to_one(self):
        text = ("cat = {\r\n\tdec = {\r\n\t\ticon = { key = a trigger = { always = yes } }\r\n"
                "\t\tcost = 5\r\n\t\ticon = b\r\n\t}\r\n}\r\n")
        out = self.assign(text, "decision", "dec", "GFX_decision_KUS_new")
        self.assertEqual(out, "cat = {\r\n\tdec = {\r\n\t\ticon = KUS_new\r\n\t\tcost = 5\r\n\t}\r\n}\r\n")

    def test_idea_picture_and_category_icon(self):
        ideas = "ideas = {\n\tcountry = {\n\t\tKUS_x = {\n\t\t\tmodifier = { a = 1 }\n\t\t}\n\t}\n}\n"
        out = self.assign(ideas, "idea", "KUS_x", "GFX_idea_KUS_spirit")
        self.assertIn("KUS_x = {\n\t\t\tpicture = KUS_spirit\n\t\t\tmodifier", out)
        cats = "my_cat = { priority = 5 }\n"
        self.assertEqual(self.assign(cats, "decision_category", "my_cat", "GFX_decision_category_c"),
                         "my_cat = { icon = c priority = 5 }\n")

    def test_other_things_are_untouched(self):
        text = "a_cat = {\n\ticon = keep\n\tdec = {\n\t\ticon = old\n\t}\n}\n"
        out = self.assign(text, "decision", "dec", "GFX_decision_n")
        self.assertIn("\ticon = keep\n", out)
        self.assertIn("\t\ticon = n\n", out)


if __name__ == "__main__":
    unittest.main()
