"""Stage both frozen copies from one Git commit. Offline staging is the default."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RUNNER = ROOT/'notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/run_logged.py'
RUNNER_SHA = 'e74c32849ccf541599655efc736cf1d1ca05e25b73aa50b8f9b3f7ad0f69b7f3'
PINS = {'v0': '050a07efbd371cf12b466de93fbcfadd13c89fd1fbf5a4a308c9fc3f69ae4e8f',
        'v2': '8f0692c564e72be6f3b6913560841a1ef5edff2a60b92567b1bcbed55e825846'}
# Number of products, tasks, workers, reservation in USD, R20 store options.
CELLS = {
    'AE': (1, 30, 6, '1.35', 'subject_shopper,checkout_events'),
    'smoke-single': (1, 30, 5, '1.15', 'subject_shopper'),
    'KE6': (6, 4, 3, '0.67', 'race48_contract,subject_shopper,checkout_events'),
    'K6': (6, 4, 3, '0.67', 'race48_contract,subject_shopper'),
    'smoke-basket': (4, 6, 3, '0.55', 'subject_shopper'),
}
INPUTS = [RUNNER, ROOT/'notes/submissions/r18-paid-eval-2026-12-08/paid_eval.py',
          ROOT/'forks/fork_1/fork_eval.py', ROOT/'forks/fork_1/replica_basket.py',
          ROOT/'tests/r16_live_worlds.py', ROOT/'tests/r20_replica_world.py', Path(__file__).resolve()]


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def source(version):
    return 'forks/fork_4/agent_'+version+'.py'


def inspect(folder, version, name, commit, dry):
    size, count, workers, limit, variants = CELLS[name]
    plan = read(folder/'plan.json')
    assert plan['build'] == commit and plan['dry'] is dry
    assert plan['artifacts'] == {'X0': [source(version), PINS[version]]}
    assert len(plan['jobs']) == len(set(t for _, t in plan['jobs'])) == count
    assert all(slot == 'X0' and len(t.split('+')) == size for slot, t in plan['jobs'])
    assert plan['workers'] == workers and plan['limit_usd'] == float(limit)
    assert plan['per_episode_calls'] == (160 if size == 6 else 120)
    staged, = (folder/'artifacts').glob('X0-*.py')
    assert digest(staged) == PINS[version]
    if dry:
        with (folder/'calls.jsonl').open() as f:
            first = json.loads(next(f))
        assert first['response']['id'] == 'dry' and first['cost'] == 0
    return plan['jobs']


def stage(cmd, output, env, log):
    # The dummy answer cannot complete the purchase. End the dry process after a real proxy request.
    with subprocess.Popen(cmd + ['--dry'], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT) as p:
        try:
            calls = output/'calls.jsonl'
            deadline = time.monotonic() + 90
            while time.monotonic() < deadline and p.poll() is None:
                if calls.is_file() and b'\n' in calls.read_bytes():
                    return
                time.sleep(.2)
            if p.poll() != 0:
                raise RuntimeError(f'No simulated call for {output.name}')
        finally:
            if p.poll() is None:
                p.terminate()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--paid', action='store_true')
    parser.add_argument('--key-file', type=Path)
    args = parser.parse_args()
    if args.paid and not (args.key_file and args.key_file.is_file()):
        parser.error('A local provider key file is required for the paid run.')
    assert __debug__ and digest(RUNNER) == RUNNER_SHA
    commit = subprocess.check_output(['git', 'log', '-1', '--format=%H', '--', source('v2')], cwd=ROOT, text=True).strip()
    assert len(commit) == 40
    for v, pin in PINS.items():
        path = ROOT/source(v)
        rec = read(path.with_suffix('.json'))
        assert rec['artifact']['sha256'] == pin == digest(path)
        assert rec['artifact']['bytes'] == path.stat().st_size
        assert path.read_bytes() == subprocess.check_output(['git','show',commit+':'+source(v)],cwd=ROOT)
        if v == 'v2':
            assert rec['gates']['ok'] and read(ROOT/rec['gates']['report'])['artifact_sha256'] == pin
    dest = args.out.resolve()
    ceiling = sum(Decimal(c[3]) for c in CELLS.values()) * len(PINS)
    assert ceiling == Decimal('8.78')
    manifest = dict(build=commit, hashes=PINS, seed=0, cells={k:list(v) for k,v in CELLS.items()},
                    inputs={str(p.relative_to(ROOT)):digest(p) for p in INPUTS}, reservation_usd=str(ceiling))
    if args.paid:
        dry = dest.parent/'dry'
        earlier = read(dry/'manifest.json')
        assert not earlier['paid'] and all(earlier[k] == val for k,val in manifest.items())
        for name in CELLS:
            assert len({json.dumps(inspect(dry/f'{name}-{v}-s0', v, name, commit, True)) for v in PINS}) == 1
    os.umask(0o077)
    dest.mkdir(exist_ok=False)
    env = {k:v for k,v in os.environ.items() if not k.startswith('REPLICA_')}
    env['REPLICA_SHOPPER_SEED'] = '0'
    (dest/'manifest.json').write_text(json.dumps(dict(manifest, paid=args.paid,
        start=datetime.now(timezone.utc).isoformat()),indent=2)+'\n')

    def run(job):
        name,v = job
        size,count,workers,limit,variants = CELLS[name]
        output = dest/f'{name}-{v}-s0'
        cmd = [sys.executable,'-IB',str(RUNNER),'--out',str(output),'--slots','X0','--build',commit,
               '--path','X0='+source(v),'--artifact','X0='+PINS[v],'--limit-usd',limit,'--workers',str(workers),
               '--per-episode-calls','160' if size == 6 else '120']
        cmd += (['--replica-basket',str(size),'--replica-variants',variants] if size > 1
                else ['--store-variants',variants])
        with output.with_suffix('.log').open('x') as log:
            if not args.paid:
                stage(cmd, output, env, log)
            else:
                subprocess.run(cmd + ['--key-file',str(args.key_file.resolve())], cwd=ROOT, env=env,
                               stdout=log, stderr=subprocess.STDOUT, check=True)
        jobs = inspect(output, v, name, commit, not args.paid)
        if args.paid:
            assert jobs == read(dry/output.name/'plan.json')['jobs']
            report = read(output/'summary.json')
            assert report['slots']['X0']['episodes'] == count and not report['refused_by_limit']
            assert json.loads(output.with_suffix('.log').read_text().splitlines()[-1])['key_material_files'] == []
            print(output.name, count, report['calls'], report['spent_usd'], flush=True)
        else:
            print(output.name, count, 'dry staging passed', flush=True)
        return jobs

    with ThreadPoolExecutor(max_workers=6) as pool:
        pairs = list(pool.map(run, [(name,v) for name in CELLS for v in PINS]))
    assert pairs[::2] == pairs[1::2]


if __name__ == '__main__':
    main()
