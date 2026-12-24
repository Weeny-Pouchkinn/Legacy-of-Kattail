# Legacy of Kattail

HOI4 1.17 total conversion with custom map, cultures, species, productivity and coring.
Current user instructions win. Work directly, no subagents. Shared rules belong here
and in agent_configuration/rules/hoi4-modding-guide.md. Keep this entry point short.
Read that guide before writing script or localisation if it was not loaded.

## Repository layout

- Keep reusable scripts in agent_tools/, one-offs in agent_tools/scratch/, reports in agent_tools/output/ and documentation in agent_configuration/. Never create development artifacts at the root. Clean up your own disposable files. Promote reusable scripts before finishing.

- Before editing localisation, character files or interface assets, read agent_configuration/rules/file_layout.md. Run python agent_tools/lok.py paths TAG or sprites TYPE. Keep TAG - Country Name headers and alphabetise keys within sections.

## Workflow

- Whenever importing external material into the mod, including adapted work,
  add or update its entry in the root CREDITS.txt in the same change.
  Record the creator, title, source link, licence or permission, required
  notices and modifications. Flag missing details instead of guessing.
- Never use parameterized scripted effect or scripted trigger calls anywhere in this mod. Use parameterless calls with `= yes` and explicit variables, or inline the native effects. Never pass named argument blocks or use `$PARAM$` substitution in scripts.
- Start with git status and only the top entry of agent_configuration/memory/CURRENT_STATUS.md.
  Preserve others' work. Ask on collisions. Stage or commit only your changes and only on request.
- All diffusion models are banned for all project work, across every medium.
  Never use them directly or through tools, plugins or external services,
  even for experiments, intermediate steps, previews, edits or upscaling.
  Do not import diffusion-generated material. If a tool's method is unclear,
  verify it before use or choose a known non-diffusion method.
- Static checks only. The user runs the game. Never launch HOI4 or drive the desktop.
  No AI art. Reuse existing sprites and identify them. No descriptor.mod version or
  replace_path changes unless asked. Save compatibility is unnecessary.
- Propose a plan and batch questions for big content. Implement once answered.
  Reuse targeted decisions and existing effects. Keep effects in tooltips.
- Never hand-edit Painter-owned characters, flags, focus icons, state setup, names,
  demographics or generated rename effects. Use Painter or its inputs. Before Painter
  work read legacy_of_kattail_painter/agent_documentation/README.md.
  Use agent_tools/generate_khc_registry.py for the KHC registry. Edit OLC by hand,
  never run its retired generators.

## Read the relevant rules in agent_configuration/rules/

- workflow.md for detailed validation, handoff, protected files and planning conventions.
- lookup.md for source paths and tools. For country work read agent_configuration/countries/<TAG>.md first.
  After country changes run python agent_tools/country_overview.py TAG --write and update Notes.
- systems.md for mod systems and engine references. Check agent_configuration/mechanics/ for subsystem notes.
- script.md before script edits, plus focus.md for focuses. Trace scopes. Check every
  new script, loc and sprite ID with python agent_tools/id_check.py before use.
- localisation.md before localisation and tooltip edits. Never overwrite human text.
  Preserve existing bytes and line endings. New script uses tabs and UTF-8 CRLF,
  loc adds BOM. Use Python newline='' for edits, never PowerShell redirection.

## Efficient lookup

- Use python agent_tools/lok.py find ID, refs ID, trace ID --depth 2, show ID --part KEY
  or focus ID --reward. See agent_tools/lok.md. Verify ambiguous and dynamic references in source.
- Search identifiers first. Batch independent searches. Retrieve enclosing blocks,
  normally up to 60 lines per lookup. Never read entire big focus trees,
  LOK_on_actions.txt, LOK_rename_state_effects.txt or LOK_focus_icons.gfx.
- Avoid rereading unchanged material. Summarise repetitive data locally, generate
  repetitive script programmatically and review changed hunks. Keep investigation
  and reporting proportional. Turn repeated expensive searches into reusable tools.

## Finish

- Before finishing every task, review what you learned. Record each reusable lesson
  or user correction as a general rule in the relevant agent guide in the same change.
  Update conflicting guidance and add a regression check when practical. Follow the
  evidence and scope rules in workflow.md. Skip edits when nothing new was learned.
- Always run python agent_tools/check.py (pass own files in shared worktrees) and review
  git diff --stat. Map failures block unless proven pre-existing.
- After substantial work add a short agent-named entry atop CURRENT_STATUS.md.
  Record lasting decisions in DECISIONS.md. Grep only for older entries and decisions.
- Report changes, files, important IDs, exact static checks, uncertainties and real follow-ups.
