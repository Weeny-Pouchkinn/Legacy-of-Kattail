import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import focus_prototype_model as fpm
from focus_prototype_model import Prototype, UNCHANGED, disk_localisations, focus_ids, load_tree
from model import Documents

PATH = 'common/national_focus/ABC.txt'
TREE = """focus_tree = { id = ABC_PRE focus = { id = ABC_pre x = 0 y = 0 cost = 1 } }
focus_tree = {
    id = ABC_TREE
    focus = { id = ABC_a icon = GFX_goal_a x = 2 y = 0 cost = 5 }
    focus = { id = ABC_b icon = GFX_goal_b x = 6 y = 0 cost = 10 mutually_exclusive = { focus = ABC_a } }
    Focus = { ID = ABC_c relative_position_id = ABC_a X = 0 Y = 1 cost = 5 prerequisite = { focus = ABC_a } }
    focus = { id = ABC_d relative_position_id = ABC_c x = 2 y = 1 cost = 5
        prerequisite = { focus = ABC_c } prerequisite = { focus = ABC_a focus = ABC_b } offset = { x = 1 y = 0 } }
}
"""
LOC = '\ufeffl_english:\n ABC_a: "Alpha"\n ABC_a_desc: "First\\nSecond"\n ABC_c: "Gamma"\n'


class PrototypeTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.store = self.root / 'store'
        self.write(TREE)
        loc = self.root / 'localisation/english/countries/ABC_l_english.yml'
        loc.parent.mkdir(parents=True)
        loc.write_text(LOC, encoding='utf-8')
        self.p = self.load()

    def write(self, text):
        (self.root / PATH).parent.mkdir(parents=True, exist_ok=True)
        (self.root / PATH).write_bytes(text.replace('\n', '\r\n').encode())

    def load(self):
        p = Prototype.from_tree('Plan', self.root, PATH, 'ABC_TREE', disk_localisations(self.root))
        p.known = focus_ids(self.root)
        return p

    def test_import_is_unchanged_and_picks_the_right_tree(self):
        p = self.p
        self.assertEqual(set(p.focuses), {'ABC_a', 'ABC_b', 'ABC_c', 'ABC_d'})
        self.assertEqual(p.counts(), {'same': 4})
        d = p.focuses['ABC_d']
        self.assertEqual((d['x'], d['y'], d['all'], d['any'], d['days'], d['effects']),
                         (4, 2, ['ABC_c'], [['ABC_a', 'ABC_b']], '35', UNCHANGED))
        self.assertEqual(p.focuses['ABC_a']['desc'], 'First\nSecond')
        self.assertEqual(p.problems(), ([], []))
        self.assertIn('0 new, 0 changed, 0 removed, 0 position only. 4 focuses stay', p.export())
        self.assertEqual(p.compare(load_tree(self.root, PATH, 'ABC_TREE'), disk_localisations(self.root)), [])

    def test_moving_an_anchor_keeps_children_in_place(self):
        self.p.move(['ABC_c'], -2, 0)
        self.assertEqual(self.p.script_positions()['ABC_c'], ('ABC_a', -2, 1))
        self.assertEqual(self.p.script_positions()['ABC_d'], ('ABC_c', 4, 1))
        text = self.p.export()
        self.assertIn('- ABC_c: 2,1 to 0,1 | relative_position_id = ABC_a, x = -2, y = 1', text)
        self.assertIn('- ABC_d: stays at 4,2 | relative_position_id = ABC_c, x = 4, y = 1', text)
        self.p.move(['ABC_d'], -2, 0)
        self.assertIn('no script change needed\n\n- ABC_d: now at 2,2', self.p.export())

    def test_links(self):
        p = self.p
        for kind, k, other in (('all', 'ABC_a', 'ABC_a'), ('all', 'ABC_a', 'ABC_d'), ('any', 'ABC_a', 'ABC_c'), ('all', 'ABC_d', 'ABC_c')):
            with self.assertRaises(ValueError):
                p.link(kind, k, other)
        p.link('any', 'ABC_d', 'ABC_c')             # converts mandatory to optional
        self.assertEqual((p.focuses['ABC_d']['all'], p.focuses['ABC_d']['any']), ([], [['ABC_a', 'ABC_b', 'ABC_c']]))
        p.link('all', 'ABC_d', 'ABC_a')
        self.assertEqual((p.focuses['ABC_d']['all'], p.focuses['ABC_d']['any']), (['ABC_a'], [['ABC_b', 'ABC_c']]))
        p.link('exclusive', 'ABC_c', 'ABC_b')
        self.assertEqual(p.linked('exclusive', 'ABC_b'), {'ABC_a', 'ABC_c'})
        p.unlink('exclusive', 'ABC_b', 'ABC_c')
        self.assertEqual(p.focuses['ABC_c']['exclusive'], [])
        p.reset('ABC_d')
        self.assertEqual(p.state('ABC_d'), 'same')

    def test_reset_repairs_both_sides_of_an_exclusion(self):
        text = TREE.replace('x = 2 y = 0 cost = 5 }', 'x = 2 y = 0 cost = 5 mutually_exclusive = { focus = ABC_b } }')
        self.write(text)
        p = self.load()
        p.unlink('exclusive', 'ABC_a', 'ABC_b')
        self.assertEqual((p.state('ABC_a'), p.state('ABC_b')), ('changed', 'changed'))
        p.reset('ABC_a')
        self.assertEqual(p.counts(), {'same': 4})

    def test_planned_focus_export(self):
        p = self.p
        with p.step():
            k = p.add(2, 3, parent='ABC_d')
        self.assertEqual(p.id(k), 'ABC_new_focus')
        self.assertTrue(any('no title' in s for s in p.problems()[1]))
        p.link('any', k, 'ABC_a')
        p.link('any', k, 'ABC_b')
        p.edit(k, title="Arm the Étujoukko's Fox", desc='One\nTwo', days='21', effects='5% attack\n\nand a division',
               icon='GFX_goal_x', icon_note='fox')
        self.assertEqual(p.id(k), 'ABC_arm_the_etujoukkos_fox')
        text = p.export()
        for part in ('### NEW ABC_arm_the_etujoukkos_fox\nposition: absolute 2,3 | relative_position_id = ABC_d, x = -2, y = 1',
                     'requires ALL of: ABC_d\nrequires ANY ONE of: ABC_a, ABC_b\n    prerequisite = { focus = ABC_d }\n'
                     '    prerequisite = { focus = ABC_a focus = ABC_b }',
                     'length: 21 days (cost = 3)', 'icon: GFX_goal_x | placeholder, wanted art: fox', 'description:\n> One\n> Two',
                     "effects (user's words):\n> 5% attack\n>\n> and a division"):
            self.assertIn(part, text)
        with self.assertRaises(ValueError):
            p.edit(k, id='ABC_pre')                 # used by the other tree
        with self.assertRaises(ValueError):
            p.edit('ABC_a', id='ABC_z')
        p.edit(k, days='soon')
        with self.assertRaisesRegex(ValueError, 'not a length'):
            p.export()

    def test_change_lists_only_changed_fields(self):
        self.p.edit('ABC_a', title='Alef', days='70')
        self.p.edit('ABC_d', effects='Double them')
        text = self.p.export()
        block = text.split('### CHANGE ABC_a\n')[1].split('\n\n')[0]
        self.assertEqual(block, 'length: 70 days (cost = 10) (was 35 days)\ntitle [key ABC_a]: Alef\n'
                                'effects: unchanged, keep the existing blocks')
        self.assertIn('### CHANGE ABC_d\neffects, change to (user\'s words):\n> Double them\nkeep as is: offset', text)

    def test_removal(self):
        p = self.p
        k = p.add(8, 1, parent='ABC_b')
        p.remove([k, 'ABC_c'])
        self.assertNotIn(k, p.focuses)
        self.assertEqual((p.state('ABC_c'), p.state('ABC_d')), ('removed', 'changed'))
        self.assertEqual(p.script_positions()['ABC_d'], ('ABC_a', 2, 2))
        text = p.export(references=lambda name: ['events/ABC.txt'])
        self.assertIn('### REMOVE ABC_c', text)
        self.assertIn('ABC_c: is removed but still mentioned in events/ABC.txt', text)
        self.assertIn('ABC_d: loses its prerequisite ABC_c', text)
        self.assertIn('position: stays at 4,2 but its anchor changed | relative_position_id = ABC_a, x = 2, y = 2', text)
        p.reset('ABC_c')
        self.assertEqual(p.counts(), {'same': 4})

    def test_history_and_files(self):
        p = self.p
        with p.step():
            p.move(['ABC_a'], 1, 0)
        with self.assertRaises(ValueError), p.step():
            p.move(['ABC_a'], 1, 0)
            raise ValueError
        self.assertEqual(p.focuses['ABC_a']['x'], 3)
        p.undo()
        self.assertEqual(p.focuses['ABC_a']['x'], 2)
        p.redo()
        self.assertTrue(p.dirty)
        p.save(folder=self.store)
        self.assertFalse(p.dirty)
        q = Prototype.load('Plan', self.store)
        self.assertEqual((q.data, q.dirty, fpm.names(self.store)), (p.data, False, ['Plan']))
        with self.assertRaises(ValueError):
            p.save('../outside', self.store)
        self.assertEqual((self.root / PATH).read_bytes(), TREE.replace('\n', '\r\n').encode())

    def test_update_from_changed_tree(self):
        p = self.p
        p.edit('ABC_a', title='Mine')
        p.edit('ABC_b', days='7')
        k = p.add(8, 1, parent='ABC_b')
        p.edit(k, title='Next', effects='Fox')
        p.link('all', 'ABC_d', k)
        self.write(TREE.replace('x = 6 y = 0 cost = 10', 'x = 8 y = 0 cost = 20')
                   .replace('    Focus =', '    focus = { id = ABC_next x = 8 y = 1 cost = 5 prerequisite = { focus = ABC_b } }\n    Focus ='))
        notes = p.update_from(load_tree(self.root, PATH, 'ABC_TREE'), disk_localisations(self.root))
        self.assertEqual((p.focuses['ABC_b']['x'], p.focuses['ABC_b']['days'], p.focuses['ABC_a']['title']), (8, '7', 'Mine'))
        self.assertTrue(any('ABC_b: days changed in the tree too' in n for n in notes))
        self.assertTrue(any('ABC_next: now exists' in n for n in notes))
        self.assertIn('ABC_next', p.focuses['ABC_d']['all'])
        self.assertEqual(p.changes('ABC_next'), ['title', 'effects'])

    def test_compare_reports_differences(self):
        p = self.p
        p.move(['ABC_a'], 0, 1)
        p.unlink('all', 'ABC_d', 'ABC_c')
        p.remove(['ABC_b'])
        p.add(0, 0)
        found = p.compare(load_tree(self.root, PATH, 'ABC_TREE'), disk_localisations(self.root))
        for part in ('ABC_a: is at 2,0, planned at 2,1', 'ABC_b: should be removed', 'ABC_new_focus: missing', 'ABC_d: requires'):
            self.assertTrue(any(part in line for line in found), (part, found))

    def test_broken_file_is_listed_and_does_not_hide_other_trees(self):
        (self.root / 'common/national_focus/BAD.txt').write_text('focus_tree = { id = X')
        self.assertEqual([t[2] for t in fpm.tree_list(self.root)], ['ABC_PRE', 'ABC_TREE', ''])
        self.assertIn('ABC_a', focus_ids(self.root))

    def test_blank_tree(self):
        p = Prototype.blank('New', 'XYZ')
        p.edit(p.add(0, 0), title='Start', icon='GFX_goal_x', effects='100 political power')
        text = p.export()
        self.assertIn('XYZ_TREE in common/national_focus/XYZ.txt (new tree, create it)', text)
        self.assertIn('### NEW XYZ_start\nposition: absolute 0,0 | no relative_position_id, x = 0, y = 0', text)

    def test_workspace(self):
        """Drives the hidden canvas through the mouse handlers."""
        import focus_prototype_ui as ui
        try:
            window = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        window.attributes('-alpha', 0)
        window.geometry('1200x800')
        errors = []
        window.report_callback_exception = lambda *exc: errors.append(exc)
        docs = Documents(self.root)
        asked = []
        sprites = {'GFX_goal_a': [{'texture': 'gfx/interface/goals/a.dds', 'path': 'interface/x.gfx'}],
                   'ABC_plain': [{'texture': 'gfx/interface/goals/p.dds', 'path': 'interface/x.gfx'}],
                   'GFX_idea_b': [{'texture': 'gfx/b.dds', 'path': 'interface/y.gfx'}]}
        store = SimpleNamespace(sprites=lambda: sprites, image=lambda *a: asked.append(a[0]), game_root=self.root)
        app = SimpleNamespace(character_store=store, world=SimpleNamespace(docs=docs, root=self.root))
        try:
            with patch.object(ui.messagebox, 'showerror', side_effect=AssertionError('unexpected error dialog')), \
                    patch.object(ui.messagebox, 'showinfo') as shown:
                w = ui.PrototypeWorkspace(window, app)
                w.store = self.store
                copied = []                 # never touch the user's clipboard
                w.clipboard_clear, w.clipboard_append = copied.clear, copied.append
                w.pack(fill='both', expand=True)
                w.refresh()
                window.update()
                w.saved_box.display.set('ABC_PRE')           # typed, not picked from the list
                w.open()
                self.assertEqual((w.p.data['name'], list(w.p.focuses)), ('ABC_PRE plan', ['ABC_pre']))
                w.saved_box.display.set('ABC')               # both trees
                with self.assertRaisesRegex(ValueError, 'matches 2 entries'):
                    w.open()
                self.assertTrue(w.confirm_leave())           # untouched, so no question
                dialog = w.new()
                dialog.widgets['name'].insert(0, 'Drawn')
                dialog.widgets['source'].display.set('ABC_TREE')
                dialog.ok()
                window.update()
                self.assertEqual(len(w.p.focuses), 4)

                def spot(k, part='icon', dx=0, dy=0, state=0):
                    x, y = w.points[k]
                    y += (150 if part == 'card' else 0) * w.zoom
                    return SimpleNamespace(x=int(x - w.c.canvasx(0) + dx), y=int(y - w.c.canvasy(0) + dy), state=state)

                def click(event, to=None):
                    w.press(event)
                    if to:
                        w.motion(to)
                    w.release(to or event)
                    window.update()
                w.scale(1)
                w.locate('ABC_c')
                window.update()
                step = w.cell[0]
                self.assertEqual((w.at(spot('ABC_c')), w.at(spot('ABC_c', 'card'))), (('ABC_c', 'icon'), ('ABC_c', 'card')))
                click(spot('ABC_c'), spot('ABC_c', dx=-2 * step))
                self.assertEqual((w.p.focuses['ABC_c']['x'], w.p.focuses['ABC_d']['x']), (0, 4))
                w.undo()
                click(spot('ABC_c', state=1), spot('ABC_c', dx=2 * step, state=1))       # Shift takes descendants
                self.assertEqual((w.p.focuses['ABC_c']['x'], w.p.focuses['ABC_d']['x']), (4, 6))
                w.undo()

                click(spot('ABC_c', 'card'))
                self.assertIsNotNone(w.editor)
                top = w.c.coords(w.editor_item)[1] - w.c.canvasy(0)
                self.assertTrue(0 <= top and top + w.editor.winfo_reqheight() <= w.c.winfo_height())
                w.editor.widgets['effects'].delete('1.0', 'end')
                w.editor.widgets['effects'].insert('1.0', 'A fox')
                w.finish()
                self.assertEqual(w.p.focuses['ABC_c']['effects'], 'A fox')
                click(spot('ABC_c', 'card'))
                w.editor.widgets['title'].insert(0, 'Oops')
                w.finish(False)
                self.assertEqual(w.p.focuses['ABC_c']['title'], 'Gamma')

                items = {i[0]: i for i in w.menu_items('ABC_c') if i}
                self.assertFalse(items['Remove Optional Prereq'][2])
                items['Add Mandatory Prereq'][1]()
                self.assertEqual(w.picking[2], {'ABC_b'})           # itself, its parent and its child are refused
                click(spot('ABC_b'))
                self.assertEqual(w.p.focuses['ABC_c']['all'], ['ABC_a', 'ABC_b'])
                {i[0]: i for i in w.menu_items('ABC_c') if i}['Remove Mandatory Prereq'][1]()
                click(spot('ABC_b'))
                self.assertEqual(w.p.focuses['ABC_c']['all'], ['ABC_a'])

                k = w.add_child('ABC_b')
                w.editor.widgets['title'].insert(0, 'Child')
                w.finish()
                self.assertEqual((w.p.id(k), w.p.focuses[k]['all']), ('ABC_child', ['ABC_b']))
                icons = w.choose_icon(k)
                window.update()
                self.assertEqual(icons.matches, ['ABC_plain', 'GFX_goal_a'])
                self.assertIn('gfx/interface/goals/p.dds', asked)   # looked up without a GFX_ prefix
                icons.pick('GFX_goal_a')
                icons.ok()
                self.assertEqual(w.p.focuses[k]['icon'], 'GFX_goal_a')
                click(spot('ABC_a'))                                 # a click on the icon opens the picker
                dialogs = [c for c in w.winfo_children() if isinstance(c, ui.FocusIconDialog)]
                self.assertEqual(len(dialogs), 1)
                dialogs[0].destroy()

                w.toggle_removed(['ABC_b'])
                for compact in (True, False):
                    w.compact_var.set(compact)
                    w.toggle_compact()
                    w.fit()
                window.update()
                w.export()
                self.assertTrue(shown.called)
                self.assertIn('### REMOVE ABC_b', (self.store / 'exports/Drawn.md').read_text(encoding='utf-8'))
                self.assertIn('exports/Drawn.md', copied[0])
                self.assertFalse(w.p.dirty)
                self.assertTrue(w.confirm_leave())
                self.assertEqual(set(w.saved_box.index.by_code), {'Drawn', PATH + '#ABC_PRE', PATH + '#ABC_TREE'})
                w.saved_box.set('Drawn')
                w.open()
                window.update()
            self.assertEqual(errors, [])
            self.assertEqual((docs.changed, docs.revision), ([], Documents(self.root).revision))
            self.assertEqual((self.root / PATH).read_bytes(), TREE.replace('\n', '\r\n').encode())
        finally:
            window.destroy()


if __name__ == '__main__':
    unittest.main()
