"""One-off patch (2026-11-28): OLC rates per week; throughput cap removed. Patches gen_effects.py."""
import sys, re
p = sys.argv[1]
s = open(p, encoding='utf-8').read()

def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, (n, old[:70])
    s = s.replace(old, new)

# Units: weeks.
rep('lok_olc_theoretical, lok_olc_throughput_max, lok_olc_used,', 'lok_olc_theoretical, lok_olc_used,')
rep('set_temp_variable = { c_days_per_month = constant:lok_olc.days_per_month }',
    'set_temp_variable = { c_days_per_week = constant:lok_olc.days_per_week }')
for k in ['satellite', 'colony', 'upgrade']:
    rep('set_temp_variable = { c_min_months_%s = constant:lok_olc.min_months_%s }' % (k, k),
        'set_temp_variable = { c_min_weeks_%s = constant:lok_olc.min_weeks_%s }' % (k, k))
    rep('divide_temp_variable = { t_cap = c_min_months_%s }' % k, 'divide_temp_variable = { t_cap = c_min_weeks_%s }' % k)
s = s.replace('c_days_per_month', 'c_days_per_week')
s = s.replace('t_months', 't_weeks')
rep('# Demand per category (OLC/month). A project takes at most cost / minimum months, and',
    '# Demand per category (OLC/week). A project takes at most cost / minimum weeks, and')
rep('# Inputs t_progress, t_cost, t_rate (OLC/month).', '# Inputs t_progress, t_cost, t_rate (OLC/week).')

# Throughput cap removed: everything the sliders produce is on offer.
rep('# COUNTRY. Pools, theoretical OLC, throughput, demand, priority allocation and rates.',
    '# COUNTRY. Pools, theoretical OLC, demand, priority allocation and rates.')
m = re.search(r'\t# Max throughput, from Space Centers and modifiers\.\n.*?clamp_temp_variable = \{ var = t_offer max = lok_olc_throughput_max \}\n', s, re.S)
assert m
s = s[:m.start()] + '\tset_temp_variable = { t_offer = lok_olc_theoretical }\n' + s[m.end():]
rep('\tset_variable = { lok_olc_bonus_throughput_factor = 0 }\n', '')
rep('''		set_temp_variable = { t_bonus = constant:lok_olc.atomic_throughput_factor }
		add_to_variable = { lok_olc_bonus_throughput_factor = t_bonus }
''', '')
old_reason = s[s.index('\t# Why usage is below the theoretical OLC'):s.index('\t# Project rates, ETAs')]
rep(old_reason, '''	# Usage below the theoretical OLC means projects cannot take more; the rest is not produced.
	clr_country_flag = lok_olc_limited_projects
	set_temp_variable = { t_short = lok_olc_theoretical }
	subtract_from_temp_variable = { t_short = lok_olc_used }
	if = {
		limit = { check_variable = { t_short > 0.01 } }
		set_country_flag = lok_olc_limited_projects
	}

''')
rep('''	# Nothing to spend on without throughput.
	if = {
		limit = { check_variable = { lok_olc_throughput_max > 0 } }''', '''	# Nothing to spend on without OLC.
	if = {
		limit = { check_variable = { lok_olc_theoretical > 0 } }''')
rep('''	set_temp_variable = { t_ai_rate = lok_olc_theoretical }
	clamp_temp_variable = { var = t_ai_rate max = lok_olc_throughput_max }
''', '''	set_temp_variable = { t_ai_rate = lok_olc_theoretical }
''')
assert 'throughput' not in s and 'month' not in s.lower(), [l for l in s.split('\n') if 'throughput' in l or 'month' in l.lower()]
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('patched')
