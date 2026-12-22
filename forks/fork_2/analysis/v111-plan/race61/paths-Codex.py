"""Focus the frozen v110 cross-reference on state shared with interpretation and dispatch."""
import csv, json, sys, ast
from pathlib import Path
N=Path(__file__).resolve().parent
D=N.parent
out=Path(sys.argv[1])
tracks={
'request':'read_request ask_brief brief_prompt reread_brief checked_brief brief_conflicts budget_fields read_items items_of_brief written_quantity merge_twins promote_wishes bind_fits unmix needs_now request_scope read_budget read_limits read_process _items _count',
'shape':'_restore _restore_field _pairs_block _flat_block _g _facts _scalar _w _p _same_property _names absorb ident records_in key_table table_of twins category_key owner_of closest_item entry_item fact_keys prop_pairs',
'discovery':'judge_store mode_verdict read_shape observe note_facts fill_facts evidence ask_shape shelf_order rows_by_weight lane_keys plan_lanes lanes_in_order ask_for_plan next_ask ask_text fit_ask ask_next settle finish_ask interview late_question count_ask lists_off ready_to_ask msgs_free send message_args told_about samples',
'answers':'note_reply spoken hear quiet_reply known_words check_heard _ground_parts _need_grounded grounded_needs hear_again second_look take_heard take_changes gate offer_choices',
'links':'add_ref source_of state_mark negated_ref forbidden_values ask_trail trail_text link_query link_fit record_words unit_sizes unit_up ask_plan note_match note_denies amount_word facts_view next_pointer _amount_texts _y _same_amount _prefix_apart _limits _near_within',
'fit':'value_stated near_need near_states _x _bare_value _need_parts need_stated need_holds excluded_held bound_key states_needs review_facts review_requirement review_verdict review_stamp review_objective review_price line_items stated_fit',
'actions':'act opening_block run_cart cart_calls cart_sets note_cart approval_context approval_hold purchase_hold finish check_payment_scope checkout_observed checkout_refused check_swaps swap_checkout payment_allowed agent_main'}
def read(name):
    with open(D/(name+'-Codex.tsv'))as f:return list(csv.DictReader(f,delimiter='\t'))
def dump(name,rows):
    with (out/(name+'-Codex.tsv')).open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t',lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
a=read('functions'); b=read('state')
refs={}
for group,words in tracks.items():
    for key in words.split():
        for o in a:
            if o['scope'].split('.')[-1]==key and '<locals>'not in o['scope']:refs[o['scope']]=group
body=(N.parents[2]/'agent_v110.py').read_text()
tree=ast.parse(body)
names={node.name:node for node in tree.body if isinstance(node,ast.FunctionDef)}
for node in tree.body:
    if isinstance(node,ast.ClassDef):
        names.update({node.name+'.'+y.name:y for y in node.body if isinstance(y,ast.FunctionDef)})
rows=[]
for r in a:
    k=r['scope']
    if k not in refs:continue
    node=names[k]
    assert int(r['lines'].split('-')[0])<=node.lineno<=node.end_lineno==int(r['lines'].split('-')[1])
    rows.append(dict(group=refs[k],site=k,lines=r['lines'],args=r['parameters'],locals=r['assigned'],writes=r['writes'],reads=r['reads'],
                     other_objects=r['other_attributes_by_root'],incoming=r['callers_or_references'],outgoing=r['callees_or_references']))
dump('paths',rows)
keys=set('name shelf qty musts told dropped free pick budget brief request roles schemas items refs ref_values observed_attrs full rows rows_rev key_memo id_key price_key stock_key adopted owners_seen key_spread key_read store_mode mode_probes seen_order units unit_cache word_cache limits ask_mode wide_ok plan_order lane_used lane_rank lane_spent lane_found said_as quiet_lists follow_up list_free msg_limit msg_used reserve gate_msgs held process version cart_at mandate price_hold pay_term review_updates cart_lines pending_write checkout_permission checkout_blocked approval_due delivery_turn copy_left bindings'.split())
states=[{k:r[k]for k in ('key','writers','readers','functions_writing','functions_reading','source_sites')}for r in b if r['key'].split('.')[-1]in keys]
dump('shared',states)
print('Mapped',len(rows),'functions and',len(states),'fields across',len(tree.body),'module statements')
