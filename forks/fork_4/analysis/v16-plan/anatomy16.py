"""Pin the current selection and index all affected methods and mutable state."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate16 as v
ARM='PAVE'
PIN='e5b6af880504eab1e17ec9c720c599212505a4e26533e50516ba18d87414038e'


def graph(arm=ARM):
    import anatomy as original
    from unittest.mock import patch
    import ast
    previous=v.c.read(v.HERE.parent/'v15-plan/out/anatomy15.json')['after']
    fields=sorted(set(previous['fields']) | set('''budget cart_seen_at charged chosen consent decline_at delayed_order_step delivered_at delivered_order
        delivered_warning delivery_stop denial denial_key denied_key direct_edit duty_lines early_clock
        early_terms follow_up gate_stage gone held held_units hold_exit hr_rechecks id_key last_bad_gate
        last_message limit msg_limit msg_used note_named note_sold notes opened options paid_delivery
        pending_lines price_key proved proven read_calls receipt_at refused_at remaining retry_at rows
        shapes sold_lines stale_order step_rows stock_key supply_hold terminal_at unavailable
        uncounted_prefix unknown_terms version view warning_at warning_key'''.split()))
    methods=sorted(set(previous['methods']) | set('''after_cart ask_next ask_shape basket_effect basket_owners carry_out carry_plan cart_total change_needs
        charge_conflict check_duties check_swaps choice_due choice_fields choice_ready choose
        current_supply_reply current_warning decline direct_order direct_result display_row due
        early_terms find_sold fit_ask gate go grants hear hr_carry_after hr_carry_notes hr_hold_view
        hr_line_report hr_recheckout hr_snapshot hr_sold_swap hr_sound_cart hv_repick hv_repick_lines
        interview judge_total keep_messages know_prices last_page_first late_question left
        maintain_stock mark_gone message_evidence msgs_free needs note_read note_reply note_seen
        on_reply order_key page_number_args paging payment_recorded payment_warning permanent_stock_loss
        plain_store plan_lanes price_of priced_buyable proof quote_matches read_shape refuse_swap
        remaining_sends replacement_required replacements required_payment_exit reread_offers reserved
        same_listing search_catalog search_found send send_allowed shape_named simple_sale simple_tools
        simple_view sold_out stale_checkout stopped sync_cart take_heard take_note tally_order
        unit_question value_search verify_lines withdrawn'''.split()))
    graph={}
    before,after=v.base(),v.variant(arm)
    assert v.c.info(after)['sha256']==PIN
    for key,text in [('before',before),('after',after)]:
        with patch.multiple(original.indexer,FIELDS=fields,METHODS=methods):
            idx=original.indexer.index(text)
        idx['fields']={k:x for k,x in idx['fields'].items() if x}
        idx['methods']={k:x for k,x in idx['methods'].items() if x['definitions']}
        tree=ast.parse(text)
        classes={x.name:[ast.unparse(b) for b in x.bases] for x in tree.body if isinstance(x,ast.ClassDef)}
        graph[key]=dict(**v.c.info(text),classes=classes,methods=idx['methods'],fields=idx['fields'])
    old,new=map(original.members,(before,after))
    assert old.keys()<=new.keys()
    graph['changed']=sorted(k for k in old if old[k]!=new[k])
    graph['added']=sorted(new.keys()-old.keys())
    graph['unchanged']=len(old)-len(graph['changed'])
    graph['introduced_state']=sorted(graph['after']['fields'].keys()-graph['before']['fields'].keys())
    assert graph['before']['classes']==graph['after']['classes']
    return graph


if __name__=='__main__':
    import json
    print(json.dumps(graph(),sort_keys=True,default=sorted,indent=2))
