# AI space program and silent Orbital Rocketry grant: plan

Status: **implemented 2026-12-07 (Claude Code); all 8 questions answered with the
recommended options. See "Implementation" at the end for what differs from the proposal.** Builds on `olc-space-logistics.md`, `interceptor-constellation.md`
and `solar-constellation.md`. Effects live in the hand-maintained `lok_olc_effects.txt`.

## Part A: no "special project completed" popup at start

**Cause.** The one-time startup block in `common/on_actions/LOK_on_actions.txt` (~line 5232) runs
`complete_special_project = { project = sp:sp_lok_orbital_rocketry }` for every country except
PLR/HAR/KAR. Effects run after the game starts, so the engine shows the completion popup.

**Fix.** Grant it in country history, as the mod already does for Exo-Atmospheric Ballistics
(141 history files, no popup). History runs while the game sets up, so there is no notification.
- A one-off script adds
  `complete_special_project = { project = sp:sp_lok_orbital_rocketry }` to every
  `history/countries/*.txt` except PLR, HAR, KAR and the NPC owners MUN/XEN, right after the
  existing Exo-Atmospheric Ballistics block where there is one (else at the end of the file,
  before any dated block). Every non-dynamic tag has a history file (checked: 0 missing).
- The startup block drops its `complete_special_project` and keeps only
  `lok_olc_init_country = yes` for countries with the project, so they are initialised on day one.
- `agent_tools/validate_interceptor_constellation.py` `check_startup` currently requires exactly one
  on-action grant; it changes to: no on-action grant, a history grant in every file except the
  exclusions.
- Evidence it is silent is the existing Exo-Atmospheric Ballistics grants. If the popup still
  shows in game, the fallback is the on-action grant with `show_modifiers = no` (documented
  option, but it may only hide the modifier lines, not the popup).

## Part B: AI that uses the space program

### What the AI does today (`lok_olc_ai`, run in each AI's weekly tick)
- Civilian share 15% at peace, 0% at war; military share 0 always.
- One satellite tier at a time in a fixed order (first interceptor tier, relay, GPS, spy, solar,
  remaining interceptors). Priorities stay at the default 5.
- One colony at a time: a free state next to its colonies, else a random free state, contested
  only if its ETA beats the leader. One upgrade at a time on a random colony.
- Never uses troop transport. The space special projects have no `ai_will_do`, so AI research
  of Offworld Settlement (needed to colonise) is left to chance.
- Every AI with Orbital Rocketry (almost every country) diverts 15% of civilian factories as
  soon as any project exists, however small its economy. A 10-civ nation then needs about
  670 weeks for one colony, which wastes factories and CPU.

### B1. Who takes part: AI space tier, recomputed weekly
Variable `lok_olc_ai_tier` (0-3) from the civilian factory pool (`lok_olc_civ_pool`), with
constants in `lok_olc_constants.txt`:

| Tier | Pool (default) | Peace civ share | Parallel colonies | Parallel upgrades | Satellite tiers at once |
|---|---|---|---|---|---|
| 0 none | < 25 civs and no colony | 0% | 0 | 0 | 0 |
| 1 minor | 25-59, or owns a colony | 10% | 1 | 1 | 1 |
| 2 regional | 60-119 | 20% | 2 | 1 | 1 |
| 3 space power | 120+ | 30% | 3 | 2 | 2 |

Tier 0 skips every search, so most small AIs cost nothing. Shares are only a cap: OLC no project
can use is never produced, so a high share does not waste factories when there is little to do.

### B2. War behaviour
- Offensive or stable war (`surrender_progress < 0.1`, no enemy controlling its cores): half the
  peace share, and new colonies are not started; running projects continue.
- Losing war (surrender progress at or above 0.1, or a core state enemy-controlled): share 0,
  and satellites keep progress (pausing keeps it).
- Military factories stay at 0% (Q3).

### B3. Satellites by need (one scored pick instead of a fixed order)
A scripted effect `lok_olc_ai_pick_satellite` scores every startable type and starts the best.
Scores are constants, so tuning happens in one place:
- **Interceptor**: high if at war with, or bordering, a country with
  `lok_total_nuke_stockpile > 0`; low otherwise.
- **G.P.S. / Relay**: high at war or when the AI has a war goal or justification running;
  medium otherwise.
- **Spy**: medium; higher with an intelligence agency.
- **Solar**: high when the energy balance is negative
  (`has_resources_in_country = { resource = energy amount < 0 }`), low otherwise.
- Each completed tier of a type lowers its score a little, so the AI spreads tiers instead of
  maxing one.
- The AI also sets its priority weights: the satellite in progress 4, colony establishment 6,
  upgrades 3, transport 5 (constants).

### B4. Smart colonisation
- **Gate**: Offworld Settlement, tier at least 1, not losing a war, fewer active colonies than
  its tier allows.
- **How often**: the search runs at most every 4 weeks per country (variable with the next
  check day), not weekly, so the CPU cost stays bounded.
- **Candidates**: first the free neighbours of its own colonies (cheaper by the existing 33%
  adjacency discount and contiguous); only with no adjacent option, the whole
  `global.space_states_array`.
- **Score** per candidate (best one is taken, not a random one):
  - resources on the state, each weighted by value constants (fissiles > chromium/tungsten >
    aluminium/steel/oil; supertensiles, food and energy also weighted for when deposits exist),
    doubled for a resource the country is short of
    (`has_resources_in_country = { resource = X amount < 0 }`);
  - adjacency bonus (cost is 33% lower);
  - contest penalty: skip a state if its ETA would not beat the current leader's (existing
    `lok_olc_ai_would_win`), and never race an ally or faction member (Q7);
  - a state already being colonised by the same AI is skipped.
