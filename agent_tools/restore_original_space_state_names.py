"""Restore all original space-state names by state ID; dry run by default.

Uses pre-map and pre-geographic-renaming backups, changing name scalars only.
The supplied Muno texture, map colours, ownership and all other state data stay.
"""
import argparse
import json
from pathlib import Path
import re
import shutil

from apply_moon_map import ROOT, PROPOSAL, Export, sha
from model import child, parse, scalar
from restore_moon_state_names import state_name_span

OUT = ROOT / 'agent_configuration/memory/plans/original-space-state-names'
GENERATED_LOC = 'localisation/english/geography/LOK_moon_state_names_l_english.yml'


def restore(apply):
    out = Export()
    audit = json.loads((PROPOSAL / 'audit.json').read_text(encoding='utf-8'))
    migration = json.loads((PROPOSAL / 'implementation.json').read_text(encoding='utf-8'))
    geographic = json.loads((PROPOSAL.parent / 'moon-state-names/manifest.json').read_text(encoding='utf-8'))
    old = Path(migration['backup']) / 'original'
    previous = Path(geographic['backup']) / 'original'
    localisations = {}
    for path in (ROOT / 'localisation/english').rglob('*.yml'):
        text = path.read_text(encoding='utf-8-sig')
        for key, label in re.findall(r'^\s*([^#\s:]+):\d*\s+"(.*)"', text, re.M):
            localisations.setdefault(key, set()).add(label)
    records = []
    for state in audit['source_states']:
        relative = state['path']
        current = out.source(relative).decode('utf-8-sig')
        source = next((p for p in [old / relative, previous / relative] if p.exists()), ROOT / relative)
        text = source.read_bytes().decode('utf-8-sig')
        key = scalar(text, child(parse(text), 'state').children, 'name')
        assert key == f'STATE_{state["id"]}', ('Unexpected historical key', state['id'], key)
        assert key in localisations and len(localisations[key]) == 1, ('Missing/ambiguous original name', key)
        node = state_name_span(current)
        updated = current[:node.value_start] + '"' + key + '"' + current[node.end:]
        out.text(relative, updated)
        records.append({'id': state['id'], 'path': relative, 'name_key': key, 'name': next(iter(localisations[key]))})
    generated = out.source(GENERATED_LOC)
    assert generated is not None and sha(generated) == geographic['changed_files'][GENERATED_LOC]
    # No gameplay reference may remain to the discarded directional keys.
    for folder in ['common', 'events', 'history', 'interface', 'localisation']:
        for path in (ROOT / folder).rglob('*'):
            if path.suffix not in {'.txt', '.gui', '.gfx', '.yml'}:
                continue
            relative = path.relative_to(ROOT).as_posix()
            if relative == GENERATED_LOC:
                continue
            replacement = out.stage / relative
            text = (replacement if replacement.exists() else path).read_text(encoding='utf-8-sig')
            assert 'LOK_MOON_STATE_' not in text, relative
    report = {'status': 'staged', 'backup': str(out.folder), 'states': records,
              'changed_files': out.changes, 'removed_files': [GENERATED_LOC], 'input_hashes': out.inputs}
    # Verify the entire staged change is only the intended name value.
    for record in records:
        relative = record['path']
        if relative not in out.changes:
            continue
        before = (ROOT / relative).read_bytes().decode('utf-8-sig')
        after = (out.stage / relative).read_bytes().decode('utf-8-sig')
        a, b = state_name_span(before), state_name_span(after)
        assert before[:a.value_start] == after[:b.value_start] and before[a.end:] == after[b.end:]
    if apply:
        out.commit()
        path = ROOT / GENERATED_LOC
        assert sha(path.read_bytes()) == sha(generated)
        backup = out.original / GENERATED_LOC
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup)
        path.unlink()
        report['status'] = 'applied'
        for record in records:
            path = ROOT / record['path']
            text = path.read_text(encoding='utf-8-sig')
            assert scalar(text, child(parse(text), 'state').children, 'name') == record['name_key']
    OUT.mkdir(parents=True, exist_ok=True)
    (out.folder / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    (OUT / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'original_names': len(records), 'state_files_changed': len(out.changes),
                      'removed_directional_localisation': GENERATED_LOC, 'backup': str(out.folder)}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    restore(parser.parse_args().apply)
