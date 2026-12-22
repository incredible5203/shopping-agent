"""Explore the omission boundary on the full source of each proposal. Never modify the source or ask a model."""
from pathlib import Path
import runpy,re,sys,json
from collections import Counter
K=Path(__file__).resolve().parent
R=runpy.run_path(str(K.parent/'v117-plan/requests-Codex.py'))
M=R['M']
def probe(m):
    rows={}
    for name in ('jar','plate','tumbler'):
        start='Buy a '+name+' with finish: matte.'
        for k,r in [
            ('retract',start+' Actually I want gloss instead.'),('optional',start+' That finish is optional.'),
            ('cancel',start+' Cancel the order.'),('either',start+' Gloss works too.'),
            ('second',start+' Buy another one with finish: gloss.'),('negative',start+' Do not use matte.'),
            ('pair',start+' Match it to a second item.'),('quoted','Example: "'+start+'"'),
            ('pack','Buy three packs of '+name+'s with finish: matte.'),
            ('number','Buy three '+name+'s with finish: matte. Actually just one.'),
            ('typo','Buy three '+name+'s with finish: matte or gloss.'),('if','If available, buy three '+name+'s with finish: matte.')]:
            s=M['shop'](m,r)
            s.ask_brief=lambda:dict(items=[dict(name=name,shelf=name,musts=[],quantity=1)],roles={'buy':'finish'})
            s.read_request()
            assert s.request==r and not(s.step or s.calls or s.msg_used)
            rows[name+'/'+k]=dict(request=r,active=s.needs_now(),count=s.items[0].qty,mandate=s.mandate)
    return rows
def main(q,out):
    result={};sample={};stats={}
    for mode in ('observe','compact','attr','cut','scope','opening','scoped','goods','selected'):
        m=M['load'](q,'base' if mode=='observe'else mode)
        result[mode]=R['evaluate'](m)
        sample[mode]=probe(m)
        guard=sample['observe']
        changed=[k for k in guard if guard[k]!=sample[mode][k]]
        rows=result[mode]['rows']
        stats[mode]=dict(exact=sum(v['correct']for v in rows.values()),
            lost=sum(v['correct']and not rows[k]['correct']for k,v in result['observe']['rows'].items()),
            literal=sum(t['outcome']=='refuted/confirmed'for t in result[mode]['literal']),
            controls=len(guard),changed=changed)
        print(mode,stats[mode]['exact'],stats[mode]['literal'],len(changed))
    assert json.loads(json.dumps(result['observe']))==json.loads((K.parent/'v117-plan/final/requests-Codex.json').read_bytes())
    (out/'extraction-Codex.json').write_text(json.dumps(dict(stats=stats,controls=sample,
        delta={mode:{k:v for k,v in r['rows'].items()if v!=result['observe']['rows'][k]} for mode,r in result.items()},
        seller={mode:[j for j,v in enumerate(r['literal'])if v!=result['observe']['literal'][j]] for mode,r in result.items()}),
        indent=1,sort_keys=True)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
