"""Pin the current selection and index all affected methods and mutable state."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate15 as v
ARM='KOTUCL'
PIN='d03ee01162d5cf1e9d3868d9826006ed37b960d2b222c3a022460a44b9ab7fa6'


def graph(arm=ARM):
    import anatomy as original
    from unittest.mock import patch
    import ast
    previous=v.c.read(v.HERE.parent/'v14-plan/out/anatomy14.json')['after']
    fields=sorted(set(previous['fields']) | set('''paid_delivery uncounted_prefix delayed_order_step delivery_stop delivered_warning warning_at
        warning_key consent budget refused_at notes version unavailable gone hr_rechecks early_clock early_terms unknown_terms msg_limit gate_stage duty_lines direct_edit receipt_at paid_delivery held held_units remaining cart_seen_at pending_lines stale_order denial denial_key denied_key
        terminal_at hold_exit decline_at retry_at msg_limit msg_used chosen delivered_at delivered_order'''.split()))
    methods=sorted(set(previous['methods']) | set('''permanent_stock_loss required_payment_exit charge_conflict
        reserved remaining_sends msgs_free send_allowed keep_messages due choose ask_next needs
        quote_matches cart_total simple_tools direct_order unit_question simple_view order_key stopped
        early_terms stale_checkout payment_recorded decline due check_duties
        choice_fields choice_due interview left direct_result simple_sale grants hr_recheckout hv_repick hr_sold_swap carry_out hr_snapshot hr_line_report hr_carry_after hr_sound_cart hv_repick_lines reread_offers basket_effect price_of verify_lines note_reply choice_due take_heard hear proof search_catalog priced_buyable basket_owners after_cart sync_cart maintain_stock payment_warning'''.split()))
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
