"""Stellaris catalogue, renderer, finish and portrait batches, on tiny made-up assets."""
from types import SimpleNamespace
from pathlib import Path
import struct
import tempfile
import time
import tkinter as tk
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

import test_generic_portraits as fixtures
from generic_portrait_model import PORTRAITS, GENERIC_GFX
import stellaris_batch_model as batch
from stellaris_batch_model import Look, Variant, add_portraits, finish, frame_box, limit, pool_paths, variants
from stellaris_portraits import Catalogue, PLAIN, Renderer, Source, installed_sources, bind_poses, read_asset, read_script, read_texture

RED, GREEN, BLUE = (200, 20, 20, 255), (20, 200, 20, 255), (20, 20, 200, 255)


def prop(name, values):
    head = b'!'+bytes([len(name)])+name.encode()
    if isinstance(values, str): values = [values]
    if isinstance(values[0], str): return head+b's'+struct.pack('<I', len(values))+b''.join(struct.pack('<I', len(v)+1)+v.encode()+b'\0' for v in values)
    kind = 'f' if isinstance(values[0], float) else 'i'
    return head+kind.encode()+struct.pack(f'<I{len(values)}{kind}', len(values), *values)


def node(depth, name, *props): return b'['*depth+name.encode()+b'\0'+b''.join(props)
def bind(x, y): return prop('tx', [1., 0., 0., 0., 1., 0., 0., 0., 1., float(-x), float(-y), 0.])


def quads(*boxes, z=0.):
    points, uv, triangles = [], [], []
    for x0, y0, x1, y1 in boxes:
        n = len(points)//3; points += [x0, y0, z, x1, y0, z, x1, y1, z, x0, y1, z]; uv += [0., 1., 1., 1., 1., 0., 0., 0.]; triangles += [n, n+1, n+2, n, n+2, n+3]
    return [float(p) for p in points], uv, triangles


def shape(name, boxes, z, shader, bone, binds=((0, 0), (0, 10)), uv=None):
    points, coords, triangles = quads(*boxes, z=z); count = len(points)//3
    return b''.join((node(2, name), node(3, 'mesh', prop('p', points), prop('u0', uv or coords), prop('tri', triangles)),
                     node(4, 'material', prop('shader', shader), prop('diff', 'own.dds')),
                     node(4, 'skin', prop('bones', [1]), prop('ix', [bone, -1, -1, -1]*count), prop('w', [1., 0., 0., 0.]*count)),
                     node(3, 'skeleton'), node(4, 'root', prop('ix', [0]), bind(*binds[0])), node(4, 'head', prop('ix', [1]), prop('pa', [0]), bind(*binds[1]))))


class StellarisTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.game = Path(self.temp.name)/'steamapps/common/Stellaris'
        art = 'gfx/models/portraits/'
        for name, colour in (('skin_blue', BLUE), ('skin_green', GREEN), ('beast_outfit_general', RED), ('beast_outfit_admiral', RED), ('beast_outfit_ruler', RED), ('own', RED), ('decal', (0, 0, 0, 0)), ('mask', (0, 255, 255, 255))):
            path = self.game/art/(name+'.dds'); path.parent.mkdir(parents=True, exist_ok=True); Image.new('RGBA', (8, 8), colour).save(path, format='PNG')
        self.mesh([shape('bodyShape', [(-4, 0, 4, 10)], 0., 'PdxMeshPortrait', 0), shape('headShape', [(-2, 10, 2, 16)], -1., 'PdxMeshPortrait', 1),
                   shape('outfitShape', [(-4, 0, 4, 6)], -2., 'PdxMeshPortraitClothes', 0)])
        bones = node(2, 'root', prop('sa', ''), prop('t', [0., 0., 0.]), prop('q', [0., 0., 0., 1.]), prop('s', [1.]))
        bones += node(2, 'head', prop('sa', 't'), prop('t', [0., 10., 0.]), prop('q', [0., 0., 0., 1.]), prop('s', [1.]))
        self.write(art+'beast.anim', b'@@b@'+node(1, 'info', prop('fps', [30.]), prop('sa', [2]), prop('j', [2]))+bones+node(1, 'samples', prop('t', [0., 10., 0., 3., 10., 0.])))
        self.write(art+'beast.gfx', '''objectTypes = { pdxmesh = { name = "beast_mesh" file = "gfx/models/portraits/beast.mesh" animation = { id = "idle" type = "beast_idle" } } }''')
        self.write(art+'beast.asset', '''animation = { name = "beast_idle" file = "beast.anim" }
entity = { name = "beast_entity" pdxmesh = "beast_mesh" default_state = "idle" state = { name = "idle" animation = "idle" } }''')
        self.write('gfx/portraits/asset_selectors/beast.txt', '''beast_clothes = { default = "gfx/models/portraits/beast_outfit_ruler.dds" # note
 leader = { "gfx/models/portraits/beast_outfit_general.dds" = { leader_class = commander leader_should_wear_general_uniform = yes }
  "gfx/models/portraits/beast_outfit_admiral.dds" = { leader_class = commander leader_should_wear_general_uniform = no }
  "gfx/models/portraits/not_installed.dds" = { leader_class = scientist } } }''')
        def portrait(name, extra=''): return f'''{name} = {{ entity = "beast_entity" clothes_selector = "beast_clothes" attachment_selector = "no_texture"
 character_textures = {{ "gfx/models/portraits/skin_blue.dds" "gfx/models/portraits/skin_green.dds" }} {extra} }}'''
        evolution = 'portrait_evolution = { variants = { { value = { { decal = "gfx/models/portraits/decal.dds" mask = "gfx/models/portraits/mask.dds" } } trigger = { always = yes } } } }'
        self.write('gfx/portraits/portraits/beast.txt', 'portraits = {\n'+portrait('beast_a')+portrait('beast_b')+portrait('loner', evolution)+'''}
portrait_groups = { beast = { default = beast_a
 game_setup = { add = { trigger = { ruler = { gender = male } } portraits = { beast_a } } add = { trigger = { ruler = { gender = female } } portraits = { beast_b } } } } }''')
        self.catalogue = Catalogue(Source('base', 'Base', self.game), self.game)

    def write(self, path, data):
        path = self.game/path; path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode())

    def mesh(self, shapes): self.write('gfx/models/portraits/beast.mesh', b'@@b@'+prop('pdxasset', [1, 0])+node(1, 'object')+b''.join(shapes)+node(1, 'locator'))
    def tearDown(self): self.temp.cleanup()

    def render(self, portrait='beast_a', colour='skin_blue', clothes='beast_outfit_general', **values):
        path = lambda n: n and f'gfx/models/portraits/{n}.dds'
        renderer = Renderer(self.catalogue, 160); image = renderer.render(self.catalogue.portraits[portrait], path(colour), path(clothes), **values)
        return image, renderer.geometry('beast_entity', values.get('frame', 0))

    def test_script_reader_keeps_lists_comments_and_repeated_keys(self):
        self.assertEqual(read_script_text('a = { 1 "two words" b = c # x }\n } a = yes'), [('a', [(None, '1'), (None, 'two words'), ('b', 'c')]), ('a', 'yes')])

    def test_damaged_asset_is_a_readable_error(self):
        self.write('bad.mesh', b'@@b@!'); self.write('text.mesh', b'hello')
        for name in ('bad.mesh', 'text.mesh'):
            with self.assertRaisesRegex(ValueError, 'PDX'): read_asset(self.game/name)

    def test_catalogue_reads_genders_roles_groups_and_skips_missing_art(self):
        portraits = self.catalogue.portraits
        self.assertEqual({k: set(p.genders) for k, p in portraits.items()}, {'beast_a': {'male'}, 'beast_b': {'female'}, 'loner': {'male', 'female'}})
        self.assertEqual(dict(self.catalogue.groups), {'beast': ['beast_a', 'beast_b'], 'loner': ['loner']})
        self.assertEqual({Path(k).stem: v for k, v in portraits['beast_a'].clothes.items()}, {'beast_outfit_ruler': {'ruler'}, 'beast_outfit_general': {'general'}, 'beast_outfit_admiral': {'admiral'}})
        self.assertEqual([s.name for s in portraits['loner'].stages], ['Plain', 'decal'])

    def test_layers_are_drawn_by_depth_with_skin_and_clothes(self):
        image, geometry = self.render(); middle = image.width//2
        self.assertEqual(image.getpixel((middle, image.height-10)), RED); self.assertEqual(image.getpixel((middle, 10)), BLUE)
        self.assertEqual(image.getpixel((2, 10))[3], 0)
        self.assertAlmostEqual(geometry.head[3]-geometry.head[1], 60, delta=2)
        self.assertEqual(self.render(colour='skin_green')[0].getpixel((middle, 10)), GREEN)
        self.assertEqual(self.render(clothes='')[0].getpixel((middle, image.height-10)), BLUE)
        self.assertEqual(self.render('loner', stage=self.catalogue.portraits['loner'].stages[1])[0].getpixel((middle, 10)), BLUE)

    def test_animation_moves_the_head(self):
        first, second = self.render()[1].head, self.render(frame=1)[1].head
        self.assertAlmostEqual(second[0]-first[0], 30, delta=2); self.assertEqual(self.render()[1].frames, 2)

    def test_stray_bind_pose_follows_the_other_parts(self):
        reference = self.render()[0]
        self.mesh([shape('bodyShape', [(-4, 0, 4, 10)], 0., 'PdxMeshPortrait', 0), shape('headShape', [(-2, 10, 2, 16)], -1., 'PdxMeshPortrait', 1),
                   shape('outfitShape', [(-4, 0, 4, 6)], -2., 'PdxMeshPortraitClothes', 0, ((0, -40), (0, -30)))])
        self.assertEqual(self.render()[0].tobytes(), reference.tobytes())

    def test_overlapping_triangles_of_one_mesh_are_all_drawn_in_order(self):
        sheet = Image.new('RGBA', (8, 8), BLUE); sheet.paste(GREEN, (4, 0, 8, 8)); sheet.save(self.game/'gfx/models/portraits/skin_blue.dds', format='PNG')
        left, right = [0., 1., .4, 1., .4, 0., 0., 0.], [.6, 1., 1., 1., 1., 0., .6, 0.]
        self.mesh([shape('allShape', [(-4, 0, 4, 10), (-2, 2, 2, 8)], 0., 'PdxMeshPortrait', 0, uv=left+right)])
        image, _ = self.render(clothes='')
        self.assertEqual(image.getpixel((image.width//2, image.height//2)), GREEN); self.assertEqual(image.getpixel((5, image.height//2)), BLUE)

    def test_sources_find_mods_with_portraits_only(self):
        workshop = self.game.parents[1]/'workshop/content/281990'
        (workshop/'111/gfx/portraits/portraits').mkdir(parents=True); (workshop/'222').mkdir()
        (workshop/'111/gfx/portraits/portraits/x.txt').write_text('portraits = { mod_beast = { entity = "beast_entity" clothes_selector = "beast_clothes" character_textures = { "gfx/models/portraits/skin_blue.dds" } } }')
        (workshop/'111/descriptor.mod').write_text('name="My Beasts"')
        sources = installed_sources(self.game); self.assertEqual([(s.name, s.workshop) for s in sources[1:]], [('My Beasts', '111')])
        self.assertEqual(list(Catalogue(sources[1], self.game).portraits), ['mod_beast'])   # base art still resolves

    def test_single_picture_portraits_are_supported(self):
        Image.new('RGBA', (40, 60), GREEN).save(self.game/'gfx/models/portraits/kaiser.dds', format='PNG')
        self.write('gfx/portraits/portraits/kaiser.txt', 'portraits = { kaiser = { texturefile = "gfx/models/portraits/kaiser.dds" clothes_selector = "no_texture" } gone = { texturefile = "nope.dds" } }')
        catalogue = Catalogue(Source('base', 'Base', self.game), self.game); kaiser = catalogue.portraits['kaiser']; self.assertNotIn('gone', catalogue.portraits)
        renderer = Renderer(catalogue, 160); image = renderer.render(kaiser); geometry = renderer.geometry(kaiser.entity)
        self.assertEqual((image.size, geometry.size, geometry.head, image.getpixel((5, 5))), ((40, 60), (40, 60), (), GREEN))
        self.assertEqual(finish(image, geometry.head, Look()).size, (156, 210))

    def test_finish_size_background_and_shared_look(self):
        image, geometry = self.render(); plain = finish(image, geometry.head, Look())
        self.assertEqual((plain.size, plain.getchannel('A').getextrema()), ((156, 210), (255, 255)))
        clear = Look(background='transparent', shadow=0, outline=0); bare = finish(image, geometry.head, clear)
        lined = finish(image, geometry.head, batch.replace(clear, outline=2, outline_colour='#ff00ff'))
        self.assertGreater(np.count_nonzero(np.asarray(lined)[..., 3]), np.count_nonzero(np.asarray(bare)[..., 3]))
        flat = Look(background='colour', background_colour='#010203', shadow=0, outline=0, zoom=.3)
        self.assertEqual(finish(image, geometry.head, flat).getpixel((1, 1)), (1, 2, 3, 255))
        moved = [frame_box(image.size, geometry.head, Look(x=x)) for x in (0, 10)]; self.assertLess(moved[1][0], moved[0][0])
        self.assertLessEqual(frame_box(image.size, geometry.head, Look())[3], image.height)

    def test_poses_suit_any_length_and_random_ones_repeat(self):
        items = [Variant('military', 'x', str(i)) for i in range(40)]
        self.assertEqual([batch.pose_frame(items[0], n, m) for n, m in ((300, .5), (90, .5), (90, 1), (1, .7))], [150, 45, 89, 0])
        first = [batch.pose_frame(v, 300, 0, 1) for v in items]
        self.assertEqual(first, [batch.pose_frame(v, 300, .9, 1) for v in items]); self.assertNotEqual(first, [batch.pose_frame(v, 300, 0, 2) for v in items])
        self.assertGreater(len(set(first)), 25); self.assertTrue(all(0 <= f < 300 for f in first))

    def test_texture_reader_matches_pillow_and_picks_smaller_versions(self):
        rng = np.random.default_rng(1); path = self.game/'raw.dds'
        def dds(sizes, pixels): return b'DDS '+struct.pack('<7I', 124, 0x2100f, sizes[0][1], sizes[0][0], sizes[0][0]*4, 0, len(sizes))+bytes(44)+struct.pack('<2I4s5I', 32, 0x41, b'\0'*4, 32, 0xff0000, 0xff00, 0xff, 0xff000000)+struct.pack('<5I', 0x401008, 0, 0, 0, 0)+b''.join(p.tobytes() for p in pixels)
        pixels = [rng.integers(0, 256, (s, s, 4), np.uint8) for s in (16, 8, 4)]; path.write_bytes(dds([(16, 16), (8, 8), (4, 4)], pixels))
        with Image.open(path) as image: self.assertTrue(np.array_equal(np.asarray(image.convert('RGBA')), read_texture(path)))
        self.assertEqual([read_texture(path, n).shape[0] for n in (0, 16, 9, 8, 3)], [16, 16, 16, 8, 4])
        self.assertTrue(np.array_equal(read_texture(path, 8), pixels[1][..., [2, 1, 0, 3]]))

    def test_scientists_and_spies_have_their_own_background(self):
        art = Image.new('RGBA', (100, 100)); corner = lambda role, **kw: finish(art, (), Look(shadow=0, outline=0, **kw), batch=role).getpixel((5, 5))[:3]
        plain = corner('military'); self.assertEqual({corner(b) for b in ('navy', 'civilian', 'sample', '')}, {plain})
        self.assertEqual(len({plain, corner('scientist'), corner('spy')}), 3)
        self.assertEqual({corner(b, role_background=False) for b in batch.BATCHES}, {plain})
        self.assertEqual(corner('spy', background='colour', background_colour='#ff0000'), corner('spy')); self.assertTrue(Look.load({'zoom': 1}).role_background)

    def test_a_split_vote_keeps_one_skeleton_together(self):
        def shape(**bones): return SimpleNamespace(kid=lambda name: SimpleNamespace(kids=[SimpleNamespace(name=n, props={'tx': [1, 0, 0, 0, 1, 0, 0, 0, 1, x, 0, 0]}) for n, x in bones.items()]))
        # Hair (3) is outvoted on the neck, so the tied eyelid must not follow it either.
        found = bind_poses([shape(neck=3, lid=3), shape(neck=3, lid=3), shape(neck=0, lid=0), shape(neck=0, lid=0), shape(neck=0)])
        self.assertEqual({k: m[0, 3] for k, m in found.items()}, dict.fromkeys(found, 0))

    def test_looks_survive_damage(self):
        path = Path(self.temp.name)/'looks.json'; batch.save_look('Mine', Look(zoom=2), path); self.assertEqual(batch.load_looks(path)['Mine'].zoom, 2)
        loaded = Look.load({'zoom': 'x', 'outline': 99, 'outline_colour': 'nope', 'old': 1, 'mirror': True})
        self.assertEqual((loaded.zoom, loaded.outline, loaded.outline_colour, loaded.mirror), (1, 8, Look().outline_colour, True))
        path.write_text('{'); self.assertEqual(batch.load_looks(path), {})

    def test_variants_multiply_ticks_and_mix_genderless_art(self):
        p = self.catalogue.portraits; colours = set(p['loner'].colours); outfits = {b: set(batch.default_outfits(p['loner'].clothes, b)) for b in batch.BATCHES}
        self.assertEqual({b: len(o) for b, o in outfits.items()}, {'military': 1, 'navy': 1, 'civilian': 1, 'scientist': 3, 'spy': 3})
        made = variants(self.catalogue, ['loner'], ['military', 'spy'], ['male', 'female'], colours, outfits, set(), {PLAIN})
        self.assertEqual([(v.batch, v.genders) for v in made], [('military', ('male', 'female'))]*2+[('spy', ('male', 'female'))]*6)
        self.assertEqual(variants(self.catalogue, ['beast_a'], ['military'], ['female'], colours, outfits, set(), {PLAIN}), [])
        many = [Variant('navy', 'loner', str(i)) for i in range(50)]; few = limit(many, 5, 1)
        self.assertEqual((len(few), few == limit(many, 5, 1), few != limit(many, 5, 2), limit(many, 0)), (5, True, True, many))


def read_script_text(text):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/'x.txt'; path.write_text(text); return read_script(path)


class PoolTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.GenericPortraitTests(); self.f.setUp(); self.store, self.docs, self.root = self.f.store, self.f.world.docs, self.f.root
        ph = 'gfx/leaders/large_portraits/generic/placeholder/military_1.tga'
        text = (self.root/GENERIC_GFX).read_text().replace('GFX_portrait_species_0_military_1" texturefile="gfx/placeholder.tga"', f'GFX_portrait_species_0_military_1" texturefile="{ph}"')
        self.docs.replace(GENERIC_GFX, text)
        self.image = Image.new('RGBA', (156, 210), 'red')

    def tearDown(self): self.f.tearDown()

    def test_batches_reach_their_pools_in_every_country_and_undo_together(self):
        before = self.docs.text(PORTRAITS); steps = len(self.docs.undo_stack)
        results = [(Variant('military', 'x'), self.image), (Variant('navy', 'x', genders=('female',)), self.image)]
        self.assertEqual(add_portraits(self.store, ['Species_0', 'Species_61'], results), {'Species_0': 2, 'Species_61': 2})
        for key in ('Species_0', 'Species_61'):
            pools = self.store.groups()[key].pools; name = f'GFX_portrait_{key.lower()}_'
            self.assertIn(name+'military_7', pools['army/male']); self.assertIn(name+'military_7', pools['political/fascism/female'])
            self.assertIn(name+'navy_4', pools['navy/female']); self.assertNotIn(name+'navy_4', pools['navy/male'])
            for suffix, size in (('', (156, 210)), ('_small', (65, 67))): self.assertEqual(self.f.c.image(name+'military_7'+suffix).size, size)
        # Same place and names as the existing generic art.
        self.assertEqual(self.f.c.sprites()['GFX_portrait_species_0_military_7_small'][0]['texture'], 'gfx/leaders/small_portraits/generic/species_0/military_7.tga')
        # The placeholder left the pool; real art stayed.
        pools = self.store.groups()['Species_0'].pools
        self.assertEqual(pools['army/male'], ('GFX_portrait_species_0_military_7',))
        self.assertEqual(pools['army/female'], ('GFX_portrait_species_0_military_4', 'GFX_portrait_species_0_military_7'))
        self.assertIn('private_field = yes # BBB note', self.docs.text(PORTRAITS)); self.assertEqual(len(self.docs.undo_stack), steps+1)
        self.docs.undo(); self.assertEqual(self.docs.text(PORTRAITS), before)

    def test_replace_all_numbering_and_validation(self):
        add_portraits(self.store, ['Species_0'], [(Variant('military', 'x'), self.image)])
        add_portraits(self.store, ['Species_0'], [(Variant('military', 'x'), self.image)], True)
        self.assertEqual(self.store.groups()['Species_0'].pools['army/female'], ('GFX_portrait_species_0_military_7',))   # slot reused, no pile of old numbers
        self.assertFalse(self.f.c.sprite_entries('GFX_portrait_species_0_military_8'))
        for groups, results in ((['Nope'], [(Variant('spy', 'x'), self.image)]), ([], [(Variant('spy', 'x'), self.image)]), (['Species_0'], []), (['Species_0'], [(Variant('spy', 'x'), Image.new('RGBA', (5, 5)))])):
            before = dict(self.docs.drafts)
            with self.assertRaises(ValueError): add_portraits(self.store, groups, results)
            self.assertEqual(self.docs.drafts, before)

    def test_placeholder_slots_are_taken_over_in_the_same_layout(self):
        head = 'spriteTypes = {\n'; row = '\tspriteType = {{ name = "GFX_portrait_species_70_{0}{1}"\t\ttextureFile = "gfx/leaders/{2}_portraits/generic/placeholder/{0}.tga" \t}}\n'
        slots = ['military_%d' % i for i in range(1, 7)]
        self.docs.replace(GENERIC_GFX, head+''.join(row.format(s, '', 'large') for s in slots)+'\n'+''.join(row.format(s, '_small', 'small') for s in slots)+'}\n')
        self.docs.replace(PORTRAITS, '### Species_70 ########\nAAA = { army = { male = { '+' '.join(f'"GFX_portrait_species_70_{s}"' for s in slots[:3])+' } female = { '+' '.join(f'"GFX_portrait_species_70_{s}"' for s in slots[3:])+' } } }\n')
        add_portraits(self.store, ['Species_70'], [(Variant('military', str(i), genders=('female',)), self.image) for i in range(4)])
        pools = self.store.groups()['Species_70'].pools; name = 'GFX_portrait_species_70_military_'
        self.assertEqual(pools['army/female'], tuple(name+n for n in '4567')); self.assertEqual(pools['army/male'], tuple(name+n for n in '123'))
        lines = self.docs.text(GENERIC_GFX).split('\n')
        self.assertEqual(lines[1], row.format('military_1', '', 'large').rstrip('\n'))       # male slot untouched
        self.assertEqual(lines[7], row.format('military_7', '', 'large').rstrip('\n').replace('placeholder', 'species_70'))
        self.assertEqual(lines[15], row.format('military_7', '_small', 'small').rstrip('\n').replace('placeholder', 'species_70')); self.assertNotIn('Custom', '\n'.join(lines))

    def test_every_ideology_belongs_to_exactly_one_batch(self):
        military, civilian = pool_paths('military', 'male', ['political/monarchism/male']), pool_paths('civilian', 'male', ['political/monarchism/male'])
        self.assertIn('political/monarchism/male', civilian); self.assertFalse(set(military) & set(civilian))
        self.assertEqual(len(military)+len(civilian), len(batch.IDEOLOGIES)+2)


class WindowTests(unittest.TestCase):
    def test_choose_adjust_review_and_add(self):
        stellar = StellarisTests(); stellar.setUp(); pools = PoolTests(); pools.setUp(); root = tk.Tk(); root.attributes('-alpha', 0); errors = []
        root.report_callback_exception = lambda *exc: errors.append(exc)
        try:
            import stellaris_batch_ui as ui
            ui.CATALOGUES.clear()
            with patch('stellaris_batch_ui.messagebox.showerror', side_effect=AssertionError('unexpected error dialog')), patch('stellaris_batch_ui.PREVIEWS', Path(stellar.temp.name)/'previews'), patch('stellaris_batch_ui.Renderer', lambda c, size=160: Renderer(c, 160)):
                d = ui.StellarisBatchDialog(root, SimpleNamespace(character_store=pools.f.c), 'Species_61', stellar.game, Path(stellar.temp.name), Path(stellar.temp.name)/'looks.json')
                d.attributes('-alpha', 0); root.update(); d.pick_species('loner')
                self.assertEqual(len(d.items), 2)
                for value in d.batches.values(): value.set(True)
                d.batches_changed(); self.assertEqual(len(d.items), 18); self.assertEqual({v.batch for v in d.items}, set(batch.BATCHES))   # spies come out by themselves
                d.outfit_batch.set('spy'); d.show_outfits(); d.grids['clothes'].tick_all(True); self.assertEqual(len(d.items), 18)
                d.most.set('1'); d.changed(); self.assertEqual(len(d.items), 5)
                d.only_this.set(True); d.sync_crop(); shown = d.current; d.values['zoom'].set(2); d.look_changed('zoom'); d.step(1)
                self.assertEqual((d.look_for(shown).zoom, d.look_for(d.current).zoom), (2, 1))
                gone = d.items[0]; d.tabs.select(d.review); root.update(); d.review.toggle(gone, False); self.assertEqual(len(d.chosen()), 4)
                # Rows must fit the window at once, without waiting for a resize.
                d.review.show(); root.update(); grid = d.review; widest = max(c[0].winfo_reqwidth() for c in grid.cards.values())
                self.assertGreater(widest, ui.THUMB[0]); self.assertEqual(grid.columns, max(1, grid.canvas.winfo_width()//(widest+6)))
                def settle():
                    for _ in range(500):
                        root.update()
                        if not (d.jobs or d.preview_id or d.thumbs_id): return
                        time.sleep(.005)
                # Look and pose changes must repaint every visible picture, not only the shown one.
                seen = []; draw = d.thumbnail; d.thumbnail = lambda v: (seen.append(v), draw(v))[1]; settle()
                for change in (lambda: (d.values['shadow'].set(0), d.look_changed('shadow')), lambda: (d.random_pose.set(True), d.pose_changed()), d.shuffle_poses, lambda: d.set_look(Look(outline=3))):
                    seen.clear(); change(); settle(); self.assertEqual(set(seen), set(d.items))
                self.assertEqual({d.look_for(v).outline for v in d.items}, {3})
                d.apply()
                for _ in range(2000):
                    if not d.winfo_exists(): break
                    root.update()
                self.assertEqual(d.result, 4)
            self.assertEqual(errors, [])
            self.assertIn('GFX_portrait_species_61_spy_4', pools.store.groups()['Species_61'].pools['operative/male'])
        finally: root.destroy(); pools.tearDown(); stellar.tearDown()


if __name__ == '__main__': unittest.main()
