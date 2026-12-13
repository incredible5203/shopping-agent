"""Stage classification of every fork-only departure of v14 (forks/fork_2/agent.py) from the source
(forks/fork_2/control/agent_v8.py), from out/inventory_v14.json and out/provenance.json."""
import json, collections, sys
OUT = '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/root/out/'
inv = json.load(open(OUT + 'inventory_v14.json'))
prov = json.load(open(OUT + 'provenance.json'))
S = {}
def put(stage, group, *names):
    for n in names: S[n] = (stage, group)
put('request reading', 'P-F/R-L1 per-item budget and pick; D4 brief checks', 'Request.ask_brief', 'Request.brief_conflicts', 'Request.brief_entries', 'Request.budget_fields', 'Request.checked_brief', 'Request.item_limits', 'Request.item_pick', 'Request.items_of_brief', 'Request.money_said', 'Request.money_sentences', 'Request.pick_text', 'Request.picks_differ', 'Request.read_budget', 'Request.reread_brief', 'Item.__init__', '_brief_limits', '_money', '_same_money', 'CONST BRIEF', 'CONST BRIEF_AMOUNT', 'CONST PICKS')
put('request reading', 'P-C items by identity', 'Request.merge_twins', 'Request.same_kind')
put('planning', 'PLAN rule / spread_text / shelf lead (P-G)', 'Interview.plan_lanes', 'Interview.spread_text', 'Interview.lanes_in_order', 'Interview.shelf_order', 'Interview.set_lanes', 'CatalogRows.table_of', 'CatalogRows._state', 'CONST PLAN', 'CONST SHELF_LEAD', 'CONST SHELF_MIN_READ', 'CONST SHELF_MAX_VALUES', 'CONST SHELF_DOMINANT', 'CONST SHELF_REPEAT', 'CONST SHELF_FLAG_READ')
put('planning', 'R-M1 plan routed to the light model', 'Interview.ask_for_plan')
put('interview/dialogue', 'lane bookkeeping (reorder_lane, next_ask)', 'Interview._state', 'Interview.next_ask', 'Interview.reorder_lane')
put('reply hearing', 'D5 grounded hearing', 'Interview.hear', 'Interview.grounded_needs', '_need_grounded', '_ground_alike', '_ground_forms', '_ground_held', '_ground_parts', '_plain_words', 'CONST GROUND_FREE', 'CONST GROUND_NUMBERS', 'CONST GROUND_TENS')
put('search/fill', 'P-A fill paths', 'CartFill.cart_stated_fits', 'CartFill.fill_empty_cart', 'CartFill.fill_short_cart', 'CartFill.first_affordable', 'CartFill.has_candidate', 'CartFill.ranked_fits', 'CartFill.unruled', 'SearchRank.near_gap', 'SearchRank.near_need')
put('search/fill', 'end-of-episode code pass', 'Loom.code_pass', 'Loom.end_episode')
put('choice/checkout checks', 'P-L targeted check; E/E\' check overrule', 'CartCheck.check_cart', 'CartCheck.check_overruled', 'CartCheck.check_prompt', 'CartCheck.needs_named', 'CartCheck.overrule_barred', 'CartCheck.short_record', 'CartCheck.verdict_listings', 'CartLines.cheaper_read', 'CartLines.others', 'CartLines.showing_order', 'CONST CHECK', 'CONST CHECK_OTHERS')
put('choice/checkout checks', 'ruled_out evidence (veto remnant) and plan holds', 'CartFill.ruled_out', 'CartFill.shelf_says', 'CartFill.shelf_states', 'CartFill.short_pairs', 'CartFill.twin_keys', 'CartFill.held_under_twin', 'CartFill.own_values', 'CartFill.plan_holds', 'CartFill.order_holds', 'Ending.ruled_lines', 'SearchRank.near_hold')
put('choice/checkout checks', 'P-B value matching (shared)', 'CartFit.bound_key', 'CartFit.bound_pairs', 'CartFit.excluded_held', 'CartFit.fact_keys', 'CartFit.need_holds', 'CartFit.need_stated', 'CartFit.prop_pairs', 'CartFit.states_needs', 'CartFit.states_value', '_near_holds', '_words_held', '_negated_in', '_word_alike', '_joined_in', '_ignored', '_bare_value', '_overlaps', '_need_parts', '_need_clauses', '_reach_bound', '_reach_state', 'CONST HELD_NOT', 'CONST NEED_BARS', 'CONST REACH', 'CONST FACET_WORDS')
put('choice/checkout checks', 'P-C coverage by item', 'CartFit.missing_items', 'CartFit.unheld_kinds')
put('choice/checkout checks', 'D1 pick_swap / D3 silent_hold (checkout actions)', 'Loom.buy_holds', 'Ending.pick_swap', 'Ending.silent_hold', 'Ending.silent_on', 'Ending.swap_line', 'Ending.others_cost', 'Ending.proven_candidates', 'Ending.line_items', 'Ending.line_proven', 'Ending.fit_proven')
put('ending/decline', 'P-A/D2 decline turned into a purchase', 'Loom.call_reply', 'Ending._state', 'Ending.cart_basket', 'Ending.cart_holding', 'Ending.finish', 'Ending.order_proven', 'Ending.proven_basket', 'Ending.proven_picks', 'Ending.rebuild_cart', 'Ending.sound_end', 'CartFill.cart_sound', 'SearchDepth.decline_hold', 'SearchDepth.fill_at_decline', 'CartFill.complete_cart', 'Ending.whole_cart', 'Ending.trim_surplus')
put('ending/decline', 'R2 late review proof filter', 'Ending.late_review', 'Ending.code_rules_out')
put('gates/process steps', 'choose gate, code approval question, R1 refusal memory, reserve', 'CartGate._state', 'CartGate.basket_sig', 'CartGate.cart_empty', 'CartGate.code_gate', 'CartGate.code_gate_text', 'CartGate.gate', 'CartGate.gate_due', 'CartGate.gate_prompt', 'CartGate.refusal_stands', 'CartGate.shelf_offer_text', 'CartLines.set_cart', 'SearchDepth.run_cart', 'Request.keep_messages', 'Request.read_process', 'CONST CONDITIONAL_STEP', 'CONST HOLD_REPLY', 'CONST SHOW_STEP', '_step_core', '_second_person')
put('cost/limits', 'Rule 3 ceiling $0.0377, pre-call check; P-E calls by basket; Rule 4 key refusals', '_Limits.set_times', 'Runtime.affordable_tokens', 'Runtime.call_guess', 'Runtime.failed_call', 'Runtime.fits', 'Runtime.heavy_guess', 'Runtime.heavy_plan_fits', 'Runtime.key_spent', 'Runtime.note_rates', 'Runtime.note_usage', 'Runtime.start_counts', 'Runtime.think', 'Loom._state', 'Loom.run', 'Loom.scale_calls', 'Loom.turns', 'Chains.trail_models', 'Ending.dear_review', 'Request.start_forbid', '_chars', 'CONST AFFORD_FLOOR', 'CONST AFFORD_SHARE', 'CONST CAP_SHARE', 'CONST GUESS_MARGIN', 'CONST HEAVY_CHAR', 'CONST IN_PRIOR', 'CONST OUT_PRIOR', 'CONST OUT_PRIOR_OTHER', 'CONST RUN_CAPS', 'CONST SOFT_SHARE', 'CONST SPEND_CEILING', 'CONST STEP_ROOM', 'CONST VALIDATOR_SHARE')
put('tool-schema handling', 'D8 nested schemas; JSON repair; category key', 'Runtime.read_tools', '_resolved', '_merged', '_branch', '_filled', '_shape', '_shape_inside', '_cart_refused', '_braced_obj', '_quoted_keys', 'CatalogRows.better_key', 'CatalogRows.category_key', '_shelf_named', 'CONST SHELF_KEY_HEADS', 'CONST SHELF_KEY_TAILS')
rows = [dict(r, name=r['func'], kind='function') for r in inv['funcs'] if r['status'] != 'same'] + \
       [dict(name='CONST ' + r['name'], status=r['status'], added=0, removed=0, fork_lines=0, kind='constant') for r in inv['consts']]