- **Abandon**: if a rival's ETA on the same state drops below 75% of its own for 4 checks in a
  row, the AI abandons that colony and searches again, instead of losing all progress at the
  end.

### B5. Upgrades
- Only once the AI has at least one colony beyond its parallel limit target, or when no candidate
  state is worth taking, so new colonies come first.
- Pick order: colonies with resources first, then the lowest level (cheapest upgrade).

### B6. Special project research
Add `ai_will_do` to the four space projects in `common/special_projects/projects/lok_projects.txt`,
weighted by the same factory pool:
- Orbital Rocketry: only for AIs that would reach tier 1 (for PLR/HAR/KAR, who lack it).
- Offworld Settlement: 0 below tier 1, rising with tier; highest for tier 3.
- Reusable / Atomic Rocketry: only after the AI uses OLC (has a colony or a satellite tier).
The scope of FROM/ROOT in project `ai_will_do` is checked against the special project
documentation before writing.

### B7. Not in scope (Q5)
AI orbital troop transport. It needs target choice and military judgement; the suggestion is a
later task.

### B8. Files
`common/scripted_effects/lok_olc_effects.txt` (`lok_olc_ai` rewritten, new
`lok_olc_ai_set_tier`, `lok_olc_ai_pick_satellite`, `lok_olc_ai_pick_colony` rewritten,
`lok_olc_ai_check_abandon`), `common/scripted_triggers/lok_olc_triggers.txt` (AI war-state and
need triggers), `common/script_constants/lok_olc_constants.txt` (AI table),
`common/special_projects/projects/lok_projects.txt`, history files (Part A),
`common/on_actions/LOK_on_actions.txt` (startup block only), the validator, plan and memory docs.
A markdown note next to any new reusable scripted effect, per the guide.

### B9. Validation (static)
- Extend the validator: tier from pool sizes, war share rules, satellite pick for each need,
  colony score ordering on mocked states (needs a small state-loop emulation), abandon rule,
  history grant coverage and exclusions.
- `agent_tools/check.py`, the OLC `validate.py`.
- The user checks in game: AI spending in the Space Program of an observed AI, colony spread.

## Open questions

1. **Who takes part**: tier thresholds of 25 / 60 / 120 civilian factories, or majors only?
2. **How much they spend**: peace shares 10 / 20 / 30% by tier OK, or lower/higher?
3. **Military factories**: keep the AI at 0% (recommended), or let tier 3 use 10% at peace?
4. **War**: half share in a stable war and 0 when losing (recommended), or always 0 at war?
5. **Troop transport**: leave AI transport for a later task (recommended)?
6. **Popup fix**: history grant in every country file except PLR/HAR/KAR/MUN/XEN (recommended)?
7. **Diplomacy**: never race allies or faction members for a state (recommended)?
8. **Parallel colonies**: 1 / 2 / 3 by tier OK (the hard cap stays 5)?

## Implementation (2026-12-07)

- Answers: tiers 25 / 60 / 120 civs, shares 10 / 20 / 30%, mils 0, half share in a stable war
  and 0 when losing, no AI transport, history grant, never race friends, 1 / 2 / 3 colonies.
- Effects (`lok_olc_effects.txt`): `lok_olc_ai_load_constants`, `lok_olc_ai_set_tier`,
  `lok_olc_ai`, `lok_olc_ai_pick_satellite` / `_rank_satellite`, `lok_olc_ai_pick_colony` /
  `_rate_colony_candidate`, `lok_olc_ai_pick_upgrade`, `lok_olc_ai_check_abandon`;
  `lok_olc_ai_would_win` kept. `lok_olc_clear_colony_target` also clears
  `lok_olc_ai_behind_@ROOT`.
- Triggers (`lok_olc_triggers.txt`): `lok_olc_ai_is_losing_war` (file constant
  `@lok_olc_ai_losing_surrender`), `lok_olc_ai_faces_nuclear_threat`,
  `lok_olc_ai_is_friend_of_root`, `lok_olc_ai_reaches_space_tier_one`.
- Constants: the `ai_*` block in `lok_olc_constants.txt` replaces `ai_civ_share_peace/war`.
- Differences from the proposal:
  - G.P.S./Relay score high at war only (no war-goal or justification check).
  - Upgrades go to the lowest-level colony; upgrades do not add resources, so resource
    colonies get no priority. Upgrades start when the colony slots are full, the last search
    found nothing (flag `lok_olc_ai_no_colony_target`), at war, or without Offworld Settlement.
  - The abandon counter runs every weekly update (4 weeks), not every colony search.
  - Tier 0 countries keep running projects paused (share 0) rather than cancelling them.
  - MUN and XEN no longer get Orbital Rocketry (the startup grant used to include them).
  - Ties between satellite types go to the first in the order spy, G.P.S., relay,
    interceptor, solar.
- Special projects: Orbital Rocketry weight 0 below 25 civilian factories (all civs, as the
  tier needs the programme); Offworld Settlement 0 at tier 0, x2 at tier 2, x4 at tier 3;
  Reusable/Atomic Rocketry 0 at tier 0 or without a colony or space gains, x2 at tier 3.
- Validation: `agent_tools/validate_olc_ai.py` (emulates the real effects on mocked countries and
  states); `agent_tools/validate_interceptor_constellation.py` startup check now covers the history
  grants.
