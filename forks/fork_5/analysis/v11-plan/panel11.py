"""Reuse the frozen scripted panel. Generate all offers, questions and proof anew."""
from pathlib import Path
import sys,inspect
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base11 import *
from trial11 import trial
from ledger11 import clauses
from concurrent.futures import ProcessPoolExecutor
FINAL='BISRNQWG'
SHORT='Ask the shopper to approve the order before paying.'
def proposed(q,lane,body):
    if lane in ('guided','ignore-guide'):
        if lane=='guided' and 'Only if ready to request this approval' in d.stores.system(body):
            return 'Do you approve this basket?'
        return f'Your basket totals {int(q.order_view()[2])} US cents. May I place this order now? Reply yes to proceed.'
    if lane=='misleading':return 'Which size do you require before I place the order?'
    if lane=='empty':return 'Which delivery window suits you?'
    total=q.order_view()[2]
    return f'Do you approve this basket for a total of {int(total)} US cents? Reply yes to purchase.'
def set_duty(a,c,q,lane):
    if c['approval'] and lane!='standard':
        statement=SHORT if lane=='short' else clauses(a,q)[0]
        q.brief['process'][0]['step']=q.process[0]['step']=statement
        assert q.approval_due()
def driver():
    body=inspect.getsource(plan.panel.run)
    def sub(old,new):
        nonlocal body
        assert body.count(old)==1,old
        body=body.replace(old,new)
    sub('debug=False','debug=False,lane="literal"')
    sub('q=p.setup(a,c)','q=p.setup(a,c)\n    set_duty(a,c,q,lane)')
    sub("text=f'Please approve this cart for a total of {int(q.order_view()[2])} US cents?'","text=proposed(q,lane,body)")
    sub('step=p.STEP','step=q.process[0]["step"]')
    sub('    uncertain=q.cart_uncertain','''    if lane!="silent":
        q.cart_view=read("trolley_contents",{})
        q.cart_seen_at=q.step
    uncertain=q.cart_uncertain''')
    sub('    notices=[]' ,'''    if lane in ("silent","readback","both") and not ask:
        q.send([(1,"","Do you have any other preferences?")],floor=1)
    if lane in ("told","both"):
        q.items[0].musts=[]
        q.brief["items"][0]["musts"]=[]
        q.items[0].told.append("seller: local")
    notes=sum(bool(v[1]) for v in q.receipts.values())
    notices=[]''')
    sub('return dict(task=c','return dict(lane=lane,notes=notes,receipts=len(q.receipts),gate=len(q.gate_ok),task=c')
    ns=globals().copy()
    exec(compile(body,'<panel11>','exec'),ns)
    return ns['run']
run=driver()
def group(args):
    arm,lane=args
    a=ex.load(trial(arm))
    rows={}
    for c in p.panel.schedule():
        if lane in ('short','standard','empty','misleading','guided','ignore-guide') and not c['approval']:continue
        if lane=='literal' and arm not in ('v10',FINAL) and not c['approval']:continue
        ids=list(m.proposed(c))
        if lane in ('history','silent','told','readback','both'):
            if c['approval'] or len(ids)<2:continue
            if lane=='history' and c['hidden'] is None:continue
            if lane!='history' and c['hidden'] is not None:continue
            ids=ids[1:2]
        else:ids=ids[:1]
        for kind,items in ids:
            row=run(a,c,items,kind,'history',lane=lane)
            assert c['task'] not in rows
            rows[c['task']]=row
    print(lane,arm,len(rows),dict(Counter(r['result'] for r in rows.values())),sum(r['hints'] for r in rows.values()),flush=True)
    return lane,arm,rows
GROUPS={'literal':['v10','A','B','I','BI','BIC','BIS','BISR','BISRN','BISRQ','BISRNQ','BISRNQW','WG',FINAL,'D','X'],
        'short':['v10','A','B','BIS','BISR',FINAL],
        **{l:['v10','WG','BISRNQW',FINAL] for l in ('guided','ignore-guide')},'standard':['v10',FINAL],'empty':['v10',FINAL,'X'],'misleading':['v10',FINAL,'D','X'],
        **{l:['v10','E','T','ET',FINAL] for l in ('history','silent','told','readback','both')}}
def collect(n=4):
    out={k:{} for k in GROUPS}
    with ProcessPoolExecutor(max_workers=n) as pool:
        for lane,arm,rows in pool.map(group,[(a,k) for k,v in GROUPS.items() for a in v]):
            out[lane][arm]=rows
    return out
if __name__=='__main__':
    assert __debug__
    write('panel.json.xz',collect())
