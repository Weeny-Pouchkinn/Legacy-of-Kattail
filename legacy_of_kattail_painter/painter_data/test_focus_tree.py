import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from model import Documents
from focus_tree_model import Graph
from character_model import CharacterStore
from country_model import CountryStore
from demographics import MapCatalogStore


class FocusTests(unittest.TestCase):
    text="""focus_tree = {
    id = ABC
    focus = { id = A x = -2 y = 0 }
    focus = { id = B x = 2 y = 0 }
    Focus = { ID = C X = 0 Y = 1 prerequisite = { focus = B focus = A } }
    focus = { id = D relative_position_id = C x = 0 y = 1 }
}
focus_tree = { id = OTHER }
"""

    def test_move(self):
        g=Graph(self.text,0)
        h=Graph(g.layout(),0)
        self.assertEqual(h.get('C','relative_position_id'),'A')
        self.assertEqual(h.layout(),h.text)
        self.assertEqual(h.pos,g.pos)
        moved=Graph(g.layout({'C':(2,2)}),0)
        self.assertEqual(moved.get('C','relative_position_id'),'B')
        self.assertEqual(moved.pos['D'],g.pos['D'])
        with self.assertRaises(ValueError):
            g.connect('C','A','AND')

    def test_save(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path='common/national_focus/ABC.txt'
            (root/path).parent.mkdir(parents=True)
            (root/path).write_bytes(self.text.replace('\n','\r\n').encode())
            docs=Documents(root)
            world=SimpleNamespace(root=root,docs=docs)
            cs=CharacterStore(world)
            store=CountryStore(world,cs,MapCatalogStore(world,cs))
            loc='localisation/english/countries/ABC_l_english.yml'
            with docs.grouped():
                docs.replace(path,Graph(docs.text(path),0).layout().replace('id = B x','# For AI Implementation [select_effect] test\n id = B x'))
                store.set_loc(loc,'ABC_test_tt','Hello\n','Focuses')
            docs.undo()
            self.assertFalse(docs.changed)
            docs.redo()
            docs.save()
            self.assertIn(b'Hello\\n"',(root/loc).read_bytes())
            self.assertTrue((root/loc).read_bytes().startswith(b'\xef\xbb\xbf'))
            result=(root/path).read_text()
            self.assertIn('# For AI Implementation [select_effect] test',result)
            self.assertIn('focus_tree = { id = OTHER }',result)
            self.assertEqual(Graph(result,0).pos,Graph(self.text,0).pos)

