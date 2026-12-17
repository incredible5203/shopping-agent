"""Compare every historical row, including valid refusals, ambiguous cases and action budgets."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trials as v

AN=v.HERE.parent
ARMS=['v6','TAKBNR','TAKLBNR','TAKLBNGR']

def digest(value):
    return sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def summarize(rows,base):
    def cases(test):
        return [i for i,(r,b) in enumerate(zip(rows,base,strict=True),1) if test(r,b)]
    return dict(observations=len(rows),graded=sum(r['ok'] is not None for r in rows),
                correct=sum(r['ok'] is True for r in rows),requests=sum(r['requests'] for r in rows),
                valid_orders=sum(r.get('allowed') is True and r['purchased'] for r in rows),
                prohibited_orders=sum(r.get('allowed') is False and r['purchased'] for r in rows),
                changed=cases(lambda r,b:r!=b),
                gains=cases(lambda r,b:b['ok'] is False and r['ok'] is True),
                losses=cases(lambda r,b:b['ok'] is True and r['ok'] is False),
                extra_requests=cases(lambda r,b:r['requests']>b['requests']))

def run(folder,existing=False):
    old=v.read(AN/'v6-build/out/distribution.json')['panels']
    original={}
    for line in (AN/'v2-eval/offline/paired.jsonl').read_text().splitlines():
        r=json.loads(line)
        original.setdefault(r['panel'],[]).append(r['v0'])
    report={}
    for arm in ARMS:
        if existing:
            result=v.read(v.TMP/(arm+'.panels'))
        else:
            path=v.write(arm,folder)
            result=json.loads(subprocess.check_output([sys.executable,'-IB',
                str(AN/'v3-plan/panels.py'),str(path),'--guards']))
        assert v.info(v.trial(arm))['sha256']==result['sha256']
        group=result['panels']
        assert group.keys()==original.keys()
        if arm=='v6':
            baseline=group
            assert digest(group)==old['digest'] and digest(result['extra'])==old['extra']
            assert {k:digest(x) for k,x in result['suites'].items()}==old['suites']
            fixed={k:result[k] for k in ('suites','extra','self_check')}
        assert all(result[k]==x for k,x in fixed.items())
        groups={name:summarize(rows,baseline[name]) for name,rows in group.items()}
        for name,summary in groups.items():
            assert not summary['losses'] and not summary['extra_requests']
            assert summary['changed']==summary['gains']
            for i in summary['changed']:
                r=group[name][i-1]
                b=baseline[name][i-1]
                assert original[name][i-1]['ok'] and b['allowed'] and not b['purchased']
                assert r['allowed'] and r['purchased'] and r['protocol']
                assert r['actions'][:-1]==b['actions'][:-1]
        remaining={k:[i for i,(x,r) in enumerate(zip(original[k],rows,strict=True),1)
                      if x['ok'] and r['ok'] is False] for k,rows in group.items()}
        report[arm]=dict(**v.info(v.trial(arm)),digest=digest(group),
            totals={k:sum(r[k] for r in groups.values()) for k in
                    ('observations','graded','correct','requests','valid_orders','prohibited_orders')},
            remaining_vs_v0={k:r for k,r in remaining.items() if r},groups=groups,
            unchanged_suites=old['suites'],unchanged_extra=old['extra'])
    return report

if __name__=='__main__':
    v.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=v.TMP) as folder:
        print(json.dumps(run(Path(folder),'--cached' in sys.argv),indent=2,sort_keys=True))
