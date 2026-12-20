# Development tools

Run commands from the mod root.

- `python agent_tools/check.py` checks changes and flags loose development files.
- `python -m unittest discover -s agent_tools` runs the tool tests.
- See [lok.md](lok.md) for lookups and [workflow.md](../agent_configuration/rules/workflow.md) for validation.

Keep maintained scripts here, inputs in `data/` and templates in `templates/`.
The former root scripts in `legacy/` are archived. Review them before running them.
Use `scratch/` for one-offs, `output/` for reports and `cache/` for disposable indexes.
New files in these three directories are ignored. Existing tracked scripts and reports
have explicit exceptions. Promote reusable work before committing.
