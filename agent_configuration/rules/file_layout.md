# Country files and sprite destinations

Use python agent_tools/lok.py paths TAG and python agent_tools/lok.py sprites TYPE.
The shared code is legacy_of_kattail_painter/painter_data/file_layout.py.
The registry is agent_configuration/file_layout.json. Review new exceptions explicitly.

## English localisation

Keep the registered root-level vanilla overrides at their exact paths with only
the language header and comments. Moving the original files without leaving
these overrides reloaded 13,256 duplicate keys in the 2026-12-20 game log.
Keep actual keys in the organised subfolders. When removing comment markers,
remove the entire obsolete comment or retain a leading # on the remaining text.

- countries/TAG_l_english.yml holds country content, including events, decisions,
  focuses, tooltips and spirits. CKG is a shared project. Reuse an existing topic
  section or use a short topic heading in the form # === Estates ===.
- national_attributes/LOK_countries_l_english.yml holds normal, cosmetic and
  ideology-specific names, including DEF and ADJ. Alphabetise by the actual key.
  PURRSIA sorts under P. Trace the recipient when recording ownership. TAI
  applies PURRSIA to FRA in common/national_focus/TAI.txt, lines 397-400.
- national_attributes/LOK_parties_l_english.yml holds party names and long names.
- national_attributes/LOK_characters_l_english.yml holds character names and bios.
- national_attributes/LOK_character_traits_l_english.yml holds character traits.
  Keep existing shared traits in global/LOK_traits_l_english.yml and ideology
  definitions in global/LOK_ideologies_l_english.yml.
- Use global/LOK_mechanic_l_english.yml for shared systems. Keep geography,
  misc_and_generated and replace separate. The machine namelist and KHC registry
  belong in misc_and_generated. Use the KHC generator for registry changes.
- Painter owns geography/<folder>/LOK_<folder>_{state_names,victory_points}_l_english.yml.
  Use StateNames.sync() to create default copies after map edits. The stable paths
  come from file_layout.name_paths. Keep list suffixes and effect IDs unchanged.
  Only actual differences trigger renames. Verify a second sync produces no drafts.
  Preserve replace precedence. Never create a feature-specific country file.
- Indent localisation keys and headers by one space. Remove obsolete regional or
  status banners from national attributes. Preserve disabled keys and author notes.
- For obsolete character localisation, check active character definitions and
  script references first. A matching texture filename alone does not use a name key.
- Keep one # TAG - Country Name heading per contiguous country group and sort
  keys case-insensitively within sections. Keep comments with the entry they
  describe. Use the neutral name, falling back to the registry for unnamed tags.

## Characters and interface

- Painter writes common/characters/TAG.txt. The permanent home is independent
  of later recruitment. Unowned definitions can use LOK_shared.txt. Keep one
  characters wrapper, a country header and alphabetical character IDs.
- For scripted mapmode icons, draw the one-pixel gold frame inside the selected
  texture only. Verify all four edges and preserve the working sprite aliases.
- Use the sprite registry by asset type. Decision categories and decisions
  have separate destinations. Keep names and texture references intact.
  Sort by country then sprite ID. Portrait pairs retain their dedicated formatter.
  Species portraits keep native species sections and a sorted custom upload section.
- Keep UI layout order, native overrides and deliberately ordered files intact.
  Use LOK_feature.gui and LOK_feature.gfx for custom screens and their private art.
  Never sort fields inside definitions. Update the responsible generator for
  generated output. Archive obsolete content outside the runtime folders.
- Run python agent_tools/validate_file_layout.py and python agent_tools/check.py.
  Painter applies the same ordering before a guarded Save. Validate moves by
  comparing multisets of complete localisation lines and parsed definitions.
