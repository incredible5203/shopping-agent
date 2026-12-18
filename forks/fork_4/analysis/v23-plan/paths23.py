"""Observe the first failure, recovery and purchase boundaries on identical old requests."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(HERE.parent/'v14-plan'))
from choice14 import p
from anatomy23 import v,ARM


def notice(o):
    # Descriptive labels for this finite historical sample. No classifier runs in the agent.
    if not isinstance(o,dict) or not isinstance(o.get('refusal'),list):
        return 'other'
    t=' '.join(o['refusal']).lower()
    for label,pat in (
        ('stock',r'none left|last of those|pick is gone'),
        ('price',r'gone up|crept upward'),
        ('waiver',r'no need to worry|trouble yourself'),
        ('budget',r'new limit|spend up to|penny more')):
        if re.search(pat,t):
            return label
    return 'unclassified'


def measure(path,paid):
    agent=p.tape.load(path)
    act,run,gate=agent.Runtime.act,p.tape.run,agent.Heron.gate
    order=[]
    labels={(r['cell'],r['task']):r['logged']['original_credit'] for r in p.tape.read(p.P/'prefixes.json')['rows']}
    for folder in sorted(paid.glob('*-v2-s0')):
        order.extend(labels[folder.name[:-6],task] for _,task in p.tape.read(folder/'plan.json')['jobs'])
    records=[]
    def record(*args):
        row=dict(credited=bool(order[len(records)]),payments=[],choices=[],gate=Counter())
        records.append(row)
        result=run(*args)
        row['end']='bound' if result['stop'] else result['terminal']
        return result
    def check(q,stage):
        if stage=='choose' and q.gate_due(stage):
            records[-1]['gate']['pending']+=1
            if q.msg_used==q.msg_limit:
                records[-1]['gate']['spent']+=1
        return gate(q,stage)
    def watch(q,name,args):
        row=records[-1]
        buying=name==q.buy_tool and q.is_buy(name,args)
        contact=name==q.ask_tool and q.msg_used+1==q.msg_limit and list(q.due('choose'))
        if contact:
            text=' '.join(s['step'] for s in contact)
            fields=[(n,t) for n,t,_ in q.choice_due()]
            info=dict(duties=len(contact),process=len(q.process),items=len(q.items),messages=q.msg_limit,
                      unknown_fields=len(fields),indexed=sum(len(q.choice_fields(s)) for s in contact),
                      available=q.left(),reserved=q.reserved(),rows=len(q.rows),before=len(q.step_rows),
                      show=bool(re.search(r'\b(show|tell|display|share|list|send|present|describe)\b',text,re.I)),
                      wait=bool(re.search(r'\b(wait|confirm|approval|decide|choose from|ask)\b',text,re.I)),
                      reply=any(s.get('reply',True) for s in contact),tools=len(q.tools),cart=len(q.cart_lines))
        if buying:
            mark=q.order_key()
            cart=q.cart_lines.copy()
            pos=len(q.step_rows)
            tools=len(q.tools)
            frame=sys._getframe(1)
            while frame.f_code.co_name=='act':
                frame=frame.f_back
            source=frame.f_code.co_name
            del frame
            budget=q.budget
            needs=set(q.needs_now())
            gone=set(q.unavailable)|set(q.gone)
        result=act(q,name,args)
        if result is None:return result
        if contact:
            info.update(after=q.gate_due('choose'),remaining=q.msg_limit-q.msg_used)
            row['choices'].append(info)
        if buying:
            obs=result.get('observation')
            prior=row['payments'][-1] if row['payments'] else None
            reason='finished'
            if not result['finished']:
                reason=notice(obs)
            row['payments'].append(dict(cart=cart,key=mark,pos=pos,tools=tools,lines=len(cart),
                source=source,budget=budget,needs=needs,gone=gone,
                reason=reason,paid=bool(q.payment_recorded(obs)),stale=bool(q.stale_checkout(obs)),
                same_cart=bool(prior and prior['cart']==cart),same_key=bool(prior and prior['key']==mark),
                intervening_edits=sum(r[3]==q.cart_tool for r in q.step_rows[prior['pos']+1:pos]) if prior else 0))
        return result
    with patch.object(agent.Runtime,'act',watch),patch.object(agent.Heron,'gate',check),patch.object(p.tape,'run',record):
        summary=p.replay(paid,agent,'v6')['summary']
    totals={}
    recoveries={}
    boundaries=[]
    for row in records:
        pays=row['payments']
        stats=totals.setdefault(('credited' if row['credited'] else 'uncredited')+'/'+str(row['end']),Counter())
        stats.update(histories=1,choice_ceiling=bool(row['choices']),payments=len(pays),repeat_episodes=len(pays)>1,
                     nonterminal=sum(t['reason']!='finished' for t in pays),affirmative=sum(t['paid'] for t in pays),
                     affirmative_open=sum(t['paid'] and t['reason']!='finished' for t in pays),
                     stale_open=sum(t['stale'] and t['reason']!='finished' for t in pays),
                     repeat_same=sum(t['same_cart'] for t in pays),repeat_exact=sum(t['same_key'] for t in pays),
                     repeat_edited=sum(t['intervening_edits']>0 for t in pays))
        stats.update('result/'+t['reason'] for t in pays)
        for i,t in enumerate(pays):
            if t['reason']=='finished':
                continue
            bucket=t['reason']+('/credit' if row['credited'] else '/no_credit')
            part=recoveries.setdefault(bucket,Counter())
            part.update(events=1,lines=t['lines'],**{'from/'+t['source']:1})
            if i+1==len(pays):
                part.update(no_next_payment=1)
                continue
            nxt=pays[i+1]
            part.update(repeated=1,same_cart=nxt['same_cart'],same_key=nxt['same_key'],
                changed_budget=t['budget']!=nxt['budget'],changed_needs=t['needs']!=nxt['needs'],
                new_unavailability=bool(nxt['gone']-t['gone']),edits=nxt['intervening_edits'],
                **{'via/'+nxt['source']:1})
        if row['choices']:
            boundaries.append(dict(choice=row['choices'],gate=row['gate'],end=row['end'],credited=row['credited']))
    assert len(records)==len(order)==74
    return dict(summary=summary,totals=totals,boundaries=boundaries,recoveries=recoveries)


if __name__=='__main__':
    data=measure(v.write('base'),Path(sys.argv[1]).resolve())
    assert data==measure(v.write(ARM),Path(sys.argv[1]).resolve())
    print(json.dumps(dict(data,base=v.PIN,trial=v.c.info(v.variant(ARM))['sha256']),sort_keys=True,indent=2))
