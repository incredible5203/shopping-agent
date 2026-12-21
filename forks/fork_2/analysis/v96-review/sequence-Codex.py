"""Audit each actual write and checkout against grants that had already arrived."""
import runpy, sys, json
from pathlib import Path
from collections import Counter

A = Path(__file__).resolve().parent
G = runpy.run_path(str(A/'combined-Codex.py'))
D, read, sha = [G[k] for k in ('D','read','sha')]
def load(n):
    f = A/(n+'-Codex.json.xz')
    assert sha(f.read_bytes())==read(f.with_suffix(''))['archive']
    return D['unpack'](f)

def audit():
    history = load('histories')
    split = load('split')
    results = {}
    for group in ('early','staged'):
        deck = G['fresh'](group=='early')
        h = history[group]
        original = h['base96']
        current = original | h['window']
        pair = current | split[group]['pair']
        combined = original | h['combined']
        labels = dict(base96=original,window=current,pair=pair,combined=combined)
        stats = results[group] = {}
        for name,rows in labels.items():
            pos = stats[name] = Counter()
            assert rows.keys()==deck.keys()
            for k,c in deck.items():
                b,t = original[k],rows[k]
                x,y = G['errors'](c,b),G['errors'](c,t)
                w,p = G['timing'](c,t)
                u,v = G['timing'](c,b)
                final = not G['H']['faults'](c,t)
                false = final and bool(y)
                if false:assert w and not p
                edits = [i for i in t['actions'] if i['role']=='cart']
                assert [i['args'] for i in edits]==t['result']['writes']
                assert [i['args']['text'] for i in t['actions'] if i['role']=='ask']==c['prompts']
                if name=='pair':
                    assert w<=u and p<=v and not y-x and len(t['actions'])<=len(b['actions'])
                    assert len(t['local'])<=len(b['local']) and t['contacts']==b['contacts']
                    if group=='staged':
                        assert [i['args'] for i in edits]==b['result']['writes']
                        assert t['result']['paid']==b['result']['paid']
                pos.update(n=1,correct=int(not y),final_only=int(final),false_success=int(false),
                    masked_new=int(false and bool(G['H']['faults'](c,b))),gains=int(bool(x) and not y),
                    lost=int(bool(y) and not x),new_errors=int(bool(y-x)),forbidden_ops=w,edit_visits=int(bool(w)),
                    extra=int(len(t['actions'])>len(b['actions'])),unapproved=p,
                    added_edit=int(w>u),added_payment=int(p>v),miss=int(c['expected']['paid']>0 and not t['result']['paid']),
                    tracking=int('tracking' in y),valid=int(not y and bool(t['result']['paid'])))
            assert pos['correct']+pos['false_success']==pos['final_only']
        print(group,stats['pair'],flush=True)
    return results

if __name__=='__main__':
    results = audit()
    f = A/'sequence-Codex.json'
    if '--record' in sys.argv:
        f.write_text(json.dumps(results,indent=1,sort_keys=True)+'\n')
    assert read(f)==results
