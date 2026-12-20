"""Headless focus-icon generation through the painter's Focus Icon Generator model.

The painter's GFX tab is the main tool; this script regenerates a batch or a
bespoke icon from a saved setup (legacy_of_kattail_painter/painter_data/focus_icon_setups) or
from the default "invade" composition, writing straight to disk (no drafts).

Usage (from the mod root):
    python agent_tools/generate_invasion_focus_icons.py --group invade_1 [--setup NAME] [--exclude SNO BSS] [TAG ...]
    python agent_tools/generate_invasion_focus_icons.py --name LOK_develop_chalsace --setup NAME

Batch icons go to gfx/interface/goals/<folder>/<group>/LOK_<group>_<TAG>.tga, bespoke
icons to gfx/interface/goals/<folder>/<name>.tga (--folder, default: the setup's output
folder, else country_targets); both get plain and _shine sprites in
interface/LOK_focus_icons.gfx. Setups made for national spirits or decisions
write to gfx/interface/ideas or gfx/interface/decisions and interface/LOK_idea_icons.gfx or
interface/LOK_decision_icons.gfx instead (sprites GFX_idea_ / GFX_decision_ / GFX_decision_category_). Shapes of a
dynamic shape layer are dumped to legacy_of_kattail_painter/painter_data/generated_shapes/<group>/.
Listing TAGs limits a batch to those tags (the setup's filters still apply).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "legacy_of_kattail_painter/painter_data"))

from model import World  # noqa: E402
import file_layout as layout
import focus_icon_model as fim  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tags", nargs="*", help="limit a batch to these tags")
    ap.add_argument("--setup", help="saved setup name (default: medallion + dynamic country shape)")
    target = ap.add_mutually_exclusive_group(required=True)
    target.add_argument("--group", help="batch group name, e.g. invade_1")
    target.add_argument("--name", help="bespoke sprite name, e.g. LOK_develop_chalsace")
    ap.add_argument("--exclude", nargs="*", default=None, help="tags to leave out (adds to the setup's list)")
    ap.add_argument("--folder", help="folder inside gfx/interface/goals (e.g. KUS)")
    args = ap.parse_args()

    comp = fim.load_setup(fim.SETUP_DIR / args.setup) if args.setup else fim.default_composition()
    if args.exclude:
        comp.exclude = sorted(set(comp.exclude) | set(args.exclude))
    if args.folder:
        comp.output_folder = fim.check_name(args.folder)
    problems = fim.problems(comp)
    if problems:
        ap.error("; ".join(problems))
    world = World(ROOT)
    data = fim.MapData(world)
    renderer = fim.Renderer(data)
    sprites = []

    if args.name:
        if comp.is_batch:
            ap.error("this setup has a dynamic layer: use --group")
        sprite, path = fim.bespoke_output(args.name, comp.output_folder, comp.icon_type)
        img, shapes = renderer.render(comp, None, dumps=True)
        (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
        img.save(ROOT / path)
        for index, shape in shapes.items():
            folder = fim.SHAPE_DUMP_DIR / sprite
            folder.mkdir(parents=True, exist_ok=True)
            shape.save(folder / f"{sprite}{'' if len(shapes) == 1 else f'_layer{index + 1}'}.png")
        sprites.append((sprite, path))
        print(f"Wrote {path}")
    else:
        if not comp.is_batch:
            ap.error("this setup has no dynamic layer: use --name")
        tags, skipped = data.batch_tags(comp)
        if args.tags:
            tags = [t for t in tags if t in set(args.tags)]
        dynamic_shape = next((i for i, l in enumerate(comp.layers) if l.kind == "shape" and l.dynamic), None)
        failed = []
        for tag, sprite, path in fim.batch_outputs(args.group, tags, comp.output_folder, comp.icon_type):
            try:
                img, shapes = renderer.render(comp, tag, dumps=dynamic_shape is not None)
            except ValueError as exc:
                failed.append(f"{tag} ({exc})")
                continue
            (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
            img.save(ROOT / path)
            if dynamic_shape in shapes:
                folder = fim.SHAPE_DUMP_DIR / args.group
                folder.mkdir(parents=True, exist_ok=True)
                shapes[dynamic_shape].save(folder / f"{tag}.png")
                (folder / f"{tag}.dds").write_bytes(fim.dds_bytes(shapes[dynamic_shape]))
            sprites.append((sprite, path))
        print(f"Wrote {len(sprites)} icons to {fim.output_dir(comp.output_folder, comp.icon_type)}/{args.group}/")
        if failed:
            print("Failed: " + ", ".join(failed))
        if skipped:
            print(f"Left out {len(skipped)} tags (filters).")

    spec = fim.icon_type(comp.icon_type)
    clash = fim.sprite_collisions(world, [s for s, _ in sprites], spec.gfx)
    if clash:
        sys.exit("Sprite names used by another .gfx file: " + ", ".join(sorted(clash)))
    gfx = ROOT / spec.gfx
    text = gfx.read_bytes().decode("utf-8-sig") if gfx.is_file() else ""
    names = layout.names_from((ROOT / layout.ATTRS["countries"]).read_text("utf-8-sig"))
    updated = layout.ordered_script(fim.merge_sprites(text, sprites, spec.shine), spec.gfx, names)
    gfx.write_bytes(updated.encode("utf-8"))
    print(f"Updated {spec.gfx} ({len(sprites) * (2 if spec.shine else 1)} sprites written)")


if __name__ == "__main__":
    main()
