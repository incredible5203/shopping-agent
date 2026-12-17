"""Re-run the unchanged v31 recovery matrix against disposable v32 designs."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/'stock-Codex.py'))
L=HERE.parent/'v31-plan'
R=runpy.run_path(str(L/'recovery-check-Codex.py'))
PRIOR=json.loads((L/'recovery-check-Codex.json').read_text())


def arms():
    base=S['source']()
    stop=S['trial'](base)
    sparse=R['N']['trial']
    repair=R['T']['trial']
    codes=dict(base=base,stop=stop,hold=S['payment_only'](base),broad=S['broad'](base),
               sparse=sparse(base),stop_sparse=sparse(stop),any_size=R['N']['broad'](base),
               repair=repair(base),stop_repair=repair(stop))
    assert S['trial'](sparse(base))==codes['stop_sparse'] and S['trial'](repair(base))==codes['stop_repair']
    assert all(len(s.encode())<900000 for s in codes.values())
    return codes


def agents(work,codes):
    loaded={}
    for arm,body in codes.items():
        path=Path(work)/(arm+'.py')
        path.write_text(body)
        loaded[arm]=R['F']['load'](str(path))
    return loaded


def result(raw,codes):
    stats={}
    for arm in codes:
        stats[arm]=dict(orders=sum(bool(r[arm]['paid']) for r in raw),
           declined=sum(not r[arm]['paid'] for r in raw),
           changed=sum(r[arm]!=r['base'] for r in raw),
           gains=sum(not r['base']['paid'] and bool(r[arm]['paid']) and not r[arm]['faults'] for r in raw),
           lost=sum(bool(r['base']['paid']) and not r['base']['faults'] and (not r[arm]['paid'] or bool(r[arm]['faults'])) for r in raw),
           fixed=sum(bool(r['base']['faults']) and not r[arm]['faults'] for r in raw),
           unresolved=sum(bool(r[arm]['faults']) for r in raw),
           added=dict(Counter(f for r in raw for f in sorted(set(r[arm]['faults'])-set(r['base']['faults'])))),
           faults=dict(Counter(f for r in raw for f in r[arm]['faults'])),
           max_extra_steps=max(r['base']['left']-r[arm]['left'] for r in raw),
           max_extra_contacts=max(r[arm]['contacts']-r['base']['contacts'] for r in raw),
           max_calls=max(r[arm]['attempts'] for r in raw))
    # Keep one immutable record per distinct observation and all individual comparisons.
    records={}
    def ref(row):
        return records.setdefault(json.dumps(row,sort_keys=True),len(records))
    rows=[dict(case=r['case'],pick=r['pick'],route=r['route'],
               outcomes={k:ref(r[k]) for k in codes if k=='base' or r[k]!=r['base']}) for r in raw]
    return dict(pins={k:dict(bytes=len(s.encode()),sha256=sha256(s.encode()).hexdigest()) for k,s in codes.items()},
                stats=stats,rows=rows,records=[json.loads(s) for s in records])


def main():
    codes=arms()
    raw=[]
    with TemporaryDirectory() as work:
        loaded=agents(work,codes)
        for old in PRIOR['rows']:
            case,why,route=old['case'],old['pick'],old['route']
            row=json.loads(json.dumps({k:R['fresh'](agent,case,why,route) for k,agent in loaded.items()}))
            assert row['base']==old['outcomes']['base']
            assert row['repair']==(row['base'] if old['outcomes']['dptr']=='=' else old['outcomes']['dptr'])
            if case not in ('thin_frozen','stay'):assert row['base']==row['stop']
            else:assert not row['stop']['faults'] and not row['stop']['paid']
            raw.append(dict(case=case,pick=why,route=route,**row))
    report=result(raw,codes)
    stats=report['stats']
    assert len(raw)==164 and stats['base']['unresolved']==8
    assert stats['stop']['fixed']==4 and not stats['stop']['added'] and not stats['stop']['lost']
    assert stats['hold']['added']['edit'] and stats['any_size']['lost']
    assert stats['sparse']['added']['edit'] and stats['stop_repair']['added']['wrong size']
    return report


if __name__=='__main__':
    assert __debug__
    print(json.dumps(main(),indent=1))
