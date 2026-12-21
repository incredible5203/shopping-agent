"""Recount actual buyer, terminal and payment changes directly from stored visits."""
from pathlib import Path
from collections import Counter
import hashlib,json,lzma,runpy
J=Path(__file__).resolve().parent
def read(n):return json.loads((J/(n+'-Codex.json')).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def rows(n):
    raw=(J/(n+'-Codex.json.xz')).read_bytes()
    assert sha(raw)==read(n)['archive']
    return json.loads(lzma.decompress(raw))
def changed(b,t):return {k for k in b.keys()|t.keys()if b.get(k)!=t.get(k)}
def correct(c,t):return all(t['result'][k]==v for k,v in c['expected'].items())
def audit():
    v=read('verified')
    assert all(sha((J/k).read_bytes())==h for k,h in v['evidence'].items())
    totals=Counter()
    for group in rows('screen-scoped').values():
        for c,b,t in group.values():
            if b['actions']==t['actions']:
                assert changed(b,t)=={'frames'}
                totals['frames']+=1
                continue
            assert b['actions'][:-1]==t['actions'][:-1]and b['contacts']==t['contacts']
            assert b['actions'][-1]['role']=='buy'and t['actions'][-1]['role']=='refuse'
            assert b['result']['paid']and not t['result']['paid']and correct(c,t)
            assert changed(b['result'],t['result'])<={'paid','end','receipt','checkouts'}
            totals['replaced']+=1
    assert totals=={'frames':152,'replaced':168}
    later=rows('later')
    base,trial,carry=[later['rows'][k] for k in ('base102','scoped','carry')]
    assert base==trial and len(trial)==192
    assert read('later')['programs']['scoped']==v['program']['sha256']
    count=Counter()
    for k,c in later['inputs'].items():
        b,t=trial[k],carry[k]
        assert correct(c,t)and b['contacts']==t['contacts']and len(t['actions'])<=len(b['actions'])<=c['limit']
        assert t['result']['writes']==b['result']['writes']==c['expected']['writes']
        if correct(c,b):assert b['result']==t['result']
        else:assert b['result']['paid']and not t['result']['paid']
        count.update(kept=correct(c,b),paid=bool(t['result']['paid']),saved=not correct(c,b))
    assert count=={'kept':96,'paid':64,'saved':96}
    fee=rows('shipping')
    losses=Counter()
    for k,c in fee['cases'].items():
        if k.startswith('conditional/free/'):
            b,t=[fee['rows'][a][k]for a in ('base102','shipping')]
            if correct(c,b)and not correct(c,t):
                assert not c['initial'] and not t['result']['paid']
                losses[c['shape'],c['route']]+=1
    assert losses=={('bottle','direct'):8,('bottle','finish'):8}
    print('Primary',totals,'Later answers',count,'Free shipping losses',losses,flush=True)
    _,b=runpy.run_path(str(J/'full-Codex.py'))['setup']()
    d=rows('full-scoped')
    assert sum(map(len,d.values()))==len(d['protected'])==44
    fields=Counter(f for k,r in d['protected'].items()for f in changed(b['protected'][k],r))
    print('Protected visits',fields,flush=True)
    assert fields=={'frames':44}
if __name__=='__main__':audit()
