"""Count observed earlier decision boundaries on both v13 files without reusing mismatched replies."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import FILES, v
import history8


def measure(path,paid):
    p=history8.p
    a=p.tape.load(path)
    assert path.samefile(a.__file__)
    act, run, blocked, gate=a.Runtime.act,p.tape.run,a.Runtime.blocked,a.Heron.gate
    histories=[]
    def record(*args):
        histories.append(Counter())
        return run(*args)
    def denied(q,why):
        reasons={'order not verified','choice pending','required step pending','payment pending',
                 'choice incomplete or cancelled','message unavailable','closed','terminal mode'}
        histories[-1]['blocked_'+(why.replace(' ','_') if why in reasons else 'other')]+=1
        return blocked(q,why)
    def pending(q,stage):
        if stage=='choose':
            r=histories[-1]
            r['choose_gate']+=1
            r['choose_gate_spent']+=int(q.msg_used>=q.msg_limit)
            r['choose_gate_before_cart']+=int(not q.cart_lines)
        return gate(q,stage)
    def observe(q,tool,args):
        row=histories[-1]
        buying=tool==q.buy_tool and q.is_buy(tool,args)
        first_after=row['unfinished_payments'] and 'follow_after_payment' not in row
        role=next((k for k in ('ask','cart','search','open','offer','compare','cart_view','buy','refuse')
                   if q.roles.get(k)==tool),'other')
        if role=='ask':
            row['messages_attempted']+=1
            row['choice_stage_attempts']+=int(q.gate_stage=='choose')
            row['last_message_attempts']+=int(q.msg_limit==q.msg_used+1)
        result=act(q,tool,args)
        if result is None:
            return result
        row['sent_'+role]+=1
        if first_after and 'follow_after_payment' not in row:
            row['follow_after_payment']=1
            row['next_'+role]=1
        if buying:
            row['payments']+=1
            row['unfinished_payments']+=int(not result['finished'])
            row['four_tools']+=int(len(q.tools)==4)
            row['replayed_false']+=int(result.get('replayed') is False)
            row['one_line']+=int(len(q.cart_lines)==1)
            row['payment_after_edit_ask']+=int([x[3] for x in q.step_rows[:-1]]==[q.cart_tool,q.ask_tool])
        for attr in ('receipt_at','delivered_order','order_budget_spent','reversal_at','decline_at','hold_exit'):
            if getattr(q,attr,None):
                row['observed_'+attr]=1
        return result
    with patch.object(a.Runtime,'act',observe),patch.object(p.tape,'run',record), \
         patch.object(a.Runtime,'blocked',denied),patch.object(a.Heron,'gate',pending):
        summary=p.replay(paid,a,'v6')['summary']
    prefixes={(r['cell'],r['task']):r for r in p.tape.read(p.P/'prefixes.json')['rows']}
    keys=[(d.name[:-6],task) for d in sorted(paid.glob('*-v2-s0'))
          for _,task in p.tape.read(d/'plan.json')['jobs']]
    assert len(keys)==len(prefixes)==len(histories)==74 and len(set(keys))==74
    totals=defaultdict(Counter)
    related=defaultdict(Counter)
    for k,row in zip(keys,histories,strict=True):
        base=prefixes[k]
        outcome=base['trial']
        group=('boundary' if outcome['stop'] or not outcome['terminal'] else
               ('credited_' if base['logged']['original_credit'] else 'uncredited_')+outcome['terminal'])
        for key in ('all',group):
            totals[key]['histories']+=1
            totals[key].update(row)
            related[key].update({name:1 for name,value in row.items() if value})
    return dict(summary=summary,totals=totals,affected=related,
                ordered_sha256=sha256(json.dumps(histories,sort_keys=True).encode()).hexdigest())


if __name__=='__main__':
    path=FILES[sys.argv[1]]
    before=builder.actual(path)
    result=measure(path,Path(sys.argv[2]).resolve())
    assert result['summary']==v.c.read(v.HERE/'out/history-CNQELVMU.json')['summary']
    assert builder.actual(path)==before
    print(json.dumps(result,sort_keys=True,indent=2))
