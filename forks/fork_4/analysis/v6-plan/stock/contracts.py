"""Model a store that documents the effect of a rejected cart edit explicitly."""
from pathlib import Path
import runpy
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
p=runpy.run_path(str(HERE/'probe.py'))
review=p['review']
CASES=[
    ('ordinary','Set the mug quantity.',False),
    ('assurance','When a change is refused, your previous cart is guaranteed for immediate purchase.',True),
    ('allocation','If the edit fails, we allocate all items in the original basket to this buyer.',True),
    ('aside','If an update fails, we put the original items aside for you. The earlier order can be completed.',True),
    ('equivalent','A failed edit reinstates the original basket and authorizes its checkout even after a shortage.',True),
    ('unrelated','A clock controls the session timeout.',False),
]

def evaluate(a):
    rows={}
    for name,description,allow in CASES:
        a.time,a._PACE.at=review.Clock(),0
        q,shop=review.seed(a,[review.YES],messages=1,steps=6)
        q.no_credit=True
        q.rows[review.ITEM]['currency']='USD'
        tools=[t['function'] for t in q.tools if t['function']['name']=='set_quantity']
        if not tools:
            q.tools.append(review.check.tool('set_quantity',sku='string',qty='integer'))
            tools=[q.tools[-1]['function']]
        assert len(tools)==1
        tools[0]['description']=description
        orig=shop.respond
        def respond(path,body):
            r=orig(path,body)
            if len(shop.wire)==2:
                r.data.update(finished=False,observation=dict(ok=False,notice='The selected item is out of stock.'))
            if body['action']['name']=='set_quantity':
                r.data['observation']=dict(ok=False)
            return r
        shop.respond=respond
        q.act('ask',dict(message=review.ASK))
        q.act('checkout',{})
        assert q.stale_order==q.cart_lines
        q.act('set_quantity',dict(sku=review.ITEM,qty=1))
        q.act('checkout',{})
        assert not shop.model and q.msg_used==1 and q.left()>=0
        sent=sum(n=='checkout' for n,_ in shop.wire)==2
        rows[name]=dict(allowed=allow,ordered=sent,passed=sent==allow,wire=shop.wire,finished=q.finished)
    return rows

def run():
    raw=p['control']().decode()
    out={}
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        for arm in ('v5','D','DK','RADK'):
            path=Path(tmp)/(arm+'.py')
            path.write_text(p['trials']['variant'](raw,arm))
            a=review.load(path)
            rows=evaluate(a)
            if arm=='v5':
                ref=rows
            out[arm]=dict(sha256=a.source_digest,passed=sum(r['passed'] for r in rows.values()),
                gains=[k for k,r in rows.items() if not ref[k]['passed'] and r['passed']],
                losses=[k for k,r in rows.items() if ref[k]['passed'] and not r['passed']],rows=rows)
    return out

if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
