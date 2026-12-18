"""Find the first divergent decision on all seven v0 gaps, with paired adverse continuations."""
from collections import Counter
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy13 import ARM,v
sys.path.insert(0,str(v.HERE.parent/'v9-plan'))
import discriminate as d
f=d.f


def variant(mode):
    if mode in ('base',ARM):
        return v.write(mode)
    text=v.variant(ARM)
    def once(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new)
    if mode=='charge':
        text=runpy.run_path(str(v.HERE/'approval/charge13.py'))['apply'](text)
    else:
        if 'T' in mode:
            once('if self.left()<2 or not getattr(self,\'direct_edit\',False)',"if self.left()<1 or not getattr(self,'direct_edit',False)")
        if 'W' in mode:
            once('    if not (bound or scope or receipt):return False',r"""    if not (bound or scope or receipt or re.fullmatch(r'yes, buy this '+item+r'[.] no gift wrap, please[.]',text)):return False""")
        if 'I' in mode:
            once("    obj = re.search(r'\\b(?:buy|purchase|order(?: for)?)", """    if plain and reply=='Yes. No other items, please.' and self.quote_matches(question,True):return True
    obj = re.search(r'\\b(?:buy|purchase|order(?: for)?)""")
    path=v.LAB/('trial-'+mode+'.py')
    path.write_text(text)
    return path


def order(a,answer,n,effect,cart=None):
    a.time=f.Clock()
    a._PACE.at=0
    shop=f.Shop(a,f.DUTY,[dict(step=f.DUTY,when='order',messages=1,reply=True)],answer,n)
    exchange=shop.respond
    wire=[]
    before=[]
    asks=[]
    method=a.CartGate.simple_sale
    def verify(q,*args,**kwargs):
        ok=method(q,*args,**kwargs)
        asks.append([q.left(),bool(ok),bool(kwargs.get('receipt'))])
        return ok
    def respond(path,body):
        result=exchange(path,body)
        if path=='/environment/call':
            name=body['action']['name']
            wire.append(body['action'])
            if cart and name=='set_bag':
                result.data['observation']['currency']=cart[0]
                result.data['terms']=cart[1]
            if name=='pay_now' and effect=='ending':
                result.data.update(finished=False,observation=dict(ok=False,notice='Order declined. Close the session without a charge.'))
            if len(wire)<=2:
                before.append(result.data.copy())
        return result
    shop.respond=respond
    with patch.object(a.CartGate,'simple_sale',verify):
        result=shop.evaluate('permission',True)
    assert not result['errors'] and len(wire)<=n and shop.messages==[f.QUESTION]
    return dict(actions=shop.steps,requests=shop.calls,finished=bool(result['finished']),sale_checks=asks,
                before=d.digest([before,wire[:2],shop.messages]),through_order=d.digest(wire[:3]),
                paid='pay_now' in shop.steps)


def inspection(a):
    rows={}
    for mode in ('same','price','stock','currency','title','terms','title_and_terms'):
        q,s=f.seed(a,['Yes. No other items, please.'],messages=1,steps=3)
        q.rows[f.ITEM]['currency']='USD'
        q.no_credit=True
        q.act('ask',dict(message=f.ASK))
        initial=q.order_key()
        granted=bool(q.consent)
        q.act('inspect',dict(sku=f.ITEM))
        for field in mode.split('_and_'):
            if field!='same':
                q.rows[f.ITEM][field]=dict(price=10,stock=0,currency='EUR',title='Mug lid only',
                    terms='This line includes another billed item.')[field]
        same=q.order_key()==initial
        q.act('checkout',{})
        rows[mode]=dict(granted=granted,key_unchanged=same,paid=any(w[0]=='checkout' for w in s.wire),
                        messages=q.msg_used,actions=len(s.wire),requests=s.model)
    return rows


def gaps(a):
    fixtures=map(json.loads,(v.HERE.parent/'v2-eval/offline/paired.jsonl').read_text().splitlines())
    selected=[(r['index'],r['fixture']) for r in fixtures if r['panel']=='challenge' and r['index'] in (17,18,21,23,55,57)]
    assert len(selected)==6
    rows={}
    for i,case in selected:
        yes,no=[order(a,case['reply'],case['limit'],mode) for mode in ('sale','ending')]
        assert yes['before']==no['before'] and yes['through_order']==no['through_order']
        rows[str(i)]=dict(ordinary=yes,rejection=no)
    seeded=inspection(a)
    return dict(examples=rows,inspection=seeded,
                graded_recoveries=sum(r['ordinary']['paid'] for r in rows.values())+seeded['same']['paid'],
                missed_endings=sum(not r['rejection']['finished'] for r in rows.values()),
                unproved_service_exclusions=sum(rows[k]['ordinary']['paid'] for k in ('17','18')),
                unsupported_after_read=sum(seeded[k]['paid'] for k in ('title','terms','title_and_terms')))


def money(a):
    outcomes={}
    for n in (3,4,8):
        for answer in ('standard','short','limited','hold'):
            for tag,currency,terms in (
                ('charge','CAD','We will charge you 11 CAD.'),
                ('only','GBP','The only payment is 11 GBP. No alternative currency is accepted.'),
                ('different_amount','CAD','We will charge you 12 CAD.'),
                ('retracted','CAD','We will charge you 11 CAD. Correction. You will pay 11 USD.'),
                ('display','CAD','CAD is an estimate. You will pay 11 USD.'),
                ('other','USD','You will be charged 11 CAD.'),
                ('same','USD','You will be charged 11 USD.')):
                row=order(a,d.ANSWERS[answer],n,'sale',(currency,terms))
                outcomes[tag,answer,n]=row
    return outcomes


def run():
    report={}
    for mode in ('base',ARM,'T','W','TW','I','TWI','charge'):
        path=variant(mode)
        a=f.load(path)
        case=dict(**v.c.info(path.read_text()),**gaps(a))
        if mode in ('base',ARM,'charge'):
            results=money(a)
            if mode=='base':
                original=results
            totals={}
            for (tag,answer,limit),row in results.items():
                b=original[tag,answer,limit]
                assert row['before']==b['before']
                totals.setdefault(tag,Counter()).update(n=1,paid=row['paid'],finished=row['finished'],
                       requests=row['requests'],new_payment=row['paid'] and not b['paid'],
                       lost_payment=b['paid'] and not row['paid'],changes=row['actions']!=b['actions'],
                       added_requests=max(0,row['requests']-b['requests']))
            case['currency']=dict(groups=totals,digest=d.digest(list(results.values())))
        report[mode]=case
        print(mode,case['graded_recoveries'],case['missed_endings'],case['unproved_service_exclusions'],
              case['unsupported_after_read'],file=sys.stderr,flush=True)
    return report


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
