"""Count first lost contacts and payment preconditions on the same recorded prefixes."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy14 import ARM,v
from choice14 import p


def audit(arm,path):
    agent=p.tape.load(v.write(arm))
    labels={(r['cell'],r['task']):r['logged']['original_credit']
            for r in p.tape.read(p.P/'prefixes.json')['rows']}
    order=[labels[folder.name[:-6],task] for folder in sorted(path.glob('*-v2-s0'))
           for slot,task in p.tape.read(folder/'plan.json')['jobs']]
    assert len(order)==74
    original=p.tape.run
    send=agent.Runtime.act
    rows=[]
    payments=Counter()
    def start(*args):
        row=Counter()
        rows.append(row)
        result=original(*args)
        if row['exhausted']:
            row.update(credited=bool(order[len(rows)-1]),uncredited=not order[len(rows)-1],
                       exact=result['stop'] is None,bounded=result['stop'] is not None,
                     terminal_order=result['terminal']=='order',terminal_decline=result['terminal']=='decline')
        return result
    def track(q,name,args):
        row=rows[-1]
        is_contact=name==q.ask_tool and q.msg_used==q.msg_limit-1 and any(x['messages'] for x in q.due('choose'))
        is_order=name==q.buy_tool and q.is_buy(name,args)
        if is_contact:
            before=(q.msg_used,len(q.step_rows),q.reserved(),q.gate_stage)
            chain=[]
            f=sys._getframe(1)
            while f and len(chain)<12:
                if f.f_locals.get('self') is q:
                    chain.append(f.f_code.co_name)
                f=f.f_back
        if is_order:
            tools=len(q.tools)
            observed=dict(four_tools=tools==4,position_three=len(q.step_rows)==2,
                          single_allowance=q.msg_limit==1,current_consent=bool(q.consent and q.consent==q.order_key()),
                          edit_then_question=[r[3] for r in q.step_rows]==[q.cart_tool,q.ask_tool],
                          earlier_delivery=getattr(q,'delivered_at',None)==2)
        result=send(q,name,args)
        if is_contact and result is not None:
            row.update(exhausted=1,used_last=q.msg_used==q.msg_limit==before[0]+1,unreserved=before[2]==0,
                       outside_gate=not before[3],new_row=len(q.step_rows)==before[1]+1,
                       choose_due_after=bool(q.gate_due('choose')))
            row['chain/'+'/'.join(chain)]+=1
        if is_order and result is not None:
            payments.update(observed)
            payments['attempts']+=1
            payments['tools/'+str(tools)]+=1
        return result
    with patch.object(agent.Runtime,'act',track),patch.object(p.tape,'run',start):
        summary=p.replay(path,agent,'v6')['summary']
    assert len(rows)==74
    return dict(**v.c.info(v.variant(arm)),summary=summary,contacts=sum(rows,Counter()),payments=payments)


if __name__=='__main__':
    data={arm:audit(arm,Path(sys.argv[1]).resolve()) for arm in ('base',ARM)}
    print(json.dumps(data,sort_keys=True,indent=2))
