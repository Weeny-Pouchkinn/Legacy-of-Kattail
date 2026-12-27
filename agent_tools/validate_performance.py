"""Static check for script that is too costly for how often the game runs it.

Usage: python agent_tools/validate_performance.py [--list]
visible and available run every frame while the decision view is open, target_trigger once a day
(game documentation, common/decisions/_documentation.md). highlight_states_trigger runs for every state
on the map for each visible decision. --list also prints accepted loops.
Covers common/decisions/, common/on_actions/LOK_on_actions.txt and common/scripted_guis/.
"""
import re
import sys
from validate_oshia import ROOT, source

# Neighbour, leader and character loops are short. The rest can cover a whole empire or the world.
WIDE = re.compile(r'\b((?:any|every|random|all)_(?:other_|enemy_|allied_|subject_|occupied_)?(?:country|state)'
                  r'|(?:any|every|random|all)_(?:owned|controlled|core|possible|country_with)\w*)\s*=\s*\{')
# Targeted decisions that may keep a wide loop in visible, with the reason
ACCEPTED = {'object_to_attaches': 'copied from the base game, stops at has_war',
            'request_reinstatement': 'exiles only', 'weapons_for_the_resistance': 'exiles only',
            'AUR_recruit_northern_nation': 'AUR only, few targets', 'AUR_recruit_central_nation': 'AUR only, few targets',
            'TAK_support_roq_state_independence': 'TAK only, few targets'}
DAILY = {'every_controlled_state': 2, 'random_state': 1}  # blimp carriers, debug nuclear war


def blocks(text, depth):
    """Named blocks indented by `depth` tabs."""
    for match in re.finditer(r'(?m)^\t{%d}(\w+)\s*=\s*\{' % depth, text):
        level, start = 0, match.end() - 1
        for end in range(start, len(text)):
            level += (text[end] == '{') - (text[end] == '}')
            if not level:
                yield match[1], text[start + 1:end]
                break


def scripted_triggers():
    return {name: body for path in (ROOT / 'common/scripted_triggers').glob('*.txt')
            for name, body in blocks(source(path.relative_to(ROOT)), 0)}


def wide_loops(text, triggers, seen=()):
    found = set(WIDE.findall(text))
    for name in re.findall(r'\b(\w+)\s*=\s*(?:yes|no)\b', text):
        if name in triggers and name not in seen:
            found |= wide_loops(triggers[name], triggers, (*seen, name))
    return found


def main():
    triggers, problems, notes, count = scripted_triggers(), [], [], 0
    for path in sorted((ROOT / 'common/decisions').glob('*.txt')):
        for _, category in blocks(source(path.relative_to(ROOT)), 0):
            for name, body in blocks(category, 1):
                count += 1
                parts = dict(blocks(body, 2))
                for _, trigger in blocks(parts.get('highlight_states', ''), 3):
                    slow = wide_loops(trigger, triggers) | set(re.findall(r'\barray\s*=\s*(global\.\w+)', trigger))
                    for item in slow:
                        problems.append(f'{path.name}: {name} searches {item} in its highlight for every state on the map')
                # Decision tooltips run their effects again every frame, hidden ones too
                for part in ('complete_effect', 'remove_effect'):
                    if re.search(r'every_state\s*=\s*\{\s*limit\s*=\s*\{\s*is_in_array\s*=\s*\{[^}]*global\.', parts.get(part, '')):
                        problems.append(f'{path.name}: {name} searches a global array for every state in {part}, which lags on hover. '
                                        'Loop over the array in a hidden event')
                if not re.search(r'(?m)^\t\t(?:targets|target_array|target_trigger|state_target)\s*=', body):
                    continue
                for part in ('visible', 'available'):
                    for loop in wide_loops(parts.get(part, ''), triggers):
                        line = f'{path.name}: {name} runs {loop} in {part} for every target, every frame. Move it to target_trigger'
                        (notes if name in ACCEPTED else problems).append(line)
    for path in sorted((ROOT / 'common/scripted_guis').glob('*.txt')):
        for _, group in blocks(source(path.relative_to(ROOT)), 0):
            for name, body in blocks(group, 1):
                for loop in wide_loops(dict(blocks(body, 2)).get('visible', ''), triggers):
                    problems.append(f'{path.name}: interface {name} runs {loop} in visible every frame')
    for name, body in blocks(source('common/on_actions/LOK_on_actions.txt'), 1):
        if name.startswith('on_daily'):
            for loop in set(WIDE.findall(body)):
                if len(re.findall(rf'\b{loop}\s*=', body)) > DAILY.get(loop, 0):
                    problems.append(f'LOK_on_actions.txt: {name} has a new {loop}. Prefer a weekly hook')
    if '--list' in sys.argv:
        print('\n'.join(notes))
    if problems:
        sys.exit('\n'.join(problems))
    print('Performance OK:', count, 'decisions,', len(notes), 'accepted loops')


if __name__ == '__main__':
    main()
