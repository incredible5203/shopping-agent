"""Measure delivery metadata in the pinned local interface and historical prefixes."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy13 import ARM,v
import history8
sys.path.insert(0,str(v.HERE.parent/'v9-plan'))
import discriminate as d

PUBLIC='6b63d706dbac84f74a270eea485ab93b7ec85afc'


def contract():
    root=v.c.ROOT.parents[1]/'public/oro'
    records={}
    for file,checks in (
        ('subnet/validator/session_registry.py',('return {**response, "replayed": False}', 'return {**copy.deepcopy(cached[1]), "replayed": True}')),
        ('src/agent/proxy_client.py',('return PostResult(data=data, error=error)',)),
        ('docs/miner-guide.md',('Every call uses a step','"finished", "step", "replayed"',))):
        raw=subprocess.check_output(['git','-C',str(root),'show',PUBLIC+':'+file])
        assert all(c in raw.decode() for c in checks)
        records[file]=sha256(raw).hexdigest()
    return dict(revision=PUBLIC,files=records)


def recorded(path,paid):
    p=history8.p
    a=p.tape.load(path)
    act=a.Runtime.act
    posts=p.tape.Tape.post_verbose
    attempts=Counter()
    shapes=Counter()
    def post(proxy,route,body):
        result=posts(proxy,route,body)
        if route=='/environment/call' and isinstance(result.data,dict):
            keys=set(result.data)
            shape='single' if keys=={'observation','finished','step','replayed'} else 'other'
            shapes[shape+'/first' if result.data.get('replayed') is False else shape+'/unknown_or_repeated']+=1
        return result
    def track(q,name,args):
        order=name==q.buy_tool and q.is_buy(name,args)
        result=act(q,name,args)
        if order and result is not None:
            attempts.update(orders=1,canonical=set(result)=={'observation','step','finished','replayed'}
                            and result['replayed'] is False,nonterminal=not result['finished'],
                            four_tools=len(q.tools)==4,active_consent=bool(q.consent),
                            delivered=getattr(q,'delivered_at',None)==3,
                            ordinary=getattr(q,'retry_at',None) is not None,
                            receipt=getattr(q,'receipt_at',None) is not None)
        return result
    with patch.object(a.Runtime,'act',track),patch.object(p.tape.Tape,'post_verbose',post):
        result=p.replay(paid,a,'v6')
    return dict(attempts=attempts,shapes=shapes,summary=result['summary'])


def matrix(path):
    a=d.f.load(path)
    values=dict(settled=dict(payment_status='settled'),accepted=dict(paid=True,receipt='accepted'),
                ordered=dict(ok=True,charged=True,order_id='BK-830'),
                warning=dict(pending=True,status='Payment pending.',message='Do not exit.'),
                ambiguous=dict(ok=True,charged=1),conditional=dict(payment_status='captured',notice='Charge reversed. Retry.'),
                poll=d.OUTCOMES['poll'],invited=d.OUTCOMES['invited'],success=None)
    rows={}
    original=d.f.Shop.evaluate
    def wrapper(shop,*args):
        send=shop.respond
        def respond(route,body):
            reply=send(route,body)
            if route=='/environment/call':
                n=len(shop.steps)
                if flag!='absent':
                    value={'false':False,'true':True,'zero':0,'mixed':n==2,'extra':False}[flag]
                    reply.data['replayed']=value
                    if flag=='extra':reply.data['extra']='future'
            return reply
        with patch.object(shop,'respond',respond):
            return original(shop,*args)
    with patch.object(d.f.Shop,'evaluate',wrapper),patch.dict(d.OUTCOMES,values):
        for flag in ('absent','false','true','zero','mixed','extra'):
            for answer in ('standard','short','limited','hold'):
                for name in values:
                    r=d.entry(a,answer,name,limit=5)
                    rows[flag,answer,name]=r
    return rows


def run(paid):
    report=dict(interface=contract(),arms={})
    for arm in ('base',ARM,ARM+'T','wide'):
        if arm=='wide':
            path=v.LAB/'wide.py'
            path.write_text(runpy.run_path(str(v.HERE/'delivery13.py'))['apply'](v.variant(ARM),'wide'))
        else:
            path=v.write(arm)
        rows=matrix(path)
        if arm=='base':before=rows
        groups={}
        for (flag,answer,name),r in rows.items():
            b=before[flag,answer,name]
            new=[x['name'] for x in r['wire']]
            old=[x['name'] for x in b['wire']]
            strong=name in ('settled','accepted','ordered')
            groups.setdefault(flag,Counter()).update(n=1,requests=r['calls'],actions=len(new),finished=r['finished'],
                changed=r!=b,extra_calls=max(0,r['calls']-b['calls']),contacts_changed=r['wire'][:2]!=b['wire'][:2],
                first_payments='pay_now' in new,added_payments='pay_now' in new and 'pay_now' not in old,
                approved_repeats=strong and new.count('pay_now')>1,
                requested_lost=name in ('poll','invited') and old.count('pay_now')>new.count('pay_now'),
                first_prefix_change=r['wire'][:3]!=b['wire'][:3])
        record=dict(**v.c.info(path.read_text()),digest=d.digest(list(rows.values())),groups=groups)
        if arm in (ARM,ARM+'T'):
            record['historical']=recorded(path,paid)
        report['arms'][arm]=record
        print(arm,str(groups['false']),file=sys.stderr,flush=True)
    return report


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve()),sort_keys=True,indent=2))
