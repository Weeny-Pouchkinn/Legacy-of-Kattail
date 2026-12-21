"""Round-trip the current substate schema in a disposable miniature mod."""
import tempfile
import unittest
from pathlib import Path
from copy import deepcopy
from model import World
import substates as sub


class SubstateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        source = Path(__file__).resolve().parents[2]
        for path in (sub.START, sub.COLORS, sub.MAP, sub.NAMES, sub.LOC, sub.FILE):
            dest = self.root/path
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes((source/path).read_bytes())
        self.put('map/definition.csv','1;1;2;3;land;false;plains;1\n')
        self.put('map/continent.txt','continents = { west }')
        for sid,tag in [(359,'PLR'),(381,'KAR'),(418,'HAR'),(749,'HAR'),(123,'PRL')]:
            self.put(f'history/states/{sid}.txt',
                     f'state = {{ id = {sid} name = TEST provinces = {{ {sid} }} history = {{ owner = {tag} add_core_of = {tag} }} }}')
        for tag in ('PLR','HAR','KAR','KUS','PRL','KTN'):
            self.put('common/country_tags/'+tag+'.txt',tag+' = "countries/test.txt"')
            self.put('history/countries/'+tag+' - TEST.txt','capital = 359')
        self.w = World(self.root)
        # Discard real painted territories outside this miniature test world.
        data = deepcopy(sub.read(self.w)[0])
        data['paint'] = {}
        data['plans'] = {}
        self.put(sub.FILE,sub.generate(data))
        self.w = World(self.root)

    def test_startup_has_a_single_explicit_scope(self):
        startup = self.w.docs.text(sub.START)
        call = 'lok_painter_start_substates = yes'
        self.assertEqual(startup.count(call), 1)
        self.assertRegex(startup, r'(?m)^\s*1\s*=\s*\{\s*lok_painter_start_substates = yes\s*\}')
        self.assertLess(startup.index(call),startup.index('# Track previous owner'))

    def put(self,path,text):
        p = self.root/path
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(text.encode())

    def test_no_country_tint(self):
        w = self.w
        rgb = sub.palette(w)
        self.assertEqual(rgb[418], (135,135,135))
        self.assertEqual(rgb[381], rgb[418])
        self.assertEqual(rgb[123], w._sub_colors['123'])
        self.assertNotIn('PRL', w._sub_colors)

    def test_expansion(self):
        w = self.w
        self.assertEqual(sub.assignments(w)[359][0],202)
        self.assertEqual(sub.assignments(w)[123][0],1)
        w.sub_view = ('Expansion','PLR','Acquisition','')
        self.assertEqual([sub.assignments(w)[s][0] for s in (381,418,123)],[205,204,3])
        self.assertEqual(len(sub.palette(w)),5)
        with self.assertRaises(ValueError):
            sub.paint(w,[359],203)
        w.sub_view = ('Expansion','KUS','Acquisition','KUS_one_people_one_government')
        self.assertEqual(sub.assignments(w)[418][0],0)
        data = deepcopy(sub.read(w)[0])
        data['rules']['Acquisition/PLR'] = [['States','381 418',201]]
        sub.save(w,data)
        w.sub_view = ('Expansion','PLR','Acquisition','')
        self.assertEqual(sub.assignments(w)[418][0],201)
        w.sub_view = ('Expansion','PLR','Control','')
        self.assertEqual(sub.assignments(w)[418][0],204)

    def test_paint(self):
        w = self.w
        for target in (101,1):
            with self.assertRaises(ValueError):
                sub.paint(w,[359],target)
        sub.paint(w,[359],203)
        self.assertEqual(sub.assignments(w)[359][0],203)
        sub.paint(w,[359],0)
        self.assertEqual(sub.assignments(w)[359][0],0)
        sub.paint(w,[359],-1)
        self.assertEqual(sub.assignments(w)[359][0],202)
        w.sub_view = ('Scripted','PLR','Acquisition','')
        sub.paint(w,[418,749],204)
        self.assertEqual(sub.assignments(w)[418][0],204)
        self.assertIn('is_owned_by = PLR state = 418',w.docs.text(sub.FILE))
        w.sub_view = ('Substates','','Acquisition','')
        self.assertEqual(sub.assignments(w)[418][0],0)
        w.docs.undo()
        self.assertFalse(sub.read(w)[0]['plans'])

    def test_map_colour_precision(self):
        import re
        w = self.w
        i = sub.allocate(w,2)
        for rgb in [(184,241,141),(255,0,193)]:
            sub.edit(w,i,2,'inner_mayorland','Test','',rgb)
            branch = w.docs.text(sub.MAP).split('substate_id = '+str(i)+' ',1)[1]
            channels = re.findall(sub.RGB,branch)[:3]
            self.assertEqual(channels,[f'{v/255:.3f}' for v in rgb])
            self.assertEqual(sub.read(w)[3][i],rgb)

    def test_roundtrip(self):
        w = self.w
        sub.edit_type(w,'test_type','New type','A description')
        i = sub.allocate(w,2)
        sub.edit(w,i,2,'test_type','New entity','Text',(21,33,45))
        self.assertEqual(sub.read(w)[3][i],(21,33,45))
        w.docs.undo()
        self.assertNotIn(i,sub.read(w)[1])
        w.docs.redo()
        sub.edit(w,i,2,'inner_mayorland','New name','Other',(11,45,56))
        proc = sub.allocate(w,2,True)
        sub.edit(w,proc,2,'test_type','','',(1,2,3))
        sub.paint(w,[359],i)
        w.docs.save()
        w = World(self.root)
        self.assertEqual(sub.assignments(w)[359][0],i)
        data,names,types,colors,loc,_ = sub.read(w)
        self.assertEqual((names[i],types[i],colors[i]),('New name','inner_mayorland',(11,45,56)))
        self.assertEqual(types[proc],'test_type')
        self.assertEqual(loc[f'substate_id_desc_{i}'],'Other')
        self.assertIn('substate_id_temp = '+str(i),w.docs.text(sub.NAMES))
        self.assertTrue((self.root/sub.LOC).read_bytes().startswith(b'\xef\xbb\xbf'))

    def test_guard(self):
        w = self.w
        data = deepcopy(sub.read(w)[0])
        data['rules']['Control/PLR'].append(['Always','',3])
        with self.assertRaises(ValueError):
            sub.save(w,data)
        w.docs.replace(sub.FILE,w.docs.text(sub.FILE)+'# manual edit\n')
        with self.assertRaises(ValueError):
            sub.read(w)

    def test_family_and_retirement(self):
        w = self.w
        data = deepcopy(sub.read(w)[0])
        block = max(map(int,data['families']))+1
        data['families'][str(block)] = dict(name='Future districts',tags=['PLR','KAR'])
        sub.save(w,data)
        i = sub.allocate(w,block)
        self.assertEqual(i,block*100+1)
        sub.edit(w,i,block,'federal','District','',(24,50,154))
        sub.paint(w,[359,381],i)
        data = deepcopy(sub.read(w)[0])
        data['retired'].append(i)
        with self.assertRaises(ValueError):
            sub.save(w,data)
        data['paint'].clear()
        sub.save(w,data)
        self.assertEqual(sub.allocate(w,block),i+1)
        with self.assertRaises(ValueError):
            sub.paint(w,[359],i)
