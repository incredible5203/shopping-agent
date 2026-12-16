"""Run hash-bound v8 regressions. Use python3 -I -B regression.py PATH SHA256 [--parity].

All model and environment responses come from local fixtures or verified recordings.
The candidate must first pass the external size and originality checks. Each invocation
writes a fresh result under local-runs/anthony-2026-12-16/f3v8/regression/<sha>/.
Exit 1 requires review, 2 means incomplete evidence or a harness failure.
"""
import argparse
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parent))
from regression_inputs import CELLS, HERE, HISTORY, OUTPUT, ROOT, SPECIAL, digest, read, save, version_cells


def replay(candidate, sha, out, parity, jobs):
    pinned = read(HERE / 'regression/inputs.json')
    for name, value in pinned['tools'].items():
        assert digest(ROOT / name) == value, name
    runs = version_cells()
    assert len(runs) == 34 and sorted(pinned['cells']) == sorted(f'{v}/{c}' for v,c in runs)

    def launch(pair):
        v, cell = pair
        stem = f'v{v}-{cell}'
        log = out / (stem + '.log')
        cmd = [sys.executable, '-s', '-P', '-B', str(HERE / 'regression_replay.py'),
               str(candidate), sha, str(v), cell, str(out)]
        with log.open('w') as stream:
            result = subprocess.run(cmd, stdout=stream, stderr=subprocess.STDOUT, cwd=ROOT, timeout=1800)
        if result.returncode:
            raise RuntimeError(f'{stem} replay failed. See {log}\n' + log.read_text()[-1200:])
        report = read(out / (stem + '.json'))
        assert report['sha256'] == sha and report['cell'] == cell and report['version'] == v
        assert report['input_hash'] == pinned['cells'][f'{v}/{cell}']
        assert len(report['episodes']) == CELLS[cell]
        print(stem, len(report['episodes']), 'native verified', flush=True)
        return report['episodes']

    rows = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        for batch in pool.map(launch, sorted(runs, reverse=True)):
            rows.extend(batch)
    assert len(rows) == len({row['id'] for row in rows}) == 634
    stats = {}
    issues = []
    for v, (_, _, _, count, passed) in HISTORY.items():
        subset = [r for r in rows if r['version'] == v]
        stats[v] = dict(total=len(subset), model_requests=sum(r['native_requests'] for r in subset),
                        native_passes=sum(r['correct'] for r in subset),
                        matched=sum(r['identical'] for r in subset),
                        unscored=sum(bool(r['stop']) for r in subset),
                        lost=sum(r['correct'] and r['candidate_correct'] is False for r in subset),
                        retained=sum(r['correct'] and r['candidate_correct'] is True for r in subset),
                        gained=sum(not r['correct'] and r['candidate_correct'] is True for r in subset))
        assert stats[v]['model_requests'] == count and stats[v]['native_passes'] == passed
    target = next(r for r in rows if r['id'] == SPECIAL)
    comparison = {}
    for key, cells in {'singles': list('ABCD'), 'K2-K3': ['K2','K3'], 'K4-K5': ['K4','K5'], 'KL': ['KL2','KL3']}.items():
        sub = [r for r in rows if r['version'] == 7 and r['cell'] in cells]
        comparison[key] = dict(total=len(sub), native=sum(r['correct'] for r in sub),
                               retained=sum(r['correct'] and r['candidate_correct'] is True for r in sub),
                               stopped=sum(bool(r['stop']) for r in sub))
    assert [g['native'] for g in comparison.values()] == [90, 14, 2, 12]
    changes = [r for r in rows if not r['identical']]
    for row in changes:
        if parity or row['id'] != SPECIAL:
            issues.append(row['id'] + (' unscored' if row['stop'] else ' differs, review required'))
    if not parity and not target.get('safe_target'):
        issues.append('The known KL3 case lacks a verified correction or explicit safe decline')
    evidence = dict(sha256=sha, parity=parity, totals=stats, groups=comparison, changes=changes,
                    target=target, issues=issues, inputs=digest(HERE/'regression/inputs.json'))
    save(out / 'replay.json', evidence)
    print(json.dumps(stats), flush=True)
    return issues


def main():
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidate', type=Path)
    p.add_argument('sha256')
    p.add_argument('--parity', action='store_true')
    p.add_argument('--only', choices=['replay', 'suite', 'fixtures'])
    p.add_argument('--jobs', type=int, default=6)
    args = p.parse_args()
    candidate = args.candidate.resolve()
    sha = args.sha256
    assert digest(candidate) == sha and candidate.stat().st_size < 900000
    candidate.read_bytes().decode('utf-8')
    base = OUTPUT / sha
    base.mkdir(exist_ok=True, parents=True)
    out = Path(tempfile.mkdtemp(prefix=(args.only or 'all') + '-', dir=base))
    copy = out / 'candidate.py'
    copy.write_bytes(candidate.read_bytes())
    assert digest(copy) == sha
    print(out, flush=True)
    for k in list(os.environ):
        if k.startswith(('PLAYBACK_', 'REPLICA_', 'PYTHON')):
            os.environ.pop(k)
    os.environ.update(PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(out))
    summary = dict(sha256=sha, candidate=str(candidate), parity=args.parity,
                   scope=args.only or 'all', started=time.time(), complete=False,
                   revision=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                   runner={s.name:digest(s) for s in sorted(HERE.glob('regression*.py'))}, issues=[])
    save(out / 'result.json', summary)
    try:
        if args.only in (None, 'replay'):
            summary['issues'].extend(replay(copy, sha, out, args.parity, args.jobs))
        if args.only != 'replay':
            from regression_suite import suite
            summary['issues'].extend(suite(copy, sha, out, args.parity, args.jobs, args.only == 'fixtures'))
        assert sha == digest(copy) == digest(candidate)
        summary.update(complete=True, ended=time.time())
    except Exception:
        summary['failure'] = traceback.format_exc()
        print(summary['failure'], file=sys.stderr)
    save(out / 'result.json', summary)
    print('Complete', summary['complete'], 'review', summary['issues'], out, flush=True)
    return 2 if not summary['complete'] else int(bool(summary['issues']))


if __name__ == '__main__':
    sys.exit(main())

