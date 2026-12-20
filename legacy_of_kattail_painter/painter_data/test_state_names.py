"""Localized state/VP names: trimming, generated effects, patterns, list management."""
from pathlib import Path
from types import SimpleNamespace
import re
import tempfile
import unittest

from model import Documents, parse
import state_names_model as snm
from character_model import LOC


class FakeCharacters:
    def __init__(self, docs, root):
        self.docs, self.root = docs, root

    def loc_records(self):
        out = {}
        paths = {p.relative_to(self.root).as_posix() for p in (self.root / "localisation").rglob("*.yml")}
        paths |= {p for p in self.docs.originals if p.endswith(".yml")}
        for rel in sorted(paths):
            for line in self.docs.text(rel).splitlines():
                m = LOC.match(line)
                if m:
                    out.setdefault(m[1], []).append((rel, line, m[3]))
        return out


class FakeGeography:
    def __init__(self, docs, vps):
        self.docs, self.vps = docs, vps

    def victory_points(self):
        return {p: {"state": s, "value": 5} for p, s in self.vps.items()}

    def set_loc(self, preferred, key, name):
        text = self.docs.text(preferred) or "l_english:\n"
        lines = [l for l in text.splitlines() if not l.strip().startswith(key + ":")]
        self.docs.replace(preferred, "\n".join(lines + [f' {key}:0 "{name}"']) + "\n")

    def organise_vp_localisation(self):
        pass


DEFAULT_LOC = ('﻿l_english:\n STATE_1:0 "Alpha"\n STATE_2:0 "Beta"\n STATE_3:0 "Gamma"\n'
               ' VICTORY_POINTS_10:0 "Tenville"\n VICTORY_POINTS_20:0 "Twentyburg"\n')
EFFECTS_TEXT = "# old\r\nrename_state_katzen = {\r\n\tset_state_name = OLD\r\n}\r\n\r\n# keep me\r\ncreate_petite_charles = {}\r\n"


class StateNamesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "localisation/english/geography").mkdir(parents=True)
        (root / "localisation/english/geography/LOK_state_names_l_english.yml").write_text(DEFAULT_LOC, encoding="utf-8")
        (root / "common/scripted_effects").mkdir(parents=True)
        (root / snm.EFFECTS).write_bytes(EFFECTS_TEXT.encode())
        (root / "legacy_of_kattail_painter/painter_data").mkdir(parents=True)
        docs = Documents(root)
        states = {1: SimpleNamespace(name="STATE_1"), 2: SimpleNamespace(name="STATE_2"),
                  3: SimpleNamespace(name="STATE_3")}
        self.world = SimpleNamespace(root=root, docs=docs, states=states)
        self.names = snm.StateNames(self.world, FakeCharacters(docs, root), FakeGeography(docs, {10: 1, 20: 2}))
        self.ktz = snm.NameList("KTZ", "Katzen", "rename_state_katzen", "state_name_katzen")
        self.bas = snm.NameList("BASILISK", "Basilisk", "rename_state_basilisk", "state_name_basilisk",
                                state_pattern="Sector #{hex3}", vp_pattern="Torment Nexus #{hex4}")
        self.names.save_lists([self.ktz, self.bas])
        self.entries = {"KTZ": {"STATE_1_KTZ": snm.Entry("Alpha"),          # same as default: copied
                                "STATE_2_KTZ": snm.Entry("Betakatz"),
                                "VICTORY_POINTS_10_KTZ": snm.Entry("Zehnstadt", "0", "!"),
                                "VICTORY_POINTS_99_KTZ": snm.Entry("Old place")},   # not a VP any more
                        "BASILISK": {}}

    def tearDown(self):
        self.tmp.cleanup()

    def effects(self):
        return self.world.docs.text(snm.EFFECTS)

    def effect_block(self, name):
        text = self.effects()
        node = next(n for n in parse(text) if n.key == name)
        return text[node.start:node.end]

    def test_complete_separate_files_and_unused_kept(self):
        self.names.sync(self.entries)
        text = self.world.docs.text(self.ktz.state_path)
        self.assertTrue(text.startswith("l_english:\r\n"))
        self.assertIn('STATE_1_KTZ:0 "Alpha"', text)
        self.assertNotIn("VICTORY_POINTS_", text)
        self.assertEqual(self.ktz.state_path, 'localisation/english/geography/katzen/LOK_katzen_state_names_l_english.yml')
        self.assertIn(' STATE_2_KTZ:0 "Betakatz"', text)
        text = self.world.docs.text(self.ktz.vp_path)
        self.assertNotIn("STATE_", text)
        self.assertIn(' VICTORY_POINTS_10_KTZ:0 "Zehnstadt"', text)
        self.assertLess(text.index("# 1 - Alpha"), text.index("# 2 - Beta"))
        self.assertIn("# Unused:", text)
        self.assertGreater(text.index("VICTORY_POINTS_99_KTZ"), text.index("# Unused:"))
        self.assertTrue(self.world.docs._blob(self.ktz.state_path, self.world.docs.drafts[self.ktz.state_path]).startswith(b"\xef\xbb\xbf"))

    def test_effect_covers_only_states_with_names_and_resets_the_rest(self):
        self.names.sync(self.entries)
        block = self.effect_block("rename_state_katzen")
        self.assertIn("limit = { state = 1 }", block)            # VP 10 has a Katzen name
        self.assertIn("reset_state_name = yes", block)           # state 1's own name is the default
        self.assertIn("set_province_name = {\r\n\t\t\tid = 10\r\n\t\t\tname = VICTORY_POINTS_10_KTZ\r\n\t\t}", block)
        self.assertIn("set_state_name = STATE_2_KTZ", block)
        self.assertIn("reset_province_name = 20", block)         # VP 20 has no Katzen name
        self.assertNotIn("state = 3", block)                     # no Katzen names: does nothing
        self.assertNotIn("99", block)
        self.assertIn("clr_state_flag = state_name_basilisk", self.effect_block("clear_state_rename_flags"))
        self.assertIn("reset_province_name = 20", self.effect_block("reset_state_names"))
        self.assertIn("create_petite_charles = {}", self.effects())
        self.assertIn("# keep me\r\ncreate_petite_charles", self.effects())
        self.assertNotIn("OLD", self.effects())
        parse(self.effects())
        from script_format import format_changes          # Save formats scripts: must keep this layout
        self.assertEqual(format_changes(snm.EFFECTS, EFFECTS_TEXT, self.effects()), self.effects())

    def test_patterns_fill_every_state_and_vp_and_overrides_win(self):
        self.names.sync(self.entries)
        text = self.world.docs.text(self.bas.state_path)
        self.assertIn(' STATE_3_BASILISK:0 "Sector #003"', text)
        self.assertIn(' VICTORY_POINTS_20_BASILISK:0 "Torment Nexus #0014"', self.world.docs.text(self.bas.vp_path))
        self.world.states[300] = SimpleNamespace(name="STATE_300")       # a new state appears
        self.names.sync()
        self.assertIn(' STATE_300_BASILISK:0 "Sector #12C"', self.world.docs.text(self.bas.state_path))
        self.assertIn("limit = { state = 300 }", self.effect_block("rename_state_basilisk"))
        self.assertNotIn("state = 300", self.effect_block("rename_state_katzen"))
        self.names.set_names(1, {"BASILISK": {"STATE_1_BASILISK": "Hive One"}})
        rows = dict((l.id if l != "Default" else l, r) for l, r in self.names.rows(1))
        row = rows["BASILISK"][0]
        self.assertEqual((row.value, row.explicit, row.pattern), ("Hive One", True, "Sector #001"))
        self.names.set_names(1, {"BASILISK": {"STATE_1_BASILISK": ""}})      # clearing brings the pattern back
        self.assertIn(' STATE_1_BASILISK:0 "Sector #001"', self.world.docs.text(self.bas.state_path))

    def test_editing_names_updates_the_effect(self):
        self.names.sync(self.entries)
        self.names.set_names(3, {"KTZ": {"STATE_3_KTZ": "Gammakatz"}})
        self.assertIn("set_state_name = STATE_3_KTZ", self.effect_block("rename_state_katzen"))
        self.names.set_names(2, {"KTZ": {"STATE_2_KTZ": "Beta"}})          # back to the default: gone
        self.assertNotIn("state = 2", self.effect_block("rename_state_katzen"))
        self.assertIn('STATE_2_KTZ:0 "Beta"', self.world.docs.text(self.ktz.state_path))
        self.names.set_names(2, {"Default": {"STATE_2": "Bravo"}})
        self.assertIn('STATE_2:0 "Bravo"', self.world.docs.text("localisation/english/geography/LOK_state_names_l_english.yml"))

    def test_new_list_and_delete(self):
        self.names.sync(self.entries)
        est = snm.NameList("KUS", "Estalai", "rename_state_kusnurk", "state_name_kusnurk")
        self.names.add_list(est)
        self.assertIn("rename_state_kusnurk = {\r\n}", self.effects())        # empty list: does nothing
        self.assertIn("clr_state_flag = state_name_kusnurk", self.effects())
        self.names.set_names(1, {"KUS": {"STATE_1_KUS": "Alfa"}})
        self.assertIn("set_state_name = STATE_1_KUS", self.effect_block("rename_state_kusnurk"))
        with self.assertRaises(ValueError):
            self.names.add_list(snm.NameList("KUS", "Again", "rename_x", "flag_x"))
        with self.assertRaises(ValueError):
            self.names.add_list(snm.NameList("NEW", "Bad", "rename_state_katzen", "flag_y"))
        renamed = snm.NameList("KUS", "Estalai", "rename_state_estalai", "state_name_kusnurk")
        self.names.update_list("KUS", renamed)
        self.assertNotIn("rename_state_kusnurk", self.effects())
        self.assertIn("rename_state_estalai = {", self.effects())
        self.names.delete_list("KUS")
        self.assertNotIn("rename_state_estalai", self.effects())
        for path in est.paths:
            self.assertIsNone(self.world.docs.drafts[path])

    def test_new_state_and_vp_follow_defaults_after_reload(self):
        self.names.sync(self.entries)
        self.world.states[4] = SimpleNamespace(name="STATE_4")
        self.names.geography.vps[30] = 4
        self.names.set_names(4, {"Default": {"STATE_4": "Delta", "VICTORY_POINTS_30": "Port"}})
        self.assertIn('STATE_4_KTZ:0 "Delta"', self.world.docs.text(self.ktz.state_path))
        self.assertIn('VICTORY_POINTS_30_KTZ:0 "Port"', self.world.docs.text(self.ktz.vp_path))
        self.assertNotIn("state = 4", self.effect_block(self.ktz.effect))
        self.assertIn('VICTORY_POINTS_30_BASILISK:0 "Torment Nexus #001E"', self.world.docs.text(self.bas.vp_path))
        self.world.docs.save()
        root = self.world.docs.root
        docs = self.world.docs = Documents(root)
        names = snm.StateNames(self.world, FakeCharacters(docs, root), FakeGeography(docs, {10: 1, 20: 2, 30: 4}))
        self.assertEqual(names.sync(), [])
        names.set_names(4, {"KTZ": {"VICTORY_POINTS_30_KTZ": "Hafen"}})
        names.set_names(4, {"Default": {"STATE_4": "New Delta", "VICTORY_POINTS_30": "New Port"}})
        self.assertIn('STATE_4_KTZ:0 "New Delta"', docs.text(self.ktz.state_path))
        self.assertIn('VICTORY_POINTS_30_KTZ:0 "Hafen"', docs.text(self.ktz.vp_path))
        names.set_names(4, {"KTZ": {"VICTORY_POINTS_30_KTZ": ""}})
        self.assertIn('VICTORY_POINTS_30_KTZ:0 "New Port"', docs.text(self.ktz.vp_path))
        self.assertNotIn("state = 4", self.effect_block(self.ktz.effect))

    def test_disabled_vps_and_folder_collisions(self):
        self.names.sync(self.entries)
        self.ktz.vps = False
        self.names.update_list("KTZ", self.ktz)
        self.assertIn("# Unused:", self.world.docs.text(self.ktz.vp_path))
        self.assertNotIn("VICTORY_POINTS_10_KTZ", self.effect_block(self.ktz.effect))
        self.ktz.vps = True
        self.names.update_list("KTZ", self.ktz)
        self.assertIn("VICTORY_POINTS_10_KTZ", self.effect_block(self.ktz.effect))
        with self.assertRaises(ValueError):
            self.names.add_list(snm.NameList("KATZEN", "Another", "rename_x", "flag_x"))

    def test_editing_a_copy_directly_and_blank_vp(self):
        self.names.geography.vps[34] = 1
        self.names.sync(self.entries)
        self.assertEqual(self.names.sync(), [])
        path = self.ktz.state_path
        self.world.docs.replace(path, self.world.docs.text(path).replace('"Alpha"', '"Alfa"'))
        self.names.sync()
        self.assertIn("set_state_name = STATE_1_KTZ", self.effect_block(self.ktz.effect))

    def test_bad_settings_are_refused(self):
        for bad in (snm.NameList("ktz", "x", "a", "b"), snm.NameList("NEW", "x", "a b", "c"),
                    snm.NameList("NEW", "x", "a", "b", state_pattern="#{nope}"),
                    snm.NameList("NEW", "", "a", "b")):
            with self.assertRaises(ValueError):
                snm.check_list(bad)

    def test_undo_reverts_an_edit_in_one_step(self):
        self.names.sync(self.entries)
        before = (self.world.docs.text(self.ktz.state_path), self.effects())
        self.names.set_names(3, {"KTZ": {"STATE_3_KTZ": "Gammakatz"}})
        self.world.docs.undo()
        self.assertEqual((self.world.docs.text(self.ktz.state_path), self.effects()), before)


if __name__ == "__main__":
    unittest.main()
