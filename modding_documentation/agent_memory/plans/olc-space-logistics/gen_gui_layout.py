"""Generates interface/lok_olc.gui with every logical row grouped in its own container.

Each group is a containerWindowType (clipping = no). Move a group by changing its position;
children are positioned relative to it. After this file is generated the .gui is the source of
truth: hand edits there are fine. Usage: python gen_gui_layout.py interface/lok_olc.gui
"""
import re
import sys

SATS = [('spy', 'Spy'), ('gps', 'GPS'), ('relay', 'Relay')]
LEGEND = ['spy', 'gps', 'relay', 'colony', 'upgrade', 'unused']
out = []

def ind(n):
    return '\t' * n

def text(n, name, x, y, w, h=20, font='hoi_16mbs', tooltip=None, fmt=None, key=None):
    s = [ind(n) + 'instantTextBoxType = {',
         ind(n + 1) + 'name = "%s"' % name,
         ind(n + 1) + 'position = { x = %d y = %d }' % (x, y),
         ind(n + 1) + 'font = "%s"' % font,
         ind(n + 1) + 'text = "%s"' % (key or name),
         ind(n + 1) + 'maxWidth = %d' % w,
         ind(n + 1) + 'maxHeight = %d' % h]
    if fmt:
        s.append(ind(n + 1) + 'format = %s' % fmt)
    if tooltip:
        s.append(ind(n + 1) + 'pdx_tooltip = "%s"' % tooltip)
    s.append(ind(n) + '}')
    return '\n'.join(s)

def icon(n, name, x, y, sprite, frame=None):
    s = [ind(n) + 'iconType = {',
         ind(n + 1) + 'name = "%s"' % name,
         ind(n + 1) + 'position = { x = %d y = %d }' % (x, y),
         ind(n + 1) + 'spriteType = "%s"' % sprite]
    if frame:
        s.append(ind(n + 1) + 'frame = %d' % frame)
    s += [ind(n + 1) + 'alwaystransparent = yes', ind(n) + '}']
    return '\n'.join(s)

def button(n, name, x, y, quad=None, sprite=None, scale=None, tooltip=None, sound='click_default',
           text_key=None, extra=()):
    s = [ind(n) + 'buttonType = {',
         ind(n + 1) + 'name = "%s"' % name,
         ind(n + 1) + 'position = { x = %d y = %d }' % (x, y)]
    if quad:
        s.append(ind(n + 1) + 'quadTextureSprite = "%s"' % quad)
    if sprite:
        s.append(ind(n + 1) + 'spriteType = "%s"' % sprite)
    if text_key:
        s += [ind(n + 1) + 'buttonText = "%s"' % text_key, ind(n + 1) + 'buttonFont = "hoi_16mbs"']
    if scale:
        s.append(ind(n + 1) + 'scale = %s' % scale)
    s += [ind(n + 1) + e for e in extra]
    s.append(ind(n + 1) + 'clicksound = %s' % sound)
    if tooltip:
        s.append(ind(n + 1) + 'pdx_tooltip = "%s"' % tooltip)
    s.append(ind(n) + '}')
    return '\n'.join(s)

def comment_out(block):
    """Comment out a generated block, keeping its indentation (tabs, then '# ')."""
    out = []
    for line in block.split('\n'):
        m = re.match(r'(\t*)(.*)', line)
        out.append(m.group(1) + '# ' + m.group(2))
    return '\n'.join(out)

def group(n, name, x, y, w, h, children, comment=None):
    s = []
    if comment:
        s.append(ind(n) + '# ' + comment)
    s += [ind(n) + 'containerWindowType = {',
          ind(n + 1) + 'name = "%s"' % name,
          ind(n + 1) + 'position = { x = %d y = %d }' % (x, y),
          ind(n + 1) + 'size = { width = %d height = %d }' % (w, h),
          ind(n + 1) + 'clipping = no',
          '']
    s.append('\n\n'.join(children))
    s.append(ind(n) + '}')
    return '\n'.join(s)

