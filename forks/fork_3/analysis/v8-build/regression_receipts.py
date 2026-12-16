"""Run B's unmodified receipt check in parallel on disjoint complete episodes.

Per-episode state resets inside the original loop. Only the file enumeration is
partitioned. Coverage is checked against the entire set of input paths and their
compressed bytes. The legacy report labels the candidate v6.
"""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
import glob
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys
import time


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def shard(job):
    index, count, script, source, baseline = job
    files = []
    original = glob.glob

    def select(pattern):
        all_files = sorted(original(pattern))
        subset = all_files[index::count]
        files.extend(subset)
        return subset

    sys.argv = [script,source,baseline]
    glob.glob = select
    try:
        with redirect_stdout(io.StringIO()):
            data = runpy.run_path(script)
    finally:
        glob.glob = original
    return dict(files={p:digest(p) for p in files}, roots=data['ROOTS'],
                **{name:data[name] for name in ('tally','per_tool','failures','partial','other_bad','exact_bad')})


def main():
    script, source, baseline, sha, jobs = sys.argv[1:]
    assert digest(source) == sha
    n = int(jobs)
    tally, per_tool = Counter(), defaultdict(Counter)
    details = dict(failures=[],partial=[],other_bad=[],exact_bad=[])
    files, roots = {}, None
    with ProcessPoolExecutor(max_workers=n) as pool:
        for part in pool.map(shard,[(i,n,script,source,baseline) for i in range(n)]):
            assert not files.keys() & part['files'].keys()
            files.update(part['files'])
            if roots is None:
                roots = part['roots']
            assert roots == part['roots']
            tally.update(part['tally'])
            for k,v in part['per_tool'].items():
                per_tool[k].update(v)
            for k in details:
                details[k].extend(part[k])
    expected = [str(p) for groups in roots.values() for raw in groups for p in Path(raw).glob('feedback/*/*.json.gz')]
    assert len(files) == len(expected) and set(files) == set(expected)
    results = dict(sha256=sha, script=digest(script), episodes=len(files),
                   corpus_sha256=sha256(json.dumps(files,sort_keys=True).encode()).hexdigest(),
                   tally=tally, per_tool=per_tool, **details)
    print(json.dumps(results,sort_keys=True))


if __name__ == '__main__':
    main()

