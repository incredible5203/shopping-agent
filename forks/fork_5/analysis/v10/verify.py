"""Verify the frozen source, retained controls, build evidence and behavioral replay."""
import argparse
import ast
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import exercise10 as ex
from build10 import ROOT, FORK, SHA, SIZE, PREVIOUS, audit, gate9, source, delta

PLAN = '2a4887cca2d0742ff1d2639d16cf8d7094182790'
FILES = ('gates.json', 'gate-inputs.json', 'allowlist.json', 'audit.json',
         'exercise10.py', 'extra10.py', 'build10.py', 'verify.py', 'README.md',
         *(name+'.json' for name in ex.SUITES))

def read(name):
    return json.loads((HERE/name).read_bytes())

def git(rev, path):
    return subprocess.check_output(['git','show',rev+':'+str(path.relative_to(ROOT))],cwd=ROOT)

def static_checks(code, live):
    b = gate9.b
    b.use_line('fork_5')
    tree = ast.parse(code)
    assert not b.security(tree)+b.dunder_strings(tree)+b.identities(code)+b.explanatory_text(code)
    assert not b.new_identity(tree)[0]
    ex.load(code)
    gates, report, inputs = read('gates.json'),read('audit.json'),read('gate-inputs.json')
    assert gates['ok'] and gates['agent_main'] and gates['size_ok'] and gates['similarity_ok']
    assert gates['source_bytes'] == gates['artifact_bytes'] == report['bytes'] == SIZE
    assert gates['artifact_sha256'] == report['sha256'] == inputs[gates['artifact']] == SHA
    assert len(inputs) == gates['compared'] + 1 and gates['compared'] > 0
    assert report['reference'] == audit.digest((FORK/'agent_v0.py').read_bytes())
    assert report['total'] == report['reachable'] == 1124
    assert report['since_v9'] == delta() and report['since_v9']['reference'] == PREVIOUS
    planned = ex.plan.read('comparison.json')['changed']
    assert report['since_v9']['changed'] == sorted(planned+['CartLines.unit_counts'])
    assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
    peers = {p:r['sha256'] for r in report['comparisons'] for p in r['paths']}
    assert len(peers) == report['paths'] and len(set(peers.values())) == report['peers'] == len(report['comparisons'])
    if live:
        current = {str(p.relative_to(ROOT)):audit.digest(p.read_bytes()) for p in gate9.inputs()}
        actual = {p:audit.digest(raw) for p,raw in audit.files()}
        assert current == inputs, current.items() ^ inputs.items()
        assert actual == peers, actual.items() ^ peers.items()
        print('Live peer inputs verified',len(peers),len(set(peers.values())),flush=True)
    return gates

def records():
    for suite in ex.PRIOR:
        assert read(suite+'.json') == ex.expected(suite),suite
    for suite,n in zip(ex.CURRENT,(105,57,216,69),strict=True):
        expected = ex.expected(suite)
        assert read(suite+'.json') == dict(sha256=SHA,matched=n,digest=ex.plan.prior.digest(expected))
    assert read('panel.json')['matched'] == 2612 and read('restored.json')['matched'] == 8091
    assert read('stores.json')['matched'] == 35 and set(read('stores.json')['changed']) == {'reserved','stock-short'}
    summary = ex.plan.read('summary.json')
    stats = summary['groups']
    for group in ex.plan.ARMS:
        assert ex.plan.report(group,ex.plan.data(group))[0] == stats[group]
    assert ex.plan.edge_results(ex.plan.data('edges')) == summary['edges']
    arm = ex.plan.FINAL
    assert stats['read']['v9']['risks'] == 18 and stats['read'][arm]['risks'] == 0
    assert stats['stock'][arm]['changes'] == {'pay to leave':11,'leave to pay':6}
    assert stats['terms'][arm]['outcomes'] == dict(verified=126,unsupported=15,held=57,missed=18)
    assert stats['terms'][arm]['changes'] == {'unsupported to held':48,'unsupported to verified':21}
    assert len(summary['edges'][arm]['sent']) == 10 and len(summary['edges'][arm]['names']) == 4
    more = read('additional.json')
    assert more['sha256'] == SHA and more['reference'] == PREVIOUS
    assert len(more['entries']) == 8 and len(more['readers']) == 12 and len(more['instructions']) == 14
    changed = set(read('audit.json')['since_v9']['changed'])
    assert all(row['v10']['visits'].keys() == changed for row in more['entries'].values())

def verify(target, full, live, workers):
    code = source(target)
    assert source('agent.py') == source('dist/agent.py') == code
    gates = static_checks(code, live)
    records()
    for n in range(10):
        for suffix in ('py','json'):
            prev = FORK/f'agent_v{n}.{suffix}'
            assert prev.read_bytes() == git(PLAN,prev)
    subprocess.run(['git','diff','--quiet',PLAN,'--','forks/fork_5/analysis/v10-plan',
                    'forks/fork_5/update-plan-agent-v10-Codex-2026-12-18.md'],check=True,cwd=ROOT)
    if target == 'agent_v10.py':
        rec = read('../../agent_v10.json')
        assert rec['version'] == 10 and rec['artifact'] == dict(bytes=SIZE,sha256=SHA)
        assert rec['source'] == dict(path='forks/fork_5/agent.py',sha256=SHA,same_bytes_as_artifact=True)
        assert ROOT/rec['version_file'] == FORK/target and ROOT/rec['gates']['report'] == HERE/'gates.json'
        assert all(gates[k] == v for k,v in rec['gates'].items() if k != 'report')
        assert rec['status'] == 'not submitted' and not rec['paid_evaluations'] and not rec['submissions']
        for path in [FORK/'agent.py',FORK/'dist/agent.py',*(HERE/name for name in FILES)]:
            assert git(rec['build_commit'],path) == path.read_bytes(),path
    def replay(suite):
        data = subprocess.check_output([sys.executable,'-IB',str(HERE/'exercise10.py'),suite,'--source',target],cwd=ROOT)
        assert data == (HERE/(suite+'.json')).read_bytes(),suite
        print('Reproduced',suite,flush=True)
    suites = ('restored','panel','earlier','stores','chains','extras') if full else ()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(replay,suites+ex.CURRENT+('additional',)))
    print('Verified',target,SIZE,SHA)

if __name__ == '__main__':
    assert __debug__
    arg = argparse.ArgumentParser()
    arg.add_argument('--source', choices=ex.SOURCES, default='agent_v10.py')
    arg.add_argument('--live', action='store_true')
    arg.add_argument('--full', action='store_true')
    arg.add_argument('--workers', type=int, default=3)
    args = arg.parse_args()
    verify(args.source,args.full,args.live,args.workers)
