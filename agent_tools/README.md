# Development tools

Run commands from the mod root.

- `python agent_tools/check.py` checks changes and flags loose development files.
- `python -m unittest discover -s agent_tools` runs the tool tests.
- `python agent_tools/audit_division_templates.py` lists division templates that break the unit rules (`--write` saves a report).
- See [lok.md](lok.md) for lookups and [workflow.md](../agent_configuration/rules/workflow.md) for validation.

Keep maintained scripts here, inputs in `data/` and templates in `templates/`.
The former root scripts in `legacy/` are archived. Review them before running them.
Use `scratch/` for one-offs, `output/` for reports and `cache/` for disposable indexes.
New files in these three directories are ignored. Existing tracked scripts and reports
have explicit exceptions. Promote reusable work before committing.
- unit_layout.py: folders and entity files of all unit models, see unit_layout.md
- entity_snapshot.py: compares what every map entity shows before and after a change
- presence_icons.py [--install]: state modifier icons of the Riesigerkatzenpanzer and blimp carrier, rendered from the installed models
- project_icons.py {pose,draw,install}: blueprint line icons of the special projects, drawn from models and own shapes (blueprint_lines.py)
- module_icons.py [--install or --check]: tank designer component icons. --check finds icons of the wrong size, see file_layout.md
- species_infantry.py {build,check}: repairs the fitted species soldiers, rigs and animates the Vasmar and Nekeox giants
- puffian_infantry.py [--install, --clips, --quick or --camo]: the Puffian soldier with four arms and four legs, his clips and previews. --install writes his game files
- ship_models.py: warship models and previews, see ship_models.md
- ship_camo.py [install]: warships in dazzle, party, Mist and Measure 21 camouflage, selectable by every nation, see ship_models.md
- install_ships.py: installs the warships, ship icons and combat silhouettes, see ship_models.md
- blimp_carrier/: rigs, animates and installs the armored blimp carrier and its planes, see its README.md
- riesigerkatzenpanzer/: builds, animates and installs the Riesigerkatzenpanzer, see its README.md
- build_flood_water.py: builds the water surface of the flooded Crabspian Sea and test-compiles its shader, see agent_configuration/mechanics/flooded_sea.md
- build_spg.py: the heavy and atomic self-propelled guns, see vehicle_camo.md
- build_thermobaric.py: thermobaric vehicles and electromagnetic howitzers, see vehicle_camo.md
- component_icons.py [NAME] [--install]: icons of every tank designer component, with review sheets beside the original icons
- ship_icons.py [NAME] [--install]: icons of every ship designer component, with review sheets beside the original icons
- detailed_icons.py: drawings that ship_icons.py and component_icons.py use first, mostly from downloaded models
- icon_models.py [NAME]: loads the downloaded models in data/ for the designer icons and shows how each looks
- category_icons.py [--install]: icons of the ship and tank designer categories, drawn with the component shapes
- ship_blueprints.py [NAME] [--install or --ruler]: the ship designer's pictures and windows, drawn from the mod's own ships
