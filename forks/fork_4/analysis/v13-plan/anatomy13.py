"""Pin the current selection and index all affected methods and mutable state."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate13 as v
ARM='CNQELVM'
PIN='7a305c1dd897f5621e1387fb896671a2c67573cbea944353be242e06f6a2e8e5'


FINAL=ARM+'U'
FINAL_PIN='2e7b0c96d12328676388ab6bc72c0c2fb015023c2ac9832486c48d35f2d3af6e'


def graph(arm=FINAL):
    import anatomy as original
    from unittest.mock import patch
    import ast
    previous=v.c.read(v.HERE.parent/'v12-plan/out/dependencies.json')
    fields=sorted(set(previous['fields']) | set('''delivered_at delivered_order receipt_at order_budget_spent reversal_at reversal_key
        max_steps kept ahead count step grouped cost local_skips step_rows gate_stage duty_lines
        no_credit process cancelled last_message asks stop_key note_sold'''.split()))
    methods=sorted(set(previous['methods']) | set('''direct_reply prior_reply due permission
        can_refuse held_units price_of same_item states_needs reread_offers item_number
        verify_lines is_buy is_refuse gate_due keep_gap approval_due basket_key quote_matches
        find_sold note_seen absorb review read_request cart_total can_model think
        cart_mark item_counts basket_price item_number ask
        unit_question check_duties evidence_line choice_fields'''.split()))
    graph={}
    before,after=v.base(),v.variant(arm)
    assert v.c.info(after)['sha256']==(FINAL_PIN if arm==FINAL else PIN)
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
    assert graph['introduced_state']==(['delivered_at','delivered_order'] if arm==FINAL else [])+[
        'order_budget_spent','receipt_at','reversal_at','reversal_key']
    assert graph['before']['classes']==graph['after']['classes']
    assert graph['changed']==['CartGate.declared_risk','CartGate.message_evidence','CartGate.payment_warning',
                             'CartGate.simple_sale','Runtime.act','Runtime.left']
    assert graph['added']==['CartGate.direct_reply','CartGate.prior_reply']
    return graph


if __name__=='__main__':
    import json
    print(json.dumps(graph(),sort_keys=True,default=sorted,indent=2))
