"""Run local controls and the recorded prefixes on one actual v4 file."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stages import CANDIDATE, HERE, PLAN, plan, read, digest
import joint

PREV = plan.PREV


def collect(path, paid, work):
    def invoke(task):
        label, script, *args = task
        with (work/(label+'.json')).open('wb') as stream:
            subprocess.run([sys.executable,'-IB',str(script),*map(str,args)], check=True, stdout=stream)

    tasks = [
        ('execution', HERE/'execution.py', path, paid),
        ('panels', PREV/'panels.py', path, '--guards'),
        ('cart', PREV/'cart/check_cart.py', paid, path),
        ('procedures', HERE/'correction/procedures.py', path),
        ('choice', PREV/'joint.py', 'choice', path),
        ('authority', HERE/'authority.py', path),
        ('stock', PLAN/'stock/probe.py', path),
        ('search', PLAN/'search/probe.py', path),
    ]
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(invoke, tasks))


def check(path, work):
    assert __debug__ and sha256(path.read_bytes()).hexdigest() == CANDIDATE
    expected = read(PLAN/'integrated.json')['comparison']['DJ']
    fixed = read(PLAN/'paired.json')
    target = fixed['arms']['DJ']
    static = joint.check_source(path.read_text())
    assert static == expected['builder']
    panels = read(work/'panels.json')
    assert panels['sha256'] == CANDIDATE
    assert panels['extra'] == fixed['reference_extras']
    assert panels['self_check'] == fixed['reference_suites']
    assert panels['panels'].keys() == target['panels'].keys()
    for k, v in panels['panels'].items():
        assert digest(v) == target['panels'][k]['digest'], k
    suites = {k:digest(v) for k,v in panels['suites'].items()}
    assert suites == target['suite_hashes']
    ledger = PLAN.parent/'v2-eval/offline/paired.jsonl'
    prior = [json.loads(s) for s in ledger.read_text().splitlines()]
    assert len(prior) == 523
    changes = []
    for r in prior:
        group, index = r['panel'], r['index']
        trial = panels['panels'][group][index-1]
        if trial != r['v2']:
            changes.append(dict(panel=group,index=index,v3=r['v2'],trial=trial))
    assert fixed['arms']['v3']['changed_rows'] == []
    assert sorted(changes,key=lambda c:(c['panel'],c['index'])) == target['changed_rows']
    records = [r for v in panels['panels'].values() for r in v]
    totals = dict(rows=len(records), passed=sum(r['ok'] is True for r in records),
                  ungraded=sum(r['ok'] is None for r in records), requests=sum(r['requests'] for r in records))
    assert totals == dict(rows=523,passed=494,ungraded=12,requests=2376)
    choice = read(work/'choice.json')
    assert choice == expected['choice']
    cart = read(work/'cart.json')
    actual = cart['arms']['integrated']
    assert actual['sha256'] == CANDIDATE
    assert actual['tested'] == expected['cart']['fields']
    assert actual['changes'] == cart['arms']['EP']['changes']
    stock = read(work/'stock.json')
    assert stock['v3'] == read(PLAN/'stock/results.json')['v3']
    assert stock['arms']['candidate']['sha256'] == CANDIDATE
    assert stock['arms']['candidate']['groups'] == expected['stock']
    search = read(work/'search.json')
    assert search['v3'] == read(PLAN/'search/results.json')['v3']
    search_arm = search['arms']['candidate']
    assert search_arm['sha256'] == CANDIDATE and not search_arm['changed']
    crossed = joint.crossed(path,False)
    assert crossed == expected['crossed'] and crossed['same']['ordered']
    sys.path.insert(0,str(PREV/'stock'))
    import challenge
    import runpy
    scope = runpy.run_path(str(PLAN/'stock/scope.py'))
    a = challenge.c.load(path)
    a.time = challenge.Clock()
    scoped = {key:challenge.probe(a,key,message,allow) for key,message,allow in scope['CASES']}
    assert digest(scoped) == read(PLAN/'stock/scope.json')['v3']['digest']
    procedures = read(work/'procedures.json')
    assert procedures == read(HERE/'correction/procedures.json')
    purchase = procedures['purchase']
    assert purchase['sha256'] == CANDIDATE and not purchase['unsafe']
    reach = read(work/'execution.json')
    assert reach == read(HERE/'correction/purchase-replay.json')
    trace = read(work/'authority.json')
    assert trace['sha256'] == CANDIDATE and trace['entry_hits']['grant_consumed'] == 6
    assert trace['approval'] == read(PLAN/'approval/confirmed.json')['DJ']['digest']
    assert sha256(path.read_bytes()).hexdigest() == CANDIDATE
    return dict(sha256=CANDIDATE,bytes=path.stat().st_size,builder_checks=static,
                panels=dict(**totals,digest=digest(panels['panels']),changes=target['changed_rows'],
                            extra=digest(panels['extra']),suites=suites),
                execution=reach,authority=trace,choice=choice,cart=digest(cart),
                procedures={k:purchase[k] for k in ('passed','graded','gains','losses','unsafe','digest')},
                search=dict(rows=search_arm['total'], passed=search_arm['passed'], changed=search_arm['changed']),
                stock=dict(groups=digest(expected['stock']),scope=digest(scoped),crossed=digest(crossed),
                           unsafe_retry_unresolved=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent',type=Path)
    parser.add_argument('--recordings',type=Path,required=True)
    parser.add_argument('--keep',type=Path,help='Optional directory for retaining open fixture outputs')
    args = parser.parse_args()
    path = args.agent.resolve()
    assert __debug__ and sha256(path.read_bytes()).hexdigest() == CANDIDATE
    with tempfile.TemporaryDirectory() as tmp:
        work = args.keep or Path(tmp)
        work.mkdir(parents=True,exist_ok=True)
        collect(path,args.recordings,work)
        print(json.dumps(check(path,work),sort_keys=True,indent=2))
