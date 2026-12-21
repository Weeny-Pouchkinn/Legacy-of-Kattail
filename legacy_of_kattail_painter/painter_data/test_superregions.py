import tempfile
import unittest
from pathlib import Path

import numpy as np
from model import World
import superregions as sr


class SuperregionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        files = {
            'map/definition.csv': '1;1;2;3;land;false;plains;1\n',
            'map/continent.txt': 'continents = {\n\twest # 1\n}',
            'history/states/one.txt': 'state = { id = 1 name = ONE provinces = { 1 } history = { owner = AAA } }',
            sr.START: """on_actions = { on_startup = { effect = {
\t\t\t#New Superregion Map Mode Arrays
\t\t\tAAA = { every_owned_state = {
                limit = { is_on_continent = west }
                add_to_array = { array = global.original_superregion_states }
            } }
\t\t\t#AI Nuclear Research Boost
} } }""",
            sr.MAP: """mode = { color = {
                set_temp_variable = { alpha_temp = 1 }
\t\t\t\tif = {
                    limit = { is_in_array = { array = global.original_superregion_states value = THIS } }
                    set_temp_variable = { red = 1 green = 0 blue = 0 }
\t\t\t\t}
\t\t\t\telse = { }
} }""",
            sr.NAMES: 'defined_text = { name = GetSuperregionName\n\ttext = { localization_key = "LOK_superregion_unknown" }\n}',
            sr.LOC: 'l_english:\n LOK_superregion_original:0 "First"\n LOK_superregion_unknown:0 "Unknown"\n'
        }
        for path, data in files.items():
            dest = self.root/path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data.replace('\n','\r\n').encode('utf-8-sig' if path == sr.LOC else 'utf8'))
        self.world = World(self.root)

    def test_create_paint_save_restore(self):
        w = self.world
        self.assertEqual(sr.assignments(w), {1:'original'})
        sr.edit(w,'new_area','New',(30,50,90),True)
        w.docs.undo()
        self.assertFalse(w.docs.changed)
        w.docs.redo()
        w.paint(1,'State','Superregions','new_area')
        w.map_ids = np.array([[1]], dtype=np.int32)
        self.assertEqual(w.map_image('Superregions').getpixel((0,0)), (30,50,90))
        self.assertIn('LOK_superregion_new_area',w.docs.text(sr.NAMES))
        w.docs.save()
        w = World(self.root)
        self.assertEqual(sr.assignments(w), {1:'new_area'})
        self.assertEqual(sr.definitions(w)['new_area'], ('New',(30,50,90)))
        sr.paint(w,[1],sr.NONE)
        self.assertEqual(sr.assignments(w), {1:sr.NONE})
        sr.paint(w,[1],sr.AUTO)
        self.assertEqual(sr.assignments(w), {1:'original'})
        self.assertNotIn(sr.MARK,w.docs.text(sr.START))

    def test_edit_and_validation(self):
        w = self.world
        for key in ('original','bad id','unknown'):
            with self.assertRaises(ValueError):
                sr.edit(w,key,'Duplicate',(1,2,3),True)
        self.assertFalse(w.docs.changed)
        sr.edit(w,'original','Updated',(1,2,3))
        self.assertEqual(sr.definitions(w)['original'], ('Updated',(1,2,3)))
        self.assertEqual(set(w.docs.changed), {sr.MAP,sr.LOC})
