# Release-after-war system: audit and fix plan (2026-12-07, Claude Code)

Status: **implemented 2026-12-07** (static checks only). User answers: Q1 yes, Q2 yes, Q3 drop
"release everything" for now, Q4 monthly, Q5 block vanilla releases and peace-deal
puppets/liberations, Q6 yes, Q7 yes. F-1 option B and F-6 conversion were not built; F-8 tag-pool
feedback was not built. Leak sweep: remaining unguarded hits are safe (on_subject_free cosmetic
drops; KUS designers need KUS focuses; AFG/ICE are vanilla leftovers).

## Where the system lives

| Piece | File |
|---|---|
| `decide_fate_of_nation`, `return_occupied_cores_to_puppet` | `common/decisions/lok_general_decisions.txt:133-278` |
| `lok_is_releasable_conquest` (state, ROOT = occupier) | `common/scripted_triggers/lok_peace_triggers.txt` |
| `lok_peace.1` (release / keep occupation) | `events/LOK_events.txt:646-712` |
| `lok_create_blank_occupation_puppet` | `common/scripted_effects/LOK_scripted_effects.txt:55-139` |
| Merges: `lok_check_dynamic_puppet_reunifications`, `lok_merge_selected_dynamic_puppets`, `lok_set_dynamic_puppet_autonomy_rank` | `LOK_scripted_effects.txt:141-369` |
| Merge news/notice events | `events/LOK_puppet_management_events.txt` (`lok_puppet_management.1-3`) |
| Merge hook (commented out) | `common/on_actions/LOK_on_actions.txt:6129-6130` (`on_monthly_ZZZ`) |
| ROQ periphery | `common/autonomous_states/roqualian_puppet.txt`, loc `COUNTRY_autonomy_roqualian_puppet` in `ROQ_l_english.yml` |
| Copy source for blank puppets | `BPT` (`common/countries/LOK_blank_puppet_template.txt`) |

Flow today: decision (target = any non-existing nation with releasable land) -> stores
`lok_pending_release_country` + `lok_pending_occupation_puppet_states` -> `lok_peace.1` ->
option A creates `create_dynamic_country { original_tag = X copy_tag = BPT }`, cores and land
only on the released states, autonomy puppet (ROQ: `autonomy_roqualian_puppet`, KUS federal:
independent faction member) / option D keeps the occupation (decision returns after 180 days).

## Requirements vs current state

| Requirement | Today |
|---|---|
| Two nations can each release the same nation, giving two puppets | **Works** (cores only on each puppet's own land). Only while the original nation does not exist. |
| Decision to return land to my released puppet | **Mostly works** (`return_occupied_cores_to_puppet`), but misses KUS federal members and the puppet's own cores (see I-3, I-4). |
| Released nations are always dynamic | **Decision path yes** (`copy_tag = BPT`). Vanilla release paths (politics screen, peace conference) still create real tags (I-8). Dynamic puppets still match `original_tag = X` content gates (I-9). |
| Options: Release (keep cores/claims/coreable) / Release everything (AI never) / Keep occupation | Only the first and third exist. |
| Overlord with the same original tag as its puppets merges with them | **Missing.** |
| Two free puppets of one nation in the same ideology group merge | Code exists but is **disabled**, ignores ideology and war, and has a broken survivor choice (I-1, I-2). |
| Special releases (ROQ always Périphérie) | **Works** via `autonomy_roqualian_puppet`, but hardcoded `tag = ROQ` / `tag = KUS` in the effect (I-6). |

## Issues found

- **I-1 Merges never run.** Both calls in `on_monthly_ZZZ` are commented out, so no merge (subject
  pair or independent pair) and no unique-puppet independence processing happens at all.
- **I-2 Subject-pair survivor choice is broken.** `lok_set_dynamic_puppet_autonomy_rank` writes a
  *temp* variable. It is called for first then second, so the temp holds second's rank, and
  `event_target:...second.lok_dynamic_puppet_autonomy_rank` reads a scoped variable that does not
  exist (0). The comparison ends up "second survives if its rank > 0", not "lower autonomy
  survives".
- **I-3 KUS federal path can never return later conquests.** `decide_fate_of_nation` is hidden
  once an independent union member of that nation exists, and `return_occupied_cores_to_puppet`
  only targets `subjects`, so the land is stuck with KUS.
- **I-4 Return decision only checks the original tag's cores**, not the puppet's own cores, and
  shows a raw `every_core_state` tooltip with no highlighted states.
- **I-5 Independent merge ignores ideology, wars and size.** It merges any two free dynamic puppets
  of one nation, even if at war with each other or in rival factions; the survivor is simply the
  first in iteration order (unless one is the player).
- **I-6 Hardcoded overlord checks.** `tag = ROQ` / `tag = KUS` in `lok_create_blank_occupation_puppet`
  and the decision: a dynamic/civil-war ROQ or KUS loses its release style. No single place to add
  a new special release.
- **I-7 No release while a rump nation survives.** `FROM = { exists = no }` (recorded in
  DECISIONS 2026-11-04). With always-dynamic puppets there is no tag clash any more.
- **I-8 Vanilla release paths create real tags with full content.** Game rule
  `allow_release_nations` defaults to FREE, no defines block it, and `on_release_as_puppet` /
  `on_release_as_free` are untouched vanilla copies.
- **I-9 Content keyed on `original_tag = X` reaches dynamic puppets.** ~711 such gates in
  focus/decisions/events/on_actions/scripted files. `nation_content_ended` (set on blank puppets)
  is checked mostly in decision categories. Example: `TAK_painting_cat` decisions use
  `allowed = { original_tag = TAK }`. Needs a sweep, not a guess. (Side note: TAK's own special
  domains use `create_dynamic_country` without `copy_tag`, so they copy KEP etc.)
- **I-10 Minor.** `target_trigger`'s `tag = var:original_tag` is redundant with
  `is_dynamic_country = no`; `lok_has_releasable_puppet_states` is cleared but never set; the
  old-save backfill in the merge effect is unnecessary (save compat does not matter) and could tag
  other content-ended dynamic countries; `decide_fate_of_nation` has no `highlight_states`; if the
  dynamic tag pool runs out the player gets no feedback (only `log`), yet the 180-day reconsider
  flag is set.

## Proposed fixes

### F-1 Event `lok_peace.1`: three options
- **A. Release** (AI 100): current behaviour, states = `lok_is_releasable_conquest`.
- **B. Release everything** (AI 0, option `trigger = { is_ai = no }`): every state that is a core of
  X, owned and controlled by ROOT, not ROOT's capital, including our cores, claims and coring
  array. Removes those states from `potential_cores_array` and clears our `compliance_*_@ROOT`
  flags. Engine cores/claims are kept (see Q3).
- **C. Keep the occupation** (AI 0): unchanged, 180-day reconsider.
- New trigger `lok_is_fully_releasable_land` (state, ROOT = occupier) for B. The decision becomes
  visible to players when only B-land exists.

### F-2 One release-style effect for special releases
`lok_apply_release_style` (new puppet scope, ROOT = releaser), an if-chain on ROOT's
`original_tag`: ROQ -> `autonomy_roqualian_puppet` (named "Periphery of X" by the autonomy
loc); KUS federal -> faction member + `KUS_sync_flusiobalkan_integration`; default ->
`autonomy_puppet`. New special releases are one more branch. Replaces the inline block in
`lok_create_blank_occupation_puppet`.

### F-3 Track released nations
On release add the new country to ROOT's array `lok_released_nations` (covers KUS federal
members). `return_occupied_cores_to_puppet` targets that array (literal "nations I released") and
transfers states that are cores of the puppet **or** of its original tag and pass
`lok_is_releasable_conquest`, with `highlight_states` and a custom tooltip naming the puppet.
`decide_fate_of_nation` is hidden while a living entry of that array has original tag X and is
still our subject or union member (fixes I-3/I-4).

