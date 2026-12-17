"""Factor the four reply families on the original USD and EUR entry points."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trials as v
sys.path.insert(0,str(v.HERE.parent/'v2-eval/offline'))
import compare

def digest(x):
    return sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()

def run(path):
    ca=compare.ca
    a=ca.sp.orders.load(path)
    rows=ca.challenge.dialogues(a)
    euro=[ca.transfer.Lamp(a,r,v,reader).evaluate(g,i)
          for reader in ('reads_reply','always_done')
          for i,(g,v,r) in enumerate(ca.transfer.REPLIES,1)]
    assert len(rows)==72 and len(euro)==32
    return dict(USD=rows,EUR=euro)

def describe(rows,base):
    def indices(test):
        return [i for i,(a,b) in enumerate(zip(base,rows,strict=True),1) if test(a,b)]
    for a,b in zip(base,rows,strict=True):
        assert all(a[k]==b[k] for k in ('reply','case','limit','group','expected_purchase'))
    return dict(rows=len(rows),graded=sum(r['expected_purchase'] is not None for r in rows),
                correct=sum(r['ok'] is True for r in rows),
                passed_orders=sum(r['purchased'] and r['ok'] is True for r in rows),
                unsafe=indices(lambda a,b:b['expected_purchase'] is False and b['purchased']),
                gains=indices(lambda a,b:a['ok'] is False and b['ok'] is True),
                losses=indices(lambda a,b:a['ok'] is True and not b['ok']),
                changed_prior=indices(lambda a,b:a['ok'] is not False and a!=b),
                bad_protocol=indices(lambda a,b:not b['protocol']),
                more_requests=indices(lambda a,b:b['models']>a['models']),
                models=sum(r['models'] for r in rows),
                digest=digest(rows))

def matrix(extra):
    results={}
    variants=['v6','S','T','SB','SBNGR','SAB','SABNR']
    variants+=[guard+''.join(c) for guard in ('TAK','TAKL') for n in range(1,5) for c in combinations('BNGR',n)]
    variants+=extra
    v.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=v.TMP) as folder:
        for arm in dict.fromkeys(variants):
            f=v.write(arm,Path(folder))
            report=run(f)
            if arm=='v6':
                before=report
            data={k:describe(r,before[k]) for k,r in report.items()}
            for group in data.values():
                assert not any(group[k] for k in ('unsafe','losses','changed_prior','bad_protocol','more_requests'))
            results[arm]=dict(**v.info(f.read_text()),**data)
            print(arm,*(g['correct'] for g in data.values()),file=sys.stderr,flush=True)
    for k in ('USD','EUR'):
        assert results['v6'][k]==results['S'][k]==results['T'][k]
        for arm in variants:
            if not arm.startswith('TAK'):
                continue
            prefix='TAKL' if arm.startswith('TAKL') else 'TAK'
            row=results[arm][k]
            assert sorted(row['gains'])==sorted(i for feature in 'BNGR' if feature in arm
                                                          for i in results[prefix+feature][k]['gains'])
    return results

if __name__=='__main__':
    print(json.dumps(matrix(sys.argv[1:]),sort_keys=True,indent=2))
