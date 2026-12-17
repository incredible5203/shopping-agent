"""Probe anonymous shortages without choosing a product or replaying beyond a changed request."""
from pathlib import Path
import json
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy12 import ARM, v
previous=v.HERE.parent/'v11-plan'
sys.path.insert(0,str(previous))
inventory=runpy.run_path(str(previous/'inventory.py'))
stock=runpy.run_path(str(previous/'inventory11.py'))
d=inventory['d']
tape=inventory['tape']


def trial(mode):
    if mode in ('base',ARM):
        return v.write(mode)
    text=stock['apply'](v.base(),'G')
    once=stock['once']
    if mode=='narrow':
        # Drop the unconditional carry for every recognized stock refusal.
        text=once(text,'            self.supply_hold=self.stale_order\n','')
        start=text.index('        and any(re.search(',text.index('    if (len(ids)>1 and self.note_sold'))
        end=text.index('      self.supply_hold=self.cart_lines.copy()',start)
        text=once(text,text[start:end],r"""        and 'terms' not in self.view and len(self.sold_lines)==1
        and any(re.search(r'\b(?:need (?:a new one|a replacement)|(?:pick|select|choose) a replacement)[.!]?$',s,re.I) for s in self.sold_lines)):
""")
    else:
        assert mode=='broad'
    path=v.LAB/('supply-'+mode+'.py')
    path.write_text(text)
    return path


def extra(a):
    rows={}
    # The same storefront message appears with opposite, explicit reread policies.
    for count in (1,2):
        for kind in ('delay','auto','tool','correction','held','negation'):
            msg='That selection is gone, so you need a new one.'
            if kind=='negation':msg='That selection is gone for others. You do not need a replacement.'
            q,s=d.setup(a,[(msg,d.SOLD)])
            q.roles['open']='detail'
            if kind=='tool':
                q.schemas['detail']['description']=inventory['restored']
            if kind=='auto':
                q.view['terms']=inventory['restored']
            if kind=='held':
                q.view['terms']=inventory['unchanged']
            for sku in q.cart_lines:
                s.view[sku]=dict(q.rows[sku])
            if kind=='correction':
                s.view[d.SKU]['notice']=inventory['withdrawal']
            d.attempt(q)
            assert q.note_sold and not q.note_named
            with patch.object(q,'reread_offers',lambda:''):
                q.find_sold()
            for _ in range(count):
                for sku in q.cart_lines:
                    reply=q.act('detail',dict(sku=sku))
                    q.observe('detail',reply['observation'])
            d.attempt(q)
            assert not s.invalid and q.left()>=0 and len(s.orders)<=1
            allow=kind not in ('delay','held')
            rows["new_"+kind+str(count)]=dict(allowed=allow,sent=bool(s.orders),correct=allow==bool(s.orders),
                finished=q.finished,calls=s.models,steps=len(s.actions),messages=q.msg_used)
    return rows


def run(paid):
    case,=[x for x in v.c.read(v.HERE.parent/'v3-plan/prefixes.json')['rows'] if x['logged']['stock_conflict']]
    folder=paid/(case['cell']+'-v2-s0')
    world=v.c.read(next((folder/'worlds').glob('*-'+case['task']+'.json')))
    receipts=[m for m in map(json.loads,(folder/'calls.jsonl').read_text().splitlines()) if m['episode'].endswith(':'+case['task'])]
    report={}
    for mode in ('base','broad','narrow',ARM):
        path=trial(mode)
        a=d.load(path)
        a.time=inventory['api']['old']['Clock']()
        rows={**inventory['measure'](a),**extra(a)}
        if mode=='base':
            baseline=rows
        assert len(rows)==22
        assert all((rows[k]['calls'],rows[k]['messages'])==(b['calls'],b['messages']) for k,b in baseline.items())
        report[mode]=dict(**v.c.info(path.read_text()),rows=rows,
            gains=[k for k,r in rows.items() if r['correct'] and not baseline[k]['correct']],
            losses=[k for k,r in rows.items() if not r['correct'] and baseline[k]['correct']],
            focus=inventory['focused'](path,world,receipts))
        print(mode, report[mode]['gains'],report[mode]['losses'],file=sys.stderr,flush=True)
    for k in ('focus','rows'):
        assert report['base'][k]==report[ARM][k]
    assert report['base']['focus']==v.c.read(previous/'out/inventory.json')['arms']['PAEDV']['focus']
    return report


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve()),sort_keys=True,indent=2))
