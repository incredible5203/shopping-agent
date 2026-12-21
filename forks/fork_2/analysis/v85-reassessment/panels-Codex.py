"""Reconcile each dispatch, including failed cases, with the archived payment selection."""
from pathlib import Path
import runpy, sys, json

J=Path(__file__).parent
P=J.parent/'v85-plan'
g=runpy.run_path(str(P/'verify-Codex.py'))
read, unpack, m=g['read'],g['unpack'],g['M']

def validate(q,arm):
    expected=unpack(P/'outcomes-Codex.json.xz')
    prior=read(P/'audit-Codex.json')
    partial=g['P']['collect'](q,arm)[1]
    result={}
    for n,r in expected.items():
        ref=r['v84']
        correct=ref|r['priced']
        if n.startswith(('aquatics-','journals-','tins-')):
            panel,style=n.split('-')
            rows=read(q/f'{panel}-{arm}.json')[style]
        elif n in partial:rows=partial[n]
        else:rows=read(q/f'{n}-{arm}.json')
        assert rows==correct,(n,[k for k in correct if k not in rows or rows[k]!=correct[k]][:3])
        if n in ('syntax','language'):
            result[n]=dict(records=len(correct),different=0)
            continue
        def count(rows):return sum(not t['errors'] for t in rows.values())
        gains=sum(bool(ref[k]['errors']) and not r['errors'] for k,r in rows.items())
        losses=sum(not ref[k]['errors'] and bool(r['errors']) for k,r in rows.items())
        assert not losses
        result[n]=dict(records=len(correct),v84=count(ref),selected=count(rows),gains=gains,losses=losses,
                       different_from_priced=0)
    assert len(result)==51 and len(m['primary']())==20
    primary=g['primary'](expected,'priced')
    assert primary==prior['primary']['priced']
    paths=unpack(P/'paths-Codex.json.xz')
    traces=read(q/f'trace-{arm}.json')
    assert traces==paths['trace']['priced'] and len(traces)==27
    assert {n:read(q/f'{n}-{arm}.json')for n in ('stages','evidence')}==paths['controls']['priced']
    print('All outcome groups and decision traces agree.',flush=True)
    assert m['bind'](m['V']['controls'],selected=arm)(q)==prior['controls']
    mixed=unpack(J.parent/'v83-plan/products-Codex.json.xz')
    assert m['D']['D']['A']['index'](read(q/f'pack-{arm}.json'))==mixed['v82']['rows']
    assert read(q/f'stress-{arm}.json')==mixed['stress']
    t=runpy.run_path(str(P/'opening-Codex.py'))
    minimal=t['B']['scopes'](t['L'](str(q/f'arms/{arm}.py')))
    assert json.loads(json.dumps(minimal))==prior['minimal_requests']['v84']
    print('Controls, mixed products, stress, minimal requests agree.',flush=True)
    report=dict(arm=arm,groups=result,primary=primary,paths=len(traces),minimal=len(minimal),
                mixed=len(mixed['v82']['rows']),stress=len(mixed['stress']),primary_groups=list(m['primary']()))
    (q/'panels.json').write_text(json.dumps(report,sort_keys=True,indent=1)+'\n')

if __name__=='__main__':
    assert __debug__
    validate(Path(sys.argv[1]),sys.argv[2])
