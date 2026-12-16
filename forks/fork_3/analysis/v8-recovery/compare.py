"""Run the fork checks on isolated candidate bytes or on the working artifact.

The repository's feature extraction is CPU intensive. Compute it once per
distinct input in parallel, in memory. All decisions use the original metrics.
No public source is executed.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

F = Path('forks/fork_3').resolve()
FILE = F / 'analysis/v0-build/team_overlap_public.py'
spec = importlib.util.spec_from_file_location('overlap', FILE)
overlap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(overlap)
bf, tc = overlap.bf, overlap.tc
features, paragraphs = bf.features, tc.paragraphs


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fingerprints(path):
    data = path.read_bytes()
    try:
        result = features(path), paragraphs(data)
    except (SyntaxError, UnicodeDecodeError, ValueError):
        return None
    assert path.read_bytes() == data
    return sha(data), result


def compare(source, out, jobs):
    public = sorted(Path('winners').rglob('agent.py'))
    others = [Path(p) for p in tc.other_forks(source) + tc.CURRENT]
    extra = [Path('forks/fork_1/agent.py'), Path('forks/fork_2/agent.py'),
             Path('forks/fork_2/analysis/v20-prep/e-trial/v19e.py')]
    extra = [p for p in extra if p.is_file()]
    paths = {sha(p.read_bytes()): p for p in public + others + extra + [source] if p.is_file()}
    cache = {}
    print('Distinct inputs', len(paths), flush=True)
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for i, item in enumerate(pool.map(fingerprints, paths.values()), 1):
            if item:
                cache[item[0]] = item[1]
            if i % 100 == 0:
                print(i, flush=True)

    def lookup(path):
        item = cache.get(sha(path.read_bytes()))
        return item[0] if item else features(path)

    def paragraphs_for(data):
        item = cache.get(sha(data))
        return item[1] if item else paragraphs(data)

    bf.features, tc.paragraphs = lookup, paragraphs_for
    standard = bf.use_line

    def use_candidate(name):
        standard(name)
        if source != F / 'agent.py':
            # Only the two input/output paths change for a scratch build.
            bf.SOURCE, bf.DIST = source, source.parent / 'dist/agent.py'

    bf.use_line = use_candidate
    sys.argv = ['build_fork.py', '--line', 'fork_3', '--all-public', '--json', str(out / 'gate.json')]
    with (out / 'gate.log').open('w') as stream, redirect_stdout(stream):
        bf.main()
    assert bf.DIST.read_bytes() == source.read_bytes()
    gate = json.loads((out / 'gate.json').read_bytes())
    assert gate['ok'] and gate['artifact_sha256'] == sha(source.read_bytes()) and gate['compared'] >= 390
    sys.argv = ['team_check.py', '--artifact', str(source), '--json', str(out / 'team.json')]
    with (out / 'team.log').open('w') as stream, redirect_stdout(stream):
        tc.main()
    team = json.loads((out / 'team.json').read_bytes())
    assert team['rows'] and all('error' not in row for row in team['rows'])
    overlap.ARTIFACT = source
    with (out / 'inheritance.txt').open('w') as stream, redirect_stdout(stream):
        overlap.main()
    assert (out / 'inheritance.txt').read_text().strip().endswith('PASS')
    # Also compare the raw team report's exact Git inputs, including submitted
    # historical versions and extra local files that are outside the team scan.
    mine_f, mine_p = overlap.items(source)
    public_f, public_p = set(), set()
    for path in public:
        try:
            funcs, prompts = overlap.items(path)
        except (SyntaxError, UnicodeDecodeError, ValueError):
            continue
        public_f.update(funcs & mine_f)
        public_p.update(prompts & mine_p)
    inputs = [(label, tc.git_bytes(commit, path)) for label, commit, path in tc.SUBMITTED]
    inputs += [('HEAD/' + str(p), tc.git_bytes('HEAD', str(p))) for p in others]
    inputs += [(str(p), p.read_bytes()) for p in extra]
    with tempfile.TemporaryDirectory() as work, (out / 'extras.txt').open('w') as stream:
        sample = Path(work) / 'other.py'
        for label, data in inputs:
            sample.write_bytes(data)
            funcs, prompts = overlap.items(sample)
            remaining = len((mine_f & funcs) - public_f), len((mine_p & prompts) - public_p)
            print(label, sha(data), len(mine_f & funcs), len(mine_p & prompts), *remaining, file=stream)
            assert remaining == (0, 0), (label, remaining)
        print('Binding public inheritance comparison PASS', file=stream)
    with (out / 'source.txt').open('w') as stream:
        subprocess.run([sys.executable, '-I', '-B', 'forks/fork_2/analysis/tools/source_similarity.py',
                        str(bf.CONTROL), 'recovery=' + str(source)], stdout=stream, check=True)
    assert 'added or changed but never reached: 0 []' in (out / 'source.txt').read_text()
    print('PASS', gate['compared'], gate['artifact_sha256'], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('sha256')
    parser.add_argument('out', type=Path)
    parser.add_argument('--jobs', type=int, default=8)
    args = parser.parse_args()
    data = args.source.read_bytes()
    assert sha(data) == args.sha256 and len(data) < 900000
    compile(data.decode('utf-8'), str(args.source), 'exec')
    args.out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=F / 'analysis/v8-recovery', prefix='compare-') as tmp:
        if args.source.resolve() == F / 'agent.py':
            path = args.source.resolve()
        else:
            path = Path(tmp) / 'agent.py'
            path.write_bytes(data)
        compare(path, args.out, args.jobs)
        assert args.source.read_bytes() == path.read_bytes() == data


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
