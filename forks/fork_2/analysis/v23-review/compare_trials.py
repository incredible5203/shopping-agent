"""Summarize paired v23 reductions after replay and resource checks. Run from private/oro."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import platform
import runpy
from statistics import median
import sys


def digest(blob):
    return sha256(blob).hexdigest()


def replay(file, pin):
    manifest, *rows = [json.loads(line) for line in file.read_text().splitlines()]
    assert manifest['candidate_sha256'] == pin == manifest['roles']['working']
    assert len(rows) == 180
    return manifest['roles'], rows


def static(data):
    assert len(data) < 900000
    source = data.decode()
    tree = ast.parse(source)
    lib = runpy.run_path('forks/fork_1/build_fork.py')
    lib['use_line']('fork_2')
    checks = dict(identity=lib['new_identity'](tree)[0], security=lib['security'](tree)+lib['dunder_strings'](tree),
                  identities=lib['identities'](source), explanatory_text=lib['explanatory_text'](source))
    assert not any(checks.values())
    return checks


def compare(base, current):
    assert base['passed'] == current['passed'] == dict(wording=8, prior=8, resources=9)
    rows = {}
    resources = ('median_us', 'max_us', 'peak_bytes')
    assert current['cases'].keys() == base['cases'].keys()
    for case in base['cases']:
        before, after = [row['cases'][case]['v23'] for row in (base, current)]
        assert all(before[k] == after[k] for k in before.keys() | after.keys() if k not in resources)
        rows[case] = dict(delta={k: after[k]-before[k] for k in resources},
                          **{k: after[k] for k in ('store_calls', 'model_calls', 'prompt_bytes', *resources)})
    return dict(passed=current['passed'], median_delta_us=median(v['delta']['median_us'] for v in rows.values()),
                max_peak_increase=max(v['delta']['peak_bytes'] for v in rows.values()), cases=rows)


def main(root):
    fork = Path('forks/fork_2')
    fixed = fork/'analysis/v23-build/replay-Codex.jsonl'
    pin = digest((fork/'agent.py').read_bytes())
    original, previous = replay(fixed, pin)
    base = json.loads((root/'base-resources.json').read_text())
    assert base['v23_sha256'] == pin
    results = dict(source=pin, python=platform.python_version(), replay_reference=digest(fixed.read_bytes()),
                   base_measurements=compare(base, base)['cases'], trials={})
    for key in ('DR', 'DRL'):
        data = (root/'preserved'/(key+'.py')).read_bytes()
        arm = digest(data)
        roles, rows = replay(root/(key+'-final-replay.jsonl'), arm)
        assert roles == dict(original, working=arm)
        assert rows == previous
        after = json.loads((root/(key+'-resources.json')).read_text())
        assert after['v23_sha256'] == arm and after['v22_sha256'] == base['v22_sha256']
        results['trials'][key] = dict(sha256=arm, static_findings=static(data), identical_episode_rows=len(rows)-4,
                                      identical_summaries=4, measurements=compare(base, after))
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
