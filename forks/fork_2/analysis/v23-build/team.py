"""Count code shared with other team lines after excluding all public material.

Run from private/oro. Only the repository's static feature extractors read
other sources. No agent under comparison is imported or executed.
"""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import runpy
import sys
import tempfile


tools = runpy.run_path('forks/fork_1/analysis/tools/team_check.py')


def features(data):
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / 'source.py'
        source.write_bytes(data)
        functions = set(tools['bf'].features(source)[1])
    paragraphs = {sha256(s.encode()).digest() for s in tools['paragraphs'](data)}
    return functions, paragraphs


def read(path):
    return features(Path(path).read_bytes())


def main(artifact):
    data = artifact.read_bytes()
    assert len(data) < 900000
    mine, paragraphs = features(data)
    public = sorted(Path('winners').rglob('agent.py'))
    members = tools['other_forks'](Path('forks/fork_2/agent.py')) + tools['CURRENT']
    members += [str(p) for p in Path('forks/fork_3/analysis').glob('v*-build/agent_v*c.py')]
    members += ['forks/fork_3/agent.py']
    members = sorted({str(p) for p in members if Path(p).is_file()})
    known, prose = set(), set()
    with ProcessPoolExecutor(6) as pool:
        for code, text in pool.map(read, public):
            known.update(code)
            prose.update(text)
        rows = list(zip(members, pool.map(read, members), strict=True))
    for label, commit, path in tools['SUBMITTED']:
        rows.append((label, features(tools['git_bytes'](commit, path))))
    print('artifact', sha256(data).hexdigest(), 'functions', len(mine), 'paragraphs', len(paragraphs),
          'public functions', len(mine & known), 'public paragraphs', len(paragraphs & prose),
          'valid/public', len(public), len(public))
    worst = 0
    for label, (code, text) in rows:
        f, p = mine & code, paragraphs & text
        print(label, len(f), len(p), len(f - known), len(p - prose))
        worst = max(worst, len(f - known) + len(p - prose))
    print('worst', worst)
    assert rows and public and not worst and artifact.read_bytes() == data


if __name__ == '__main__':
    main(Path(sys.argv[1]))
