"""Reproduce the v5 build checks with fresh probe outputs from the frozen source."""
from hashlib import sha256
import ast
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

root = Path.cwd()
fork = Path('forks/fork_3')
build = fork / 'analysis/v5-build'
candidate = fork / 'agent_v5.py'
data = candidate.read_bytes()
digest = sha256(data).hexdigest()
manifest = json.loads(candidate.with_suffix('.json').read_text())
assert digest == manifest['artifact']['sha256'] == 'e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5'
assert len(data) == manifest['artifact']['bytes'] == 890562
gate = json.loads((fork / 'dist/gate-v5.json').read_text())
assert gate['artifact_sha256'] == digest and gate['ok'] and gate['size_ok']
print('Frozen v5', len(data), digest, 'gate report matches')
for name in ['agent.py', 'dist/agent.py']:
    print('Same bytes at review time', name, (fork / name).read_bytes() == data)


def run(script, *args, cwd=root):
    return subprocess.run([sys.executable, '-I', '-B', script, *args], cwd=cwd,
                          stdout=subprocess.PIPE, text=True, check=True).stdout


for v, expected in [(3, 'passed 42 of 42'), (4, 'passed 23 of 24')]:
    rows = run(fork / f'analysis/v{v}-build/guard_fixtures_v{v}.py', candidate).splitlines()
    assert rows[-1] == expected
    print('v' + str(v), rows[-1], [r for r in rows if r.startswith('BAD')])

# The builder's probes read agent.py, and its checker reads its out/probes directory.
# Give them an isolated root so subsequent builds cannot change the subject or the fixtures.
with tempfile.TemporaryDirectory() as work:
    temp = Path(work)
    (temp / build / 'out/probes').mkdir(parents=True)
    (temp / fork / 'agent.py').write_bytes(data)
    for script in [fork / f'analysis/v{v}-build/guard_fixtures_v{v}.py' for v in (3, 4)] + [build / 'checks_v5.py']:
        (temp / script).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(script, temp / script)
    catalogue = Path('notes/qualifying-replica/data/catalogue.jsonl.gz')
    (temp / catalogue).parent.mkdir(parents=True)
    (temp / catalogue).symlink_to(root / catalogue)
    baseline = temp / 'agent_v3.py'
    baseline.write_bytes(subprocess.check_output(['git', 'show', '9b48e488a:forks/fork_3/agent.py']))
    assert sha256(baseline.read_bytes()).hexdigest() == '58bf45d20fe4239af129956cb902f4f2ea54ed7846aea414fae63ce99bea037d'
    for name in ('gate-native', 'gate', 'cart', 'swap', 'exclusions'):
        result = run(root / build / f'probes/{name}-Codex-on-v5.py', baseline, cwd=temp)
        path = build / f'out/probes/{name}.jsonl'
        rows = [json.loads(s) for s in result.splitlines()]
        assert rows == [json.loads(s) for s in path.read_text().splitlines()]
        (temp / path).write_text(result)
        print(name, len(rows), 'rows match archived probes')
        if name == 'cart':
            item = next(r['v5'] for r in rows if r['case'] == 'acknowledged one of two')
            print('Short receipt', len(item['writes']), 'writes, recorded', item['recorded'], 'bought', item['bought'])
    checks = run(build / 'checks_v5.py', cwd=temp)
    assert checks == (build / 'out/checks_v5.out').read_text()
    print('Fresh build probes', checks.splitlines()[-1])

if '--runs' in sys.argv:
    base = root.parents[1] / 'local-runs/anthony-2026-12-15'
    def normalize(text):
        rows = text.splitlines()
        head, items = rows[-1].split('): ', 1)
        return rows[:-1], head, sorted(ast.literal_eval(items), key=repr)

    result = run(build / 'judge34_read_v5.py', base / 'f3v5', base / 'f3v4')
    assert normalize(result) == normalize((build / 'out/judge34_read_v5.out').read_text())
    print('J3/J4 matched after sorting final list')
    result = run(build / 'jc2_read_v5.py', base / 'f3v5-jc2')
    assert result == (build / 'out/jc2_read_v5.out').read_text()
    print('JC2 matched', result.splitlines()[-2:])
    replay = run(fork / 'analysis/v4-build/replay_k4_v4.py', candidate)
    assert replay.splitlines()[1:] == (build / 'out/replay_k4_v5.out').read_text().splitlines()[1:]
    print('K4 control matched', [s.strip() for s in replay.splitlines() if 'last action' in s])