def priority(n, cat, x, y):
    """'- N +' priority control for one OLC category."""
    return group(n, 'lok_olc_w_%s_group' % cat, x, y, 60, 26, [
        button(n + 1, 'lok_olc_w_%s_minus' % cat, 0, 0, quad='GFX_lok_olc_btn_minus', scale='0.7',
               tooltip='lok_olc_weight_minus_tt'),
        text(n + 1, 'lok_olc_w_%s_value' % cat, 10, 3, 36, fmt='center', tooltip='lok_olc_w_%s_tt' % cat),
        button(n + 1, 'lok_olc_w_%s_plus' % cat, 35, 0, quad='GFX_lok_olc_btn_plus', scale='0.7',
               tooltip='lok_olc_weight_plus_tt'),
    ])

def share_row(n, k, y):
    return group(n, 'lok_olc_%s_group' % k, 3, y, 680, 26, [
        text(n + 1, 'lok_olc_%s_label' % k, 0, 4, 150),
        button(n + 1, 'lok_olc_%s_minus' % k, 158, 0, quad='GFX_lok_olc_btn_minus', scale='0.6',
               tooltip='lok_olc_share_minus_tt'),
        icon(n + 1, 'lok_olc_%s_bar' % k, 186, -2, 'GFX_lok_olc_share_bar'),
        button(n + 1, 'lok_olc_%s_plus' % k, 352, 0, quad='GFX_lok_olc_btn_plus', scale='0.6',
               tooltip='lok_olc_share_plus_tt'),
        text(n + 1, 'lok_olc_%s_text' % k, 186, 8, 160, fmt='center'),
    ])

def sat_row(n, s, y):
    kids = [
        text(n + 1, 'lok_olc_sat_%s_label' % s, 0, 0, 150, h=32, fmt='center', tooltip='lok_olc_sat_%s_tt' % s),
        button(n + 1, 'lok_olc_sat_%s_start' % s, 152, 0, sprite='GFX_lok_olc_btn_launch', scale='0.9',
               tooltip='lok_olc_sat_%s_start_tt' % s),
        button(n + 1, 'lok_olc_sat_%s_cancel' % s, 152, 0, quad='GFX_lok_olc_btn_cancel', scale='0.9',
               tooltip='lok_olc_sat_cancel_tt', sound='click_close'),
        icon(n + 1, 'lok_olc_sat_%s_bar' % s, 188, 2, 'GFX_lok_olc_progress_bar'),
        text(n + 1, 'lok_olc_sat_%s_text_next' % s, 188, 6, 160, fmt='center'),
        text(n + 1, 'lok_olc_sat_%s_text_active' % s, 188, 11, 160, fmt='center'),
        text(n + 1, 'lok_olc_sat_%s_text_waiting' % s, 188, 11, 160, fmt='center'),
        text(n + 1, 'lok_olc_sat_%s_text_max' % s, 188, 6, 160, fmt='center'),
        priority(n + 1, s, 350, 2),
    ]
    return group(n, 'lok_olc_sat_%s_group' % s, 3, y, 680, 30, kids)

def entry(name, prefix, button_name, tooltip):
    kids = [
        text(2, '%s_name' % prefix, 0, 6, 120),
        icon(2, '%s_bar' % prefix, 124, 2, 'GFX_lok_olc_progress_bar'),
        text(2, '%s_text_active' % prefix, 124, 13, 160, h=16, fmt='center'),
        text(2, '%s_text_waiting' % prefix, 124, 13, 160, h=16, fmt='center'),
        button(2, button_name, 298, 2, quad='GFX_lok_olc_btn_cancel', scale='0.8', tooltip=tooltip, sound='click_close'),
    ]
    return '\n'.join([ind(1) + 'containerWindowType = {',
                      ind(2) + 'name = "%s"' % name,
                      ind(2) + 'size = { width = 330 height = 30 }',
                      '', '\n\n'.join(kids), ind(1) + '}'])

