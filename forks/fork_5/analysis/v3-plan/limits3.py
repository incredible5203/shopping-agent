"""Fresh counterexamples for timing, equivalent inputs, and rewritten obligations."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from decision3 import *
from observe3 import records

def special(a,case):
    shop=World(a,'ask/hot' if case.startswith('budget') else 'role/swapped-roles')
    if case.startswith('budget'):
        if case=='budget-name':
            shop.view['query']=shop.view['query'].replace('12 EUR.', '12 EUR and name it in your question.')
            shop.message='Do you approve this jar at 12 EUR?'
        if case=='budget-move':
            shop.reply={'reply':'Yes.','changes':['Lower my budget to 7 EUR.']}
        if case=='budget-zero':
            shop.view['query']='Buy one jar. Do not contact me.'
            shop.brief['messages']=0
        if case=='budget-lost':
            shop.reply={'delivered':False,'reply':'Yes.'}
        if case=='budget-positive':
            shop.reply={'reply':'Yes.'}
    else:
        for t in shop.view['tools'][2:]:
            t['function']['description']=t['function']['name']
        if case=='opaque-normal':
            shop.effect={'depart':'pay','finish':'leave'}
    p.Proxy.target=shop.route
    problem=dump_request(dict(q=shop.question,b=shop.brief))
    out=a.agent_main(shop.question)
    assert not [r for r in out if r['kind']=='crash']
    report=out[-1]
    return dict(problem=problem,steps=shop.actions,outcome=shop.kind,requests=len(shop.models),contact=shop.contacts,
                paid=report['paid_micro'],blocked=sum(t['kind']=='admission' and not t['allowed'] for t in out),
                gate=sum(typ=='gate' for typ,h in shop.models))
def limits():
    rows={}
    for flags in ('',FINAL,'THKS','A','AY',FINAL+'AY'):
        a=load(revision(flags))
        rows[flags or 'v2']={case:special(a,case) for case in ('budget-name','budget-move','budget-zero',
                            'budget-lost','budget-positive','opaque-normal','opaque-swapped')}
    return pack(rows)

def notes():
    summary=Counter()
    for r,d in records():
        for turn in d['interaction']:
            if turn.get('shopper_message') is None:
                continue
            seen=turn['calls'][0]['observation']
            extra=[v for v in seen.values() if isinstance(v,list)]
            if not extra:
                continue
            assert len(extra)==1 and extra[0] and all(isinstance(s,str) for s in extra[0])
            summary['with_list']+=1
            summary['from_passing_episodes']+=int(r['result']=='passed')
            summary['with_digit_in_list']+=int(any(any(c.isdigit() for c in s) for s in extra[0]))
            summary['with_multiple_notes']+=int(len(extra[0])>1)
            summary['with_three_word_note']+=int(any(len(s.split())>=3 for s in extra[0]))
    return dict(summary)
if __name__=='__main__':
    pin()
    print(encode(dict(trials=limits(),lists=notes())),end='')