### F-4 Allow release while a rump exists (if Q1 = yes)
Drop `FROM = { exists = no }`; target existing nations too, excluding nations we are at war
with and our own subjects. Needs `target_non_existing = yes` kept so dead nations still list.

### F-5 Merges (fixes I-1, I-2, I-5, adds the overlord rule)
Rewrite `lok_check_dynamic_puppet_reunifications` with three rules, one pair per pass:
1. **Overlord absorbs:** a non-unique subject whose `original_tag` equals its overlord's
   `original_tag` is annexed by the overlord (cores copied, troops transferred).
2. **Same overlord:** two non-unique subjects of one overlord with the same original tag merge;
   lower autonomy survives (rank stored with `set_variable` on each country, then compared), the
   player always survives.
3. **Both free:** two free dynamic puppets of one nation merge only if both are in the same gov
   group (new scripted trigger `lok_shares_gov_group_with = { target = ... }` built from the four
   `has_*_gov_group` triggers), are not at war with each other and are not in different factions.
   Survivor: player, else more controlled states.
Drop the old-save backfill. Hook: see Q4.

### F-6 Vanilla releases become dynamic (if Q5 = yes)
In `on_release_as_puppet` / `on_release_as_free` (ROOT = released, FROM = releaser): if ROOT is not
dynamic, create `create_dynamic_country { original_tag = ROOT copy_tag = BPT }`, move all states and
cores, copy autonomy (puppet case), `change_tag_from` if a player is involved, and remove the real
tag. Whether peace-conference releases fire these on_actions is unverified: in-game check needed.

### F-7 Content leak sweep (separate pass)
Add a read-only tool listing `original_tag = <TAG>` gates in events, decisions, focuses and
on_actions that lack a `nation_content_ended` guard, then guard the content-bearing ones.

### F-8 Cleanups
Remove the redundant `tag = var:original_tag`, the dead flag, hardcoded `tag = ROQ/KUS`; add
`highlight_states`; if no dynamic tag was available, do not set the reconsider flag and tell the
player with a short notification.

## Open questions

- **Q1** Allow releasing a nation that still exists as a rump (two puppets/rump then merge by F-5)?
  Recommended: yes.
- **Q2** "Same tag as two of my puppets": read as (a) overlord absorbs puppets of its own original
  tag and (b) two puppets of one nation under one overlord merge. Correct?
- **Q3** "Release everything": keep our engine cores/claims on those states (only the coring array
  is cleared)? Recommended: keep them.
- **Q4** Merge hook: monthly single pass from `on_monthly_ZZZ` (one world iteration per month,
  robust for "if somehow" cases) or event-driven only (`on_subject_free`, `on_government_change`,
  `on_subject_autonomy_level_change`, after each release; no periodic world loop)?
  Recommended: monthly ZZZ pass (it was the existing design) — needs the user's permission per the
  world-iteration rule.
- **Q5** Convert vanilla politics-screen / peace-conference releases into dynamic nations (F-6), or
  leave them (or set `allow_release_nations` default to BLOCKED)?
- **Q6** Should a free real nation X merge with a free dynamic X puppet of the same gov group
  (real X survives)? Recommended: yes.
- **Q7** Do F-7 (content-leak sweep) now or as its own task?
