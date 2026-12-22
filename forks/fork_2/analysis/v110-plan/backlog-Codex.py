"""Separate legacy purchase errors by observed outcome and by exact buyer contract."""
from pathlib import Path
from collections import Counter
import runpy,sys,json,lzma
J=Path(__file__).resolve().parent
A=J.parent
V=runpy.run_path(str(A/'v107-plan/legacy-Codex.py'))
load,sha,read,M,pack=[V[k]for k in ('load','sha','read','M','pack')]
def evaluate():
    p=A/'v90-plan'
    v=A/'v109-build'
    old=read(v/'survival-Codex.json')
    base=load(v/'survival-Codex.json.xz')
    raw=load(p/'change-Codex.json.xz')
    diff=load(p/'change-wait-Codex.json.xz')
    prev=load(A/'v93-plan/survival-Codex.json.xz')
    results={}
    rows=['panel\tkey\tobserved_errors\tpaid\tend\tsteps\tmodels']
    for n,r in read(A/'v109-plan/products-Codex.json')['scale']['report']['panels'].items():
        if n=='pairs':
            b=load(A/'v88-plan/equivalence-Codex.json.xz')['terms88']|load(A/'v89-plan/pairs-Codex.json.xz')['joint89']|load(p/'other-Codex.json.xz')[n]|prev[n]
        else:b=raw['rows']['v89'][n]|diff[n]|prev[n]
        b.update(base[n])
        assert sha(pack(b))==old['panels'][n]['current']==r['observed']
        issues,combined=Counter(),Counter()
        for k,t in sorted(b.items()):
            e=sorted(set(t['errors']if n=='pairs'else M['R']['R']['errors'](raw['cases'][n][k],t)))
            if not e:continue
            issues.update(e)
            category=' + '.join(e)
            combined[category]+=1
            rows.append('\t'.join(map(str,(n,k,category,t['result']['charge'],t['result'].get('end'),t['effort'].get('steps'),t['effort'].get('models')))))
        assert len(b)==r['stats']['total'] and combined.total()==len(b)-r['stats']['correct']
        results[n]=dict(n=len(b),failed=combined.total(),counts=issues,combination=combined,observed=r['observed'])
    return results,'\n'.join(rows)+'\n'
if __name__=='__main__':
    data,rows=evaluate()
    f=J/'backlog-Codex.json'
    if '--capture'in sys.argv:
        f.write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
        f.with_suffix('.tsv').write_text(rows)
    assert read(f)==data and f.with_suffix('.tsv').read_text()==rows
    for n,r in data.items():print(n,r['counts'])
