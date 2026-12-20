"""Repository layout tests use disposable text and draft stores."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import file_layout as layout
from model import Documents


class LayoutTests(unittest.TestCase):
    def test_cosmetics_follow_the_key_not_the_activator(self):
        path = layout.ATTRS['countries']
        source = 'l_english:\n TAI:0 "Tailsbaden"\n PURRSIA:0 "Purrssia"\n FRA:0 "Frankfurr"\n'
        names = layout.names_from(source)
        result = layout.ordered_loc(source, path, names)
        self.assertLess(result.index('FRA:'), result.index('PURRSIA:'))
        self.assertLess(result.index('PURRSIA:'), result.index('TAI:'))
        self.assertIn('# PURRSIA - Purrssia', result)
        self.assertEqual(layout.CONFIG['cosmetics']['PURRSIA'], 'FRA')
        self.assertEqual(result, layout.ordered_loc(result, path, names))

    def test_sections_and_comments(self):
        text = 'l_english:\n # === Events ===\n # credit\n AAA_z:0 "Z"\n AAA_b:0 "B"\n # === Ideas ===\n AAA_a:0 "A"\n'
        path = layout.country_loc('AAA')
        result = layout.ordered_loc(text, path, {'AAA': 'Alpha'})
        self.assertIn('# AAA - Alpha', result)
        self.assertIn('# credit\n AAA_z:0', result)
        self.assertLess(result.index('AAA_b:'), result.index('AAA_z:'))
        self.assertLess(result.index('AAA_z:'), result.index('AAA_a:'))

    def test_disallow_old_paths(self):
        for path in ('common/characters/zz_painter_characters.txt', 'interface/KTZ_lok_ideas.gfx',
                     'localisation/english/countries/CKG_estates_l_english.yml'):
            self.assertTrue(layout.problem(path))
        self.assertIsNone(layout.problem(layout.characters('XYZ')))
        self.assertIsNone(layout.problem(layout.SPRITES['decision_category']))

    def test_sort_drafts_before_write(self):
        with TemporaryDirectory() as tmp:
            docs = Documents(Path(tmp))
            docs.replace(layout.ATTRS['countries'], 'l_english:\n XYZ:0 "Example"\n')
            path = layout.characters('XYZ')
            docs.replace(path, 'characters = { XYZ_z = { name = XYZ_z } XYZ_a = { name = XYZ_a } }')
            layout.prepare(docs)
            text = docs.text(path)
            self.assertIn('# XYZ - Example', text)
            self.assertLess(text.index('XYZ_a'), text.index('XYZ_z'))
            layout.prepare(docs)
            self.assertEqual(text, docs.text(path))

    def test_country_rename_updates_existing_headings_only(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = layout.characters('XYZ')
            names = layout.ATTRS['countries']
            for rel, text in [(path, '# XYZ - Original\ncharacters = { }\n'),
                              (names, 'l_english:\n XYZ:0 "Original"\n')]:
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text(text, encoding='utf8')
            docs = Documents(root)
            docs.replace(names, 'l_english:\n XYZ:0 "Updated"\n')
            layout.prepare(docs)
            self.assertIn('# XYZ - Updated', docs.text(path))
            self.assertEqual(set(docs.changed), {path, names})

    def test_old_banners_and_indentation(self):
        path = layout.ATTRS['characters']
        text = ('l_english:\n #######\n ### Elwin Breakaways ###\n ### Deprecated? ###\n'
                ' # The Abyss Lies Below Here, Tread With Caution #\n # Leaders, Advisors\n'
                '  # KTZ_Dietrich:0 "Disabled"\n  KTZ_Name:0 "Name" # credit\n')
        result = layout.ordered_loc(text, path, {'KTZ': 'Herzlands'})
        self.assertEqual(result, 'l_english:\n\n # KTZ - Herzlands\n # KTZ_Dietrich:0 "Disabled"\n KTZ_Name:0 "Name" # credit\n')
