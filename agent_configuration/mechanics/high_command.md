# High Command

The UI iterates global.lok_khc_members using stable numeric dossier IDs.
The character record, dossier and current country are distinct. Keep IDs
stable when changing order or portraits.

Follow common/scripted_effects/lok_khc_effects.md. Add members to
agent_tools/data/katzen_high_command_members.json and run the registry generator
with --dry-run, --write and --check in sequence. Review the diff and run
python -B agent_tools/test_khc.py. Leave lok_khc_registry_generated.txt to the generator.

<!-- sources: lok_khc_register_initial_members lok_khc_register_member -->

## Source definitions

- [lok_khc_register_initial_members](../../common/scripted_effects/lok_khc_registry_generated.txt#L4)
- [lok_khc_register_member](../../common/scripted_effects/lok_khc_effects.txt#L5)
