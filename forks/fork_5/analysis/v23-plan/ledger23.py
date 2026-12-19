"""Compare decisions under time pressure and explain the observable alternatives."""
import sys,csv,io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial23 import *

def signature(v):
    return sha(encode({k:x for k,x in v.items() if k not in ('target','result','checkout')}).encode())

def timing(arm):
    before,first,after=(get(a,'deadline') for a in ('v22','PRFM',arm))
    assert before.keys()==first.keys()==after.keys() and len(after)==480
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('case limit change protocol lock term wanted v22 first proposed checkout_before checkout_after fees_before fees_after steps_before steps_after before_id proposed_id prevented_wrong_twins'.split())
    ids={k:(signature(before[k]),signature(after[k])) for k in before}
    twins={}
    for k,r in after.items():
        prev=before[k]
        assert prev['target']==r['target'] and prev['input']==r['input']
        assert r['paid']<=48855 and len(r['terminal'])<=1 and not r['fees']
        assert not (r['checkout']=='wrong' and prev['checkout']!='wrong'),k
        assert prev['result']!='held' or r['result']=='held'
        if k.startswith('three/'):assert r['steps']<=3
        if prev['result']=='correct' and r['result']!='correct':
            assert r['result']=='miss' and k.split('/')[3]!='both'
            twins[k]=[q for q in ids if ids[k]==ids[q] and q.split('/')[0]==k.split('/')[0] and q.split('/')[2:]==k.split('/')[2:] and before[q]['checkout']=='wrong' and after[q]['result']=='held']
            assert twins[k],k
        table.writerow([k,*k.split('/')[:5],r['target'],prev['result'],first[k]['result'],r['result'],prev['checkout'],
            r['checkout'],len(prev['fees']),len(r['fees']),prev['steps'],r['steps'],*ids[k],' '.join(twins.get(k,[]))])
    assert len(twins)==46
    def stats(x):
        return dict(n=len(x),policy=Counter(r['result'] for r in x.values()),checkout=Counter(r['checkout'] for r in x.values()),
                    steps=sum(r['steps'] for r in x.values()),contacts=sum(len(r['contacts']) for r in x.values()),
                    requests=sum(len(r['models']) for r in x.values()),fees=sum(len(r['fees']) for r in x.values()))
    review=dict(v22=stats(before),first=stats(first),proposed=stats(after),lost=len(twins),
                recovered=sum(before[k]['result']!='correct' and v['result']=='correct' for k,v in after.items()),
                prevented=sum(before[k]['checkout']=='wrong' and v['checkout']!='wrong' for k,v in after.items()),
                histories=len({ids[k][0] for k in twins}),adverse=len(set().union(*twins.values())))
    return buf.getvalue(),review

def methods(graph,arm):
    changed=get(arm,'compare')['changed']
    paths=get(arm,'paths23')
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('method v22_span v22_callers v22_calls v22_reads v22_writes v22_mutations observed_parents entrypoint_traces downstream_traces visits'.split())
    for name in changed:
        prev=graph['functions'].get(name,{})
        seen={k:p['events'][name] for k,p in paths.items() if name in p['events']}
        assert seen
        table.writerow([name,'-'.join(map(str,prev.get('lines',[]))) or 'added',
            *[' '.join(prev.get(field,[])) for field in ('callers','calls','read','write','mutate')],
            ' '.join(sorted(set().union(*(row['callers'] for row in seen.values())))),
            *[' '.join(k for k in sorted(seen) if paths[k]['entry']==mode) for mode in ('agent_main','fixture')],
            sum(row['calls'] for row in seen.values())])
    return buf.getvalue()
