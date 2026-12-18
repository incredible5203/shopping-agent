"""Pin the current selection and index all affected methods and mutable state."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate14 as v
ARM='DKATVRHL'
PIN='7c24ce08f72cc7987f66f6e6f1fd25d51233b44658a041c6b98790b25e200654'


def graph(arm=ARM):
    import anatomy as original
    from unittest.mock import patch
    import ast
    previous=v.c.read(v.HERE.parent/'v13-plan/out/anatomy13.json')['after']
    fields=sorted(set(previous['fields']) | set('''paid_delivery uncounted_prefix delayed_order_step delivery_stop delivered_warning warning_at
        warning_key consent held held_units remaining cart_seen_at pending_lines stale_order denial denial_key denied_key
        terminal_at hold_exit decline_at retry_at msg_limit msg_used chosen delivered_at delivered_order'''.split()))
    methods=sorted(set(previous['methods']) | set('''permanent_stock_loss required_payment_exit charge_conflict
        reserved remaining_sends msgs_free send_allowed keep_messages due choose ask_next needs
        quote_matches cart_total simple_tools direct_order unit_question simple_view order_key stopped
        early_terms stale_checkout payment_recorded decline due check_duties
        maintain_stock sync_cart payment_warning'''.split()))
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
