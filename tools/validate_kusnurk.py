"""Read-only regressions for Kusnurk's technocrat coup and North Akiba peace.

This checks script structure and references, not HOI4 engine behaviour. The
separate non-technocrat audit documents existing problems without asserting
that those branches are complete.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "legacy_of_kattail_painter"))
from model import child, parse, read_text, scalar, walk


def load(relative: str):
    source = read_text(ROOT / relative)
    # The editor parser is permissive; check braces independently as well.
    plain = re.sub(r'"(?:\\.|[^"\\])*"|#[^\n]*', "", source)
    depth = 0
    for brace in re.findall(r"[{}]", plain):
        depth += 1 if brace == "{" else -1
        assert depth >= 0, (relative, "unexpected closing brace")
    assert depth == 0, (relative, "unbalanced braces")
    return source, parse(source)


def identified(source, nodes, identifier):
    return next(n for _, n in walk(nodes) if n.children
                and (n.key == "focus" or scalar(source, n.children, "is_triggered_only") == "yes")
                and scalar(source, n.children, "id") == identifier)


def values(source, nodes, key):
    return [source[n.value_start:n.end].strip('"')
            for _, n in walk(nodes) if n.key == key and n.children is None]


def main() -> None:
    focus_source, focus_roots = load("common/national_focus/KUS.txt")
    tree = child(focus_roots, "focus_tree")
    focuses = [n for n in tree.children if n.key == "focus"]
    ids = [scalar(focus_source, n.children, "id") for n in focuses]
    assert len(ids) == len(set(ids))
    start = ids.index("KUS_subdue_jarvalin")
    end = ids.index("KUS_mandate_bilingualism")
    for focus in focuses[start:end]:
        assert values(focus_source, [child(focus.children, "available")],
                      "has_government") == ["authoritarian_democratic"]
    assert "technoautocracy" not in focus_source

    for identifier in ("KUS_second_leap", "KUS_construct_computronium_factories"):
        focus = identified(focus_source, focuses, identifier)
        reward = child(focus.children, "completion_reward")
        guarded = child(reward.children, "if")
        limit = child(guarded.children, "limit")
        assert scalar(focus_source, limit.children, "owns_state") == "225"
        assert scalar(focus_source, limit.children, "controls_state") == "225"
        assert child(guarded.children, "225")
        fallback = child(child(reward.children, "else").children,
                         "random_owned_controlled_state")
        assert scalar(focus_source, child(fallback.children, "limit").children,
                      "is_core_of") == "ROOT"

    event_source, event_roots = load("events/KUS_events.txt")
    coup = identified(event_source, event_roots, "KUS_event.24")
    assert values(event_source, [coup], "ruling_party") == ["authoritarian_democratic"]
    assert values(event_source, [coup], "ideology") == ["authoritarian_democratic"]
    assert values(event_source, [coup], "promote_character") == ["KUS_Konstantin_Roko"]
    propaganda = identified(event_source, event_roots, "KUS_event.22")
    assert values(event_source, [propaganda], "ideology") == ["authoritarian_democratic"]
    assert "technoautocracy" not in event_source
    assert "ruling_party = gestalt" in event_source
    idea_source, idea_roots = load("common/ideas/lok_KUS_ideas.txt")
    idea = next(n for _, n in walk(idea_roots) if n.key == "KUS_technocrat_propaganda")
    modifier = child(idea.children, "modifier")
    assert scalar(idea_source, modifier.children, "authoritarian_democratic_drift") == "0.10"
    assert child(modifier.children, "fascism_drift") is None

    war_source, war_roots = load("common/decisions/KUS_NEK_war_decisions.txt")
    decision = next(n for _, n in walk(war_roots) if n.key == "NEK_kusnurk_peace")
    required = child(decision.children, "available")
    assert {n.key for n in required.children} == {"225", "229"}
    for state in required.children:
        assert scalar(war_source, state.children, "is_controlled_by") == "NEK"
    peace_source, peace_roots = load("events/LOK_journal_events.txt")
    peace = identified(peace_source, peace_roots, "LOK_NEK.1")
    trigger = child(peace.children, "trigger")
    for state in ("225", "229"):
        assert scalar(peace_source, child(trigger.children, state).children,
                      "is_controlled_by") == "NEK"
    option = child(peace.children, "option")
    preview = child(child(decision.children, "remove_effect").children, "effect_tooltip")
    for source, block in ((peace_source, option), (war_source, preview)):
        for state in ("225", "229"):
            assert scalar(source, child(block.children, state).children,
                          "transfer_state_to") == "NEK"
        dmz = {n.key for n in block.children if n.children
               and scalar(source, n.children, "set_demilitarized_zone") == "yes"}
        assert dmz == {"715", "218", "231"}, dmz
    for state in ("225", "229"):
        ceded = child(option.children, state)
        assert scalar(peace_source, ceded.children, "set_state_flag") == "compliance_60_@NEK"

    source, roots = load("common/decisions/KUS_decisions.txt")
    mining = [n for _, n in walk(roots) if n.children
              and child(n.children, "available")
              and any(x.key == "225" and x.children for _, x in walk([n]))]
    assert len(mining) == 7
    for decision in mining:
        available = child(decision.children, "available")
        for key in ("owns_state", "controls_state"):
            assert scalar(source, available.children, key) == "225"
            assert values(source, [child(decision.children, "cancel_trigger")], key) == ["225"]
    for identifier in ("KUS_crush_rebels", "KUS_reform_katzen_culture"):
        decision = next(n for _, n in walk(roots) if n.key == identifier)
        target = child(child(decision.children, "target_trigger").children, "FROM")
        for key in ("is_owned_by", "is_controlled_by"):
            assert scalar(source, target.children, key) == "ROOT"
            assert values(source, [child(decision.children, "cancel_trigger")], key) == ["ROOT"]

    for size in ("", "medium", "small"):
        directory = ROOT / "gfx/flags" / size
        source = directory / "KUS_neutrality.tga"
        target = directory / "KUS_authoritarian_democratic.tga"
        assert source.read_bytes() == target.read_bytes()
        with Image.open(source) as original, Image.open(target) as copied:
            assert (original.size, original.mode) == (copied.size, copied.mode)

    for relative in ("KUS_l_english.yml", "LOK_journal_entries_l_english.yml",
                     "LOK_news_l_english.yml"):
        data = (ROOT / "localisation/english" / relative).read_bytes()
        assert data.startswith(b"\xef\xbb\xbfl_english:\r\n")
        keys = re.findall(r'^\s*([^\s:#]+):\d*\s*"', data.decode("utf-8-sig"), re.M)
        assert not [k for k, count in Counter(keys).items() if count > 1]
    print(f"Kusnurk checks passed: {end - start} authdem focuses, coup/propaganda, "
          "peace requirements/preview/effects, 7 mining and 2 state decisions, "
          "3 exact flag copies, localisation BOM/headers/unique keys, script braces.")


if __name__ == "__main__":
    main()
