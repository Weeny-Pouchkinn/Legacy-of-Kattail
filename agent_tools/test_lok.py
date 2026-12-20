"""Run with python -B agent_tools/test_lok.py."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import country_overview as co
import lok
from lok_audit import facts, duplicates, check
from check import Report
from lok_edit import Draft, generate


class LookupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        folder = self.root / "events"
        folder.mkdir()
        self.path = folder / "ABC_events.txt"
        self.path.write_bytes(b'\xef\xbb\xbf# keep\r\ncountry_event = {\r\n\tid = test.1\r\n'
                              b'\toption = { name = test.1.b log = "# }" }\r\n}\r\n')
        self.enterContext(patch.multiple(lok, ROOT=self.root, CACHE=self.root / "db.sqlite"))

    def test_edit(self):
        before = self.path.read_bytes()
        draft = Draft(self.path).edit("test.1", "example = yes", option="b", append=True)
        self.assertIn("example", draft.diff())
        self.assertEqual(self.path.read_bytes(), before)
        draft.save()
        self.assertEqual(self.path.read_bytes(), before.replace(b'" }', b'" \r\n\t\texample = yes\r\n\t}'))
        self.path.write_bytes(before)
        with self.assertRaises(RuntimeError):
            draft.save()

    def test_replace(self):
        draft = Draft(self.path).edit("test.1", "log = 2", option="b", part="log")
        self.assertIn("log = 2", draft.text)
        with self.assertRaises(ValueError):
            draft.edit("test.1", "bad = {", append=True)

    def test_generate(self):
        rows = [{"id": "test.1"}, {"id": "test.2"}]
        text = generate("country_event = { id = $id }", rows)
        self.assertEqual(len(lok.parse(text)), 2)
        self.assertIn("\r\n\r\n", text)
        with self.assertRaises(ValueError):
            generate("x = $id", rows * 2)

    def test_index(self):
        db = lok.index()
        self.assertEqual(list(duplicates(db)), [])
        db.close()
        self.path.write_bytes(b"country_event={id=test.2 country_event=test.3} country_event={id=test.3}")
        other = self.path.with_name("more.txt")
        other.write_bytes(b"country_event={id=test.3}")
        db = lok.index()
        self.assertEqual(list(duplicates(db)), [("event", "test.3", 2)])
        self.assertEqual(list(lok.trace(db, "test.2", 1)), ["test.2 -> test.3"])
        self.assertFalse(list(db.execute("SELECT * FROM hits WHERE name='test.1'")))
        db.close()
        other.unlink()
        db = lok.index()
        self.assertFalse(list(duplicates(db)))
        db.close()

    def test_audit(self):
        script = """# country_event = test.8
        country_event = { id = test.1 immediate = { country_event = { id = test.2 }
        every_state = { set_country_flag = unsafe owner = { set_country_flag = fine } }
        set_politics = { ruling_party = $PARTY$ } set_temp_variable = { score = 1 }
        check_variable = { score > 0 } } picture = GFX_missing }"""
        result = {(k, v) for k, v, _ in facts(script, "events/test.txt")}
        self.assertIn(("call", "test.2"), result)
        self.assertNotIn(("call", "test.1"), result)
        self.assertNotIn(("call", "test.8"), result)
        self.assertIn(("sprite", "GFX_missing"), result)
        self.assertIn(("variable write", "score"), result)
        self.assertIn(("variable read", "score"), result)
        self.assertIn(("country command in state", "set_country_flag"), result)
        self.assertIn(("government parameter", "ruling_party"), result)

    def test_check_new_and_existing(self):
        before = self.path.read_bytes()
        self.path.write_bytes(before + b"country_event = { id = test.1 immediate = { country_event = test.9 } }")
        with patch("lok_audit.ROOT", self.root), patch("check.ROOT", self.root):
            report = Report()
            check([self.path], lambda path: before, report, False, False)
            self.assertEqual(len(report.new), 2)
            report = Report()
            check([self.path], lambda path: path.read_bytes(), report, False, False)
            self.assertFalse(report.new)

    def test_routes(self):
        folder = self.root / "common/national_focus"
        folder.mkdir(parents=True)
        (folder / "unusual.txt").write_bytes(
            b"focus_tree={id=shared country={ OR={tag=ABC original_tag=DEF} } }")
        self.path.write_bytes(b"country_event={id=test.1 immediate={create_dynamic_country={"
                              b"load_focus_tree={tree=shared copy_completed_from=ROOT}}}}")
        with patch.object(co, "ROOT", self.root):
            co.tree_routes.cache_clear()
            routes = co.tree_routes()
            co.tree_routes.cache_clear()
            self.assertEqual(routes["ABC"], routes["DEF"])
            self.assertTrue(routes["ABC"][0][3][0][2])


if __name__ == "__main__":
    unittest.main()
