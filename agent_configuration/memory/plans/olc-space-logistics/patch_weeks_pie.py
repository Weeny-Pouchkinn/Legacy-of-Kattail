"""One-off patch (2026-11-28): ETAs in weeks; allocation shares and pie-chart frames. Patches gen_effects.py."""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()

def rep(old, new):
    global s
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, new)

# ETAs in weeks (rates are OLC per week, so remaining / rate is already weeks).
rep('# Inputs t_progress, t_cost, t_rate (OLC/week). Outputs t_eta (days; c_never when nothing',
    '# Inputs t_progress, t_cost, t_rate (OLC/week). Outputs t_eta (weeks, rounded up; c_never when nothing')
rep('''		clamp_temp_variable = { var = t_eta min = 0 }
		multiply_temp_variable = { t_eta = c_days_per_week }
		divide_temp_variable = { t_eta = t_rate }''', '''		clamp_temp_variable = { var = t_eta min = 0 }
		divide_temp_variable = { t_eta = t_rate }''')
rep('# Project rates, ETAs (days) and progress-bar frames.', '# Project rates, ETAs (weeks) and progress-bar frames.')
rep('''		set_temp_variable = { t_ai_eta = t_ai_cost }
		multiply_temp_variable = { t_ai_eta = c_days_per_week }
		divide_temp_variable = { t_ai_eta = t_ai_rate }''', '''		set_temp_variable = { t_ai_eta = t_ai_cost }
		divide_temp_variable = { t_ai_eta = t_ai_rate }''')

# Pie chart: shares of the theoretical OLC per category, unused share, and cumulative frames.
rep("\tset_temp_variable = { c_never = 999999 }\n",
    "\tset_temp_variable = { c_never = 999999 }\n\tset_temp_variable = { c_pie_frames = constant:lok_olc.pie_frames }\n")
CATS = ['spy', 'gps', 'relay', 'colony', 'upgrade']
pie = '''	# Allocation shares (% of theoretical OLC) for the pie chart and legend.
	set_temp_variable = { t_pct_used = 0 }
'''
for c in CATS:
    pie += '\tset_variable = { lok_olc_pct_%s = 0 }\n' % c
pie += '''	if = {
		limit = { check_variable = { lok_olc_theoretical > 0 } }
'''
for c in CATS:
    pie += '''		set_variable = { lok_olc_pct_%(c)s = g_%(c)s }
		divide_variable = { lok_olc_pct_%(c)s = lok_olc_theoretical }
		multiply_variable = { lok_olc_pct_%(c)s = 100 }
		add_to_temp_variable = { t_pct_used = lok_olc_pct_%(c)s }
''' % {'c': c}
pie += '''	}
	clamp_temp_variable = { var = t_pct_used min = 0 max = 100 }
	set_variable = { lok_olc_pct_used = t_pct_used }
	set_variable = { lok_olc_pct_unused = 100 }
	subtract_from_variable = { lok_olc_pct_unused = t_pct_used }
	if = {
		limit = { check_variable = { lok_olc_theoretical = 0 } }
		set_variable = { lok_olc_pct_unused = 0 }
	}
	# Cumulative wedge frames, drawn from the top clockwise: spy, GPS, relay, colony, upgrade.
	set_temp_variable = { t_cum = 0 }
'''
for c in CATS:
    pie += '''	add_to_temp_variable = { t_cum = lok_olc_pct_%(c)s }
	set_variable = { lok_olc_pie_frame_%(c)s = t_cum }
	multiply_variable = { lok_olc_pie_frame_%(c)s = c_pie_frames }
	divide_variable = { lok_olc_pie_frame_%(c)s = 100 }
	round_variable = lok_olc_pie_frame_%(c)s
	clamp_variable = { var = lok_olc_pie_frame_%(c)s min = 0 max = c_pie_frames }
	add_to_variable = { lok_olc_pie_frame_%(c)s = 1 }
''' % {'c': c}
pie += '\n'
rep('\t# Project rates, ETAs (weeks) and progress-bar frames.\n', pie + '\t# Project rates, ETAs (weeks) and progress-bar frames.\n')
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('patched')
