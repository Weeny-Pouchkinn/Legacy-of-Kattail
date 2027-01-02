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
- building_icons.py {draw,install}: building icon strip in the base game's flat orange style, drawn from shapes, with a review sheet
- wonder_icons.py: the 25 wonders as base game landmark icons (intact and ruined), drawn from shapes, with a preview sheet. Installs nothing
- crossing_icons.py: bridges, tunnels and canals in the same style, from the real state shapes (open, destroyed, grey), with a preview sheet. Installs nothing
- wonder_assets.py: installs the Wonders panel textures from those two. Add new Wonders to its WONDERS table
- wonder_data.py: table of all Wonders and crossings (bonuses, start levels, required states, costs). Checks the files made from it, --write makes them again
- even_window_border.py: installs the 1b and 2b window borders with equal frame widths, made from the base game's textures
- space_icons.py {look} [--install]: Satellite Bus and Habitat Module icons, rendered from models with Blender
- build_dams.py [katlantropa|great_lake]: shapes of both giant dams, rendered on the real terrain beside the base game dam. Copy its terrain() and land() to judge any map model at true scale
- install_dams.py [katlantropa|great_lake] [--keep] [--install], or check: bakes them into game models, with flags that wave. Copy it for static map models that need a baked texture or a looping bone animation
- build_space_center.py [--install]: Space Center map model from the launchpad GLB, shaded per corner through a small color ramp. Copy this for other untextured building models
- project_icons.py {pose,draw,install}: blueprint line icons of the special projects, drawn from models and own shapes (blueprint_lines.py)
- module_icons.py [--install or --check]: tank designer component icons. --check finds icons of the wrong size, see file_layout.md
- species_infantry.py {build,check}: repairs the fitted species soldiers, rigs and animates the Vasmar and Nekeox giants
- yinjite_infantry.py [again|study|review|install]: the Yinjite soldier (YIN), head and helmet sculpted as distance fields on the shared infantry body. Previews in output/yinjite
- arivoejo_infantry.py [KAP SMP MUL] [render or install]: capybara, platypus and mole soldiers, heads and tails sculpted as distance fields on the Procione body and helmet. Writes meshes, exoskeleton versions, .blend files and Review.png to output/arivoejo. install writes the game files
- macaquian_infantry.py [paint, render or install] [quick]: the four-eyed, tailed Macaquian soldier of SAR, FMT and ELC, built with the steps of arivoejo_infantry.py. quick renders only the close-ups. Writes to output/macaquian. install writes the game files
- puffian_infantry.py [--install, --clips, --quick or --camo]: the Puffian soldier with four arms and four legs, his clips and previews. --install writes his game files
- ship_models.py: warship models and previews, see ship_models.md
- west_flusion_flags.py: region states and flags of the West Flusion tags, drawn from the state map, writes a preview sheet
- ship_camo.py [install]: warships in dazzle, party, Mist and Measure 21 camouflage, selectable by every nation, see ship_models.md
- install_ships.py: installs the warships, ship icons and combat silhouettes, see ship_models.md
- blimp_carrier/: rigs, animates and installs the armored blimp carrier and its planes, see its README.md
- riesigerkatzenpanzer/: builds, animates and installs the Riesigerkatzenpanzer, see its README.md
- build_flood_water.py: builds the water surface of the flooded Crabspian Sea and test-compiles its shader, see agent_configuration/mechanics/flooded_sea.md
- build_spg.py: the heavy and atomic self-propelled guns, see vehicle_camo.md
- build_amphibious.py: amphibious light, medium and heavy tanks, see vehicle_camo.md
- build_thermobaric.py: thermobaric vehicles and electromagnetic howitzers, see vehicle_camo.md
- component_icons.py [NAME] [--install]: icons of every tank designer component, with review sheets beside the original icons
- ship_icons.py [NAME] [--install]: icons of every ship designer component, with review sheets beside the original icons
- detailed_icons.py: drawings that ship_icons.py and component_icons.py use first, mostly from downloaded models
- model_scout.py search WORDS or check NAME ID: finds Sketchfab models and warns about AI tags, game models and licences
- icon_models.py [NAME]: loads the downloaded models in data/ for the designer icons and shows how each looks
- category_icons.py [--install]: icons of the ship and tank designer categories, drawn with the component shapes
- ship_blueprints.py [NAME] [--install or --ruler]: the ship designer's pictures and windows, drawn from the mod's own ships
- plane_icons.py [NAME] [--install]: icons of every air designer component and category
- mio_company_names.py: proposes one MIO company per type per country, named after its best non-capital state; writes plans/mio-company-names.md, --install puts them in the templates and LOK_mio_l_english.yml
- focus_assets.py [NAME ...]: 512 px transparent pictures of every vehicle, aircraft and ship from eight sides, in the style of the user's focus icon pieces (dark metal, soft black halo), in grey and in green, red or blue, or in their default game colours, also at piece size, with preview sheets (output/focus_assets). `--library` files them in the Painter's focus icon library
- mio_icons.py [NAME ...] [--dry-run | --install]: equipment category and trait icons of the military industrial organizations, drawn from the cached unit models
- tech_icons.py [NAME] [--install]: technology tree icons of the air, ship and tank component technologies, drawn from those components
- air_ai_designs.py: writes the aircraft designs of the AI (common/ai_equipment/lok_planes.txt) from tables, within engine thrust and component limits. Run it after changing plane modules, airframes or air technologies
- plane_blueprints.py [--install or --ruler]: the air designer's side profiles and windows, drawn from the mod's own aircraft
- build_rail_units.py [NAME ...] [--paint]: models of the trains, armored train, railway gun and rail missile system with review sheets
- rail_camo.py [STAGE ...] [--only NAME ...] [--schemes NAME ...]: the rail models in every vehicle camouflage (regular trains: civilian paint only), with bones, firing clips, technology, battalion and project icons. `install` puts them in the mod
