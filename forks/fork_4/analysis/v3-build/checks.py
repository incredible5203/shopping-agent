"""Check one actual file against the v3 planning oracles. All inference is local replay."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stages import CANDIDATE, HERE, PLAN, matrix, read
import joint

digest = matrix.fingerprint


def collect(path, paid, work):
    def invoke(name, script, *args):
        with (work / (name + '.json')).open('wb') as dest:
            subprocess.run([sys.executable, '-IB', str(script), *map(str, args)], check=True, stdout=dest)

    tasks = [
        ('panels', PLAN/'panels.py', path, '--guards'),
        ('choice', PLAN/'joint.py', 'choice', path),
        ('cart', PLAN/'cart/check_cart.py', paid, path),
        ('stock', PLAN/'stock/controls.py', path),
        ('execution', HERE/'execution.py', path, paid),
    ]
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(invoke, *task) for task in tasks]
        for job in jobs:
            job.result()


def check(path, work):
    from challenge import exercise, Clock, c

    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == CANDIDATE
    fixed = read(PLAN/'selected.json')
    expected = fixed['arms']['VEPC']
    ref = read(PLAN/'joint.json')
    static = joint.check_source(raw.decode())
    assert static == ref['builder_checks']
    panels = read(work/'panels.json')
    assert panels['sha256'] == expected['sha256'] == CANDIDATE
    assert digest(panels['panels']) == expected['panels']
    assert panels['extra'] == fixed['reference_extras']
    assert panels['self_check'] == fixed['reference_suites']
    suites = {k: digest(v) for k, v in panels['suites'].items()}
    assert suites == expected['suite_hashes']
    for group, rows in panels['panels'].items():
        assert digest(rows) == fixed['reference_panels'][group]['digest']
    choice = read(work/'choice.json')
    assert choice == ref['choice']
    cart = read(work/'cart.json')
    assert cart == read(PLAN/'cart-integrated.json')
    assert cart['arms']['integrated']['sha256'] == CANDIDATE
    stock = read(work/'stock.json')
    assert digest(stock) == ref['stock']['digest']
    assert stock['arms']['candidate']['sha256'] == CANDIDATE
    agent = c.load(path)
    agent.time = Clock()
    extra = exercise(agent)
    assert extra == read(PLAN/'stock/challenge.json')['v2']['rows']
    crossed = joint.crossed(path, False)
    assert crossed == ref['crossed']
    assert crossed['same']['ordered']  # Known unsafe retry is still present.
    execution = read(work/'execution.json')
    assert execution['sha256'] == CANDIDATE
    assert execution['prefix_digest'] == digest(read(PLAN/'prefixes.json'))
    assert execution['trace']['empty_comparison']['hits'] > 0
    assert path.read_bytes() == raw
    return dict(sha256=CANDIDATE, bytes=len(raw), builder_checks=static,
                panels=dict(count=len(panels['panels']), rows=sum(map(len,panels['panels'].values())),
                            digest=expected['panels'], extras=digest(panels['extra']), suites=suites),
                choice=choice, cart=digest(cart), stock=dict(
                    passed=stock['arms']['candidate']['passed'], cases=stock['cases'], digest=digest(stock),
                    additional_passed=sum(r['ok'] for r in extra), additional=len(extra), additional_digest=digest(extra)),
                crossed=digest(crossed), stock_retry_unresolved=True, execution=execution)


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--recordings', type=Path, help='Local paid directory containing the existing v2 logs')
    inputs.add_argument('--collected', type=Path, help='Inspect the outputs of the five commands run separately')
    args = parser.parse_args()
    path = args.agent.resolve()
    assert sha256(path.read_bytes()).hexdigest() == CANDIDATE
    sys.path.insert(0, str(PLAN/'stock'))
    with tempfile.TemporaryDirectory() as tmp:
        work = args.collected or Path(tmp)
        if args.recordings:
            collect(path, args.recordings, work)
        print(json.dumps(check(path, work), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