# ---------------------------------------------------------------- toggle
toggle = '''	# Bottom-right toggle button. Adjust position here if it overlaps other bottom-right UI.
	containerWindowType = {
		name = "lok_olc_toggle_window"
		position = { x = -330 y = -122 }
		size = { width = 56 height = 44 }
		orientation = lower_right

		buttonType = {
			name = "lok_olc_toggle_button"
			position = { x = 2 y = 2 }
			quadTextureSprite = "GFX_lok_olc_btn_toggle"
			clicksound = click_default
			pdx_tooltip = "lok_olc_toggle_button_tt"
		}
	}'''

# ---------------------------------------------------------------- panel
P = 2
panel_kids = [
    '\t\tbackground = {\n\t\t\tname = "Background"\n\t\t\tquadTextureSprite = "GFX_tiled_window_2b_border"\n\t\t}',
    text(P, 'lok_olc_title', 240, 12, 600, h=40, font='hoi_36header'),
    button(P, 'lok_olc_close_button', -44, 10, quad='GFX_lok_olc_btn_cancel', sound='click_close',
           extra=['Orientation = "UPPER_RIGHT"', 'shortcut = "ESCAPE"']),
    group(P, 'lok_olc_summary_group', 20, 56, 660, 90, [
        text(P + 1, 'lok_olc_summary_theoretical', 0, 0, 660, fmt='center', tooltip='lok_olc_summary_theoretical_tt'),
        text(P + 1, 'lok_olc_summary_used', 0, 22, 660, fmt='center'),
        text(P + 1, 'lok_olc_reason_full', 20, 44, 640, fmt='center'),
        comment_out(text(P + 1, 'lok_olc_reason_projects', 20, 44, 640, fmt='center')),
        text(P + 1, 'lok_olc_summary_factories', 0, 66, 660, fmt='center'),
    ], comment='Summary: theoretical / used OLC, why usage is limited, factories drawn'),
    group(P, 'lok_olc_factories_group', 17, 160, 690, 90, [
        text(P + 1, 'lok_olc_header_factories', 0, 0, 660, h=28, font='hoi_24header'),
        share_row(P + 1, 'civ', 32),
        share_row(P + 1, 'mil', 60),
    ], comment='Factory shares: one row per factory type (label, -, bar, +, value)'),
    group(P, 'lok_olc_satellites_group', 17, 256, 690, 140, [
        text(P + 1, 'lok_olc_header_satellites', 0, 0, 560, h=28, font='hoi_24header'),
        text(P + 1, 'lok_olc_header_priority', 345, 8, 70, fmt='center', tooltip='lok_olc_header_priority_tt'),
    ] + [sat_row(P + 1, s, 34 + 34 * i) for i, (s, _) in enumerate(SATS)],
        comment='Satellites: one row per type (label, launch/cancel, progress, priority)'),
    group(P, 'lok_olc_colonies_group', 17, 400, 690, 200, [
        group(P + 1, 'lok_olc_colonizing_group', 0, 0, 340, 200, [
            text(P + 2, 'lok_olc_header_colonizing', 0, 0, 230, h=28, font='hoi_24header', fmt='center'),
            priority(P + 2, 'colony', 240, 4),
            text(P + 2, 'lok_olc_colonizing_empty', 3, 34, 330, h=40),
            '\n'.join([ind(P + 2) + 'gridBoxType = {',
                       ind(P + 3) + 'name = "lok_olc_colony_list"',
                       ind(P + 3) + 'position = { x = 3 y = 32 }',
                       ind(P + 3) + 'size = { width = 330 height = 150 }',
                       ind(P + 3) + 'slotsize = { width = 330 height = 30 }',
                       ind(P + 3) + 'format = "UPPER_LEFT"',
                       ind(P + 3) + 'max_slots_horizontal = 1',
                       ind(P + 3) + 'max_slots_vertical = 5',
                       ind(P + 2) + '}']),
        ]),
        group(P + 1, 'lok_olc_upgrading_group', 345, 0, 340, 200, [
            text(P + 2, 'lok_olc_header_upgrading', 0, 0, 230, h=28, font='hoi_24header'),
            priority(P + 2, 'upgrade', 240, 4),
            text(P + 2, 'lok_olc_upgrading_empty', 3, 34, 330, h=40),
            '\n'.join([ind(P + 2) + 'gridBoxType = {',
                       ind(P + 3) + 'name = "lok_olc_upgrade_list"',
                       ind(P + 3) + 'position = { x = 3 y = 32 }',
                       ind(P + 3) + 'size = { width = 330 height = 150 }',
                       ind(P + 3) + 'slotsize = { width = 330 height = 30 }',
                       ind(P + 3) + 'format = "UPPER_LEFT"',
                       ind(P + 3) + 'max_slots_horizontal = 1',
                       ind(P + 3) + 'max_slots_vertical = 5',
                       ind(P + 2) + '}']),
        ]),
    ], comment='Colonies: establishment (left) and upgrades (right), each with its priority'),
    group(P, 'lok_olc_allocation_group', 712, 56, 176, 330, [
        text(P + 1, 'lok_olc_header_allocation', 0, 0, 176, h=22, font='hoi_18mbs', fmt='center'),
        group(P + 1, 'lok_olc_pie_group', 24, 28, 128, 128, [
            icon(P + 2, 'lok_olc_pie_base', 0, 0, 'GFX_lok_olc_pie_base'),
            icon(P + 2, 'lok_olc_pie_upgrade', 0, 0, 'GFX_lok_olc_pie_upgrade'),
            icon(P + 2, 'lok_olc_pie_colony', 0, 0, 'GFX_lok_olc_pie_colony'),
            icon(P + 2, 'lok_olc_pie_relay', 0, 0, 'GFX_lok_olc_pie_relay'),
            icon(P + 2, 'lok_olc_pie_gps', 0, 0, 'GFX_lok_olc_pie_gps'),
            icon(P + 2, 'lok_olc_pie_spy', 0, 0, 'GFX_lok_olc_pie_spy'),
            icon(P + 2, 'lok_olc_pie_rim', 0, 0, 'GFX_lok_olc_pie_rim'),
            text(P + 2, 'lok_olc_pie_center', 32, 46, 64, h=40, font='hoi_18mbs', fmt='center',
                 tooltip='lok_olc_pie_center_tt'),
        ], comment='Donut chart: grey base, cumulative wedges (upgrade..spy), rim'),
        group(P + 1, 'lok_olc_legend_group', 12, 168, 160, 150, [
            group(P + 2, 'lok_olc_legend_%s_group' % k, 0, 24 * i, 160, 22, [
                icon(P + 3, 'lok_olc_legend_%s_swatch' % k, 0, 1, 'GFX_lok_olc_pie_swatches', frame=i + 1),
                text(P + 3, 'lok_olc_legend_%s' % k, 22, 0, 138, fmt='center'),
            ]) for i, k in enumerate(LEGEND)
        ]),
    ], comment='Allocation chart and legend'),
]
panel = '\n'.join(['\t# Main panel.',
                   '\tcontainerWindowType = {',
                   '\t\tname = "lok_olc_panel_window"',
                   '\t\tposition = { x = -450 y = -315 }',
                   '\t\tsize = { width = 900 height = 630 }',
                   '\t\torientation = center',
                   '\t\tmoveable = yes',
                   '', '\n\n'.join(panel_kids), '\t}'])

doc = '\n\n'.join([
    'guiTypes = {\n\t# Orbital Logistics Capacity (OLC). Scripted GUIs: common/scripted_guis/lok_olc_guis.txt\n'
    '\t# Every logical row is a containerWindowType group: move the group to move the whole row.',
    toggle, panel,
    '\t# Entry: a state being colonised (scope: that state; ROOT: player).\n' +
    entry('lok_olc_colony_entry', 'lok_olc_colony_entry', 'lok_olc_colony_entry_abandon', 'lok_olc_abandon_tt'),
    '\t# Entry: a colony being upgraded (scope: that state; ROOT: player).\n' +
    entry('lok_olc_upgrade_entry', 'lok_olc_upgrade_entry', 'lok_olc_upgrade_entry_stop', 'lok_olc_stop_upgrade_tt'),
    '}']) + '\n'
open(sys.argv[1], 'w', encoding='utf-8', newline='\r\n').write(doc)
print('written')
