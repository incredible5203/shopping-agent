"""Audit final actions, actual turn, merchant charge, and exact receipt separately from pass totals."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,hashlib
J=Path(__file__).resolve().parent
P=J.parent
def read(n):return json.loads((J/(n+'-Codex.json')).read_bytes())
def load(n):
    raw=(J/(n+'-Codex.json.xz')).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==read(n)['archive']
    return json.loads(lzma.decompress(raw))
def events(c,t):
    count=0
    writes=[]
    buys=[]
    for i,a in enumerate(t['actions'],1):
        if a['role']=='ask':count+=1
        if a['role']=='cart'and count not in c['allowed']:writes.append([i,count])
        if a['role']=='buy'and (not c['expected']['paid']or count<len(c['answers'])):buys.append([i,count])
    assert count==len(c['answers'])
    return writes,buys
def run():
    lines=['panel\tvisit\tallowed_after\tprohibited_write_calls\tv105_prohibited_buys\tprior_missed\tnew_paid\textra_attempts\tdelta_calls']
    totals={}
    for n in ('interrupt','limits'):
        d=load(n)
        if n=='interrupt':assert d['delta']['compact']==d['delta']['inscribed']
        totals[n]=Counter()
        for k,c in sorted(d['inputs'].items()):
            b=d['base'][k]
            old=d['delta']['inscribed'].get(k,b)
            r=d['delta']['scoped'].get(k,b)
            x=r['result']
            e=c['expected']
            base_edits,base_buys=events(c,b)
            edits,buys=events(c,r)
            assert all(i in base_edits for i in edits)and not buys,(n,k)
            assert x['paid']==e['paid']and x['receipt']==e['receipt']and x['checkouts']==e['checkouts']and x['end']==e['end'],(n,k)
            assert x['writes']==b['result']['writes']or x['writes']==e['writes']==[],(n,k)
            assert len(r['actions'])<=len(b['actions'])<=c['limit']and b['contacts']==r['contacts']
            assert r['effort']['requests']<=b['effort']['requests']
            if e['paid']:
                assert b['actions']==r['actions']and b['result']==r['result'],k
            missed=int(bool(e['paid']and not old['result']['paid']))
            attempts=len(r['attempts'])-len(b['attempts'])
            calls=len(r['actions'])-len(b['actions'])
            totals[n].update(visits=1,forbidden_edits=len(edits),edit_visits=int(bool(edits)),prior_missed=missed,
                prior_lost=int(bool(missed and not base_edits)),prevented=len(base_buys),paid=int(bool(x['paid'])),
                attempts=attempts,extra_calls=calls)
            lines.append('\t'.join(map(str,(n,k,c['allowed'],edits,base_buys,missed,x['paid'],attempts,calls))))
        s=read(n)['stats']['scoped']['all']
        assert not any(s[f]for f in ('new','lost','charges','increased_edits','increased_charges','contacts','extra','local','exhausted','unfinished'))
        assert s['forbidden_ops']==totals[n]['forbidden_edits']
        assert read(n)['stats']['base105']['all']['charges']==totals[n]['prevented']
    assert totals['interrupt']['prior_lost']==384 and totals['interrupt']['prior_missed']==768
    assert totals['interrupt']['paid']==1536 and totals['limits']['paid']==0
    return totals,'\n'.join(lines)+'\n'
if __name__=='__main__':
    totals,table=run()
    dst=J/'actions-Codex.tsv'
    if '--capture'in sys.argv:
        dst.write_text(table)
        (J/'actions-Codex.json').write_text(json.dumps(totals,sort_keys=True,indent=1)+'\n')
    assert table==dst.read_text()and totals==read('actions')
    print(totals)
