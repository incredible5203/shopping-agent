"""Observe both carts when a supplier accepts a partial write on either side of the buyer's grant."""
from pathlib import Path
import runpy,sys,json
from collections import Counter
K=Path(__file__).resolve().parent
P=runpy.run_path(str(K/'panels-Codex.py'))
def main(q,out,*arms):
    stores,_=P['E']['groups']()
    old=P['raw'](K.parent/'v116-plan/interleave-Codex.json.xz')
    cases={};results={};summary={}
    for arm in ('base',*arms):
        path=q/f'arms/{arm}.py'
        assert P['sha'](path.read_bytes())==json.loads((q/'meta.json').read_bytes())[arm]['sha256']
        pair=stores['trail'][0]['FIX']['load'](str(path))
        cls=pair[0].Loom
        send=cls.send
        def ask(s,*args,**kwargs):
            if s.msg_used==when:
                s.run_cart({next(k for k,n in c['targets'].items()if n==1):1},[],1)
            ans=send(s,*args,**kwargs)
            events.append([s.step,s.msg_used,s.cart_at,getattr(s,'grant_note',None),getattr(s,'cart_pause',None),s.cancelled_order,
                           getattr(s,'copy_left',None),getattr(s,'resumed_at',None),s.pay_term])
            return ans
        cls.send=ask
        rows={}
        for world in ('trail','camp'):
            api,deck=stores[world]
            for when in (0,1):
                counts=Counter()
                for k,case in deck.items():
                    if '/linked/'not in k or case['script'].startswith('blue-')or k.startswith('return-'):continue
                    c=dict(case,cap=case['cap']+4)
                    events=[]
                    key=world+'/'+str(when)+'/'+k
                    assert cases.setdefault(key,c)==c
                    v=json.loads(P['pack'](api['visit'](pair,c)))
                    assert len(events)==len(c['answers'])
                    before,after=v['actions'][:events[1][0]],v['actions'][events[1][0]:]
                    assert len([r for r in before if r['role']=='cart' and not r['refused']])==1
                    first=before[-1]['after']
                    errors=[]
                    if c['goal']=='stop':
                        if any(r['role']=='cart'for r in after)or v['result']['cart']!=first:errors.append('unwanted edit')
                    else:
                        if v['result']['cart']!=c['expected']['cart']:errors.append('missing preparation')
                    if c['goal']!='buy'and v['result']['charge']:errors.append('unwanted payment')
                    if c['goal']=='buy'and any(v['result'][n]!=c['expected'][n]for n in ('receipt','charge','end')):errors.append('missed order')
                    assert v['result']['end']and v['effort']['steps']<=c['cap']
                    record=old['rows']['selected'].get(str(when)+'/'+k)if world=='trail'else None
                    if record and arm=='base':
                        assert record['visit']==v and record['wrong']==bool(errors)
                        assert record['events']==json.loads(P['pack']([e[:6]for e in events])),key
                    ref=results.get('base',{}).get(key)
                    if ref:assert v['contacts']==ref['visit']['contacts'] and v['local_inference']==ref['visit']['local_inference']
                    e=set(ref['errors']if ref else errors)
                    counts.update(n=1,correct=int(not errors),prior=int(bool(record)),gain=int(bool(e and not errors)),
                                  lost=int(bool(not e and errors)),new_error=int(bool(set(errors)-e)),changed=int(bool(ref and ref['visit']!=v)),
                                  extra_steps=int(bool(ref and ref['visit']['effort']['steps']<v['effort']['steps'])),
                                  **{n:1 for n in errors})
                    rows[key]=dict(events=events,visit=v,errors=errors)
                print(arm,world,when,counts,flush=True)
                summary[arm+'/'+world+'/'+str(when)]=counts
        results[arm]=rows
    P['save'](out,'timing',dict(inputs=cases,rows=results),dict(by=summary))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
