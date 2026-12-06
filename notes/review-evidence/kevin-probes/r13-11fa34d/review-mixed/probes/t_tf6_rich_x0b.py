"""X0 rich world, planner opens only BL22B rows (title contains BL22B)."""
import sys, copy
exec(open('t_tf6_rich_x0.py').read().split("for trig in (True, False):")[0].replace("print('##### X0 (agent.py)')", ""))
hx0.run(W0('stockout'), 'new', ask_all=False, select=select_rich, patch_hook=rich_rules, label='X0 rich stockout trigger, opens BL22B rows only', view_filter=lambda p: 'BL22B' in p['title'])
hx0.run(W0('stockout'), 'new', ask_all=False, select=select_rich, patch_hook=rich_rules, coverage_claim=False, label='X0 same, no coverage claim', view_filter=lambda p: 'BL22B' in p['title'])
