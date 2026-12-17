"""Re-run v1 controls on each planning source. Fail on any unaccounted deviation."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import compare_arms
BASE=HERE.parent/'v1-build'
LABELS=['v1','neutral','later','reference','plan','economy','with_cost']
SUITES=['orders','interview','basket','routes','interactions','independent/review',
        'independent/episodes','experiment_g','cost']


def run(source,suite):
    cmd=[sys.executable,'-IB',str(BASE/(suite+'.py')),str(source)]
    cmd+=dict(interview=['--require-duties'],basket=['--receipts']).get(suite,[])
    result=json.loads(subprocess.check_output(cmd))
    digest=result.pop('sha256',None) or result.pop('source_sha256')
    assert digest==sha256(source.read_bytes()).hexdigest()
    return result


def compare(rows,control,fields):
    assert len(rows)==len(control)
    changes=[]
    totals={k:0 for k in fields}
    for i,(r,b) in enumerate(zip(rows,control),1):
        assert r.keys()==b.keys()
        changed={k:[b[k],r[k]] for k in r if r[k]!=b[k]}
        if changed:
            assert set(changed)<=set(fields),(i,changed)
            assert all(x<=y for y,x in changed.values()),(i,changed)
            changes.append(dict(row=i,fields=changed))
        for k in fields:
            totals[k]+=r[k] or 0
    return dict(rows=len(rows),sums={k:round(v,8) for k,v in totals.items()},changed=changes)


def digest(x):
    return sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()


def audit(data,ref):
    exact={}
    for suite in SUITES:
        if suite in ['orders','independent/episodes','cost']:
            continue
        assert data[suite]==ref[suite],suite
        exact[suite]=digest(data[suite])
    assert data['orders']['controls']==ref['orders']['controls']
    assert all(data['orders']['controls'].values())
    orders=data['orders']['rows']
    assert all(r['ok'] and (r['group']=='seeded' or r['finished']) for r in orders)
    full=[r for r in orders if r['group']!='seeded']
    assert len(full)==60 and sum(r['positive'] for r in full)==18
    assert sum(r['corrected'] for r in full)==12
    costs=data['cost']['cases']
    assert all(costs[k]==v for k,v in ref['cost']['cases'].items() if k!='episodes')
    over=[r for r in costs['episodes'] if r['overrun']]
    assert len(over)==2 and all(not r['finished'] and not r['actions'] for r in over)
    assert sum(r['finished'] for r in costs['episodes'])==18
    return dict(identical=exact, order_controls=len(data['orders']['controls']),
                orders=compare(orders,ref['orders']['rows'],['model_requests','cost']),
                full_order_requests=sum(r['model_requests'] for r in full),
                missing_undone_error_requests=sum(r['model_requests'] for r in full if r['mode'] in ('missing','undone','error')),
                renamed=compare(data['independent/episodes']['rows'],ref['independent/episodes']['rows'],['model_requests']),
                costs=compare(costs['episodes'],ref['cost']['cases']['episodes'],['reported_us','guard_us','calls']))


if __name__=='__main__':
    out=dict(scope=['All nine private suites run without network or historical fee files.',
                    'Exact digest excludes the source hash. Changed row indices refer to the full input order of each suite.',
                    'Only decreases in model requests or mock charges are permitted. All recorded decisions must match.',
                    'Orders includes 13 seeded rows. Full order requests excludes these rows.'],arms={})
    ref=None
    for label in (['v1',*sys.argv[1:]] if len(sys.argv)>1 else LABELS):
        path=compare_arms.path_for(label)
        print(label,file=sys.stderr,flush=True)
        data={suite:run(path,suite) for suite in SUITES}
        ref=ref or data
        out['arms'][label]=dict(sha256=sha256(path.read_bytes()).hexdigest(),**audit(data,ref))
    print(json.dumps(out,indent=2))