missing = [r['name'] for r in rows if r['name'] not in S]
print('unclassified:', missing)
stages = ['request reading', 'planning', 'interview/dialogue', 'reply hearing', 'search/fill', 'choice/checkout checks', 'ending/decline', 'gates/process steps', 'cost/limits', 'tool-schema handling']
T = collections.OrderedDict((s, collections.Counter()) for s in stages)
G = collections.defaultdict(collections.Counter)
for r in rows:
    st, grp = S[r['name']]
    p = prov.get(r['name'], {})
    since_v0 = p.get('v0') == '='; in_v8 = p.get('v8') in ('=', '~'); in_v0 = p.get('v0') in ('=', '~')
    c = T[st]
    key = r['kind'][0] + '_' + r['status']
    c[key] += 1
    c['lines_added'] += r['added']; c['lines_removed'] += r['removed']
    c['in_v0_and_v8'] += int(in_v0 and in_v8); c['identical_since_v0'] += int(since_v0)
    c['new_after_v8'] += int(not in_v0 and not in_v8)
    G[(st, grp)]['n'] += 1; G[(st, grp)]['lines'] += r['added'] + r['removed']; G[(st, grp)]['in_v0_and_v8'] += int(in_v0 and in_v8)
hdr = f"{'stage':24} {'f chg':>5} {'f add':>5} {'f rem':>5} {'c chg':>5} {'c add':>5} {'+lines':>6} {'-lines':>6} {'in v0&v8':>8} {'=since v0':>9} {'after v8':>8}"
print(hdr)
tot = collections.Counter()
for s, c in T.items():
    print(f"{s:24} {c['f_changed']:5} {c['f_added']:5} {c['f_removed']:5} {c['c_changed']:5} {c['c_added']:5} {c['lines_added']:6} {c['lines_removed']:6} {c['in_v0_and_v8']:8} {c['identical_since_v0']:9} {c['new_after_v8']:8}")
    tot.update(c)
print(f"{'TOTAL':24} {tot['f_changed']:5} {tot['f_added']:5} {tot['f_removed']:5} {tot['c_changed']:5} {tot['c_added']:5} {tot['lines_added']:6} {tot['lines_removed']:6} {tot['in_v0_and_v8']:8} {tot['identical_since_v0']:9} {tot['new_after_v8']:8}")
print('\nBy departure group (items, changed lines, items present in both v0 and v8):')
for (st, grp), c in G.items():
    print(f"  {st:24} | {grp:70} | {c['n']:3} items | {c['lines']:4} lines | {c['in_v0_and_v8']:3} in v0&v8")
json.dump({k: v for k, v in S.items()}, open(OUT + 'stage_map.json', 'w'), indent=0)
