"""Repository-only checks plus optional offline estimate replay. Run in private/oro."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

fork = Path('forks/fork_2')
bench = fork / 'analysis/v21-build'
out = bench / 'out'
stage = next((fork/'eval').glob('run84-*/artifacts/X0-a69689fd.py'))
final = fork / 'agent_v21.py'
work = Path('../../local-runs/anthony-2026-12-15')


def digest(data):
    return sha256(data).hexdigest()


def units(path):
    tree = ast.parse(path.read_bytes())
    pieces = {}
    for typ in tree.body:
        if isinstance(typ, ast.ClassDef):
            for member in typ.body:
                if isinstance(member, ast.FunctionDef):
                    pieces[typ.name + '.' + member.name] = ast.dump(member)
            typ.body = [m for m in typ.body if not isinstance(m, ast.FunctionDef)]
        if isinstance(typ, ast.FunctionDef):
            pieces[typ.name] = ast.dump(typ)
    tree.body = [m for m in tree.body if not isinstance(m, ast.FunctionDef)]
    pieces['module'] = ast.dump(tree)
    return pieces


def diff(a, b):
    for title, names in [('added', b.keys()-a.keys()), ('removed', a.keys()-b.keys()),
                         ('changed', [k for k in a.keys() & b.keys() if a[k] != b[k]])]:
        print(f"{title} {len(names)} {', '.join(sorted(names))}".rstrip())


for v in [19, 20, 21]:
    src = fork / f'agent_v{v}.py'
    raw = src.read_bytes()
    meta = json.loads(src.with_suffix('.json').read_text())
    assert len(raw) == meta['artifact']['bytes'] and digest(raw) == meta['artifact']['sha256']
    print(v, len(raw), digest(raw))
    result = subprocess.run([sys.executable, '-I', '-B', 'checks/v21_cases.py', src.name],
                            cwd=fork, text=True, capture_output=True)
    lines = result.stdout.splitlines()
    assert len(lines) == 43 and lines[-1].startswith('passed '), (result.stderr, lines[-2:])
    print('fixtures', lines[-1], 'exit', result.returncode, 'failed IDs',
          [line.split()[1] for line in lines if line.startswith('BAD')])
    if v == 21:
        assert not result.returncode and lines[-1] == 'passed 42 of 42'
        expected = (out/'v21_cases_stage_g.out').read_text().splitlines()
        assert [s.split(' | got ')[0] for s in expected] == [s.split(' | got ')[0] for s in lines]
        print('Saved labels match, raw lines differing', sum(x != y for x, y in zip(expected, lines)))
        for line in lines:
            if 'unfinished' in line:
                print(line)
raw.decode('utf-8')
assert len(raw) < 900000
assert raw == subprocess.check_output(['git', 'show', meta['build_commit'] + ':' + str(fork/'agent.py')])
assert raw == subprocess.check_output(['git', 'show', 'a270b1f50:' + str(final)])
print('Build and freeze blobs match. Working source and dist match at review:',
      [(str(p.relative_to(fork)), p.read_bytes() == raw) for p in (fork/'agent.py', fork/'dist/agent.py')])
gate = json.loads((fork/'dist/gate-v21.json').read_text())
assert gate['ok'] and gate['artifact_sha256'] == digest(raw) and gate['artifact_bytes'] == len(raw)
assert not any(gate[x] for x in ('security_faults', 'identity_findings', 'explanatory_text', 'team_identity'))
print('Stored gate matches candidate, compared', meta['gates']['compared'])
assert digest(stage.read_bytes()) == 'a69689fddf4eb8a1a321c28375a2eae487652ef78dffded5bd8de5d5bb305b5b'
print('Stage F', stage.stat().st_size, digest(stage.read_bytes()))
print('v20 to v21')
end = units(final)
diff(units(fork/'agent_v20.py'), end)
print('Stage F to G')
diff(units(stage), end)

if '--cost' in sys.argv:
    script = Path('notes/review-fork2-v20-wesley-2026-12-15/scripts/f_replay.py')
    for v in [20, 21]:
        run = subprocess.check_output([sys.executable, '-I', '-B', script, fork/'checks/finish.py',
             fork/f'agent_v{v}.py', '--label', f'v{v}', work/'p1', work/'p2',
             *sorted((fork/'eval').glob('run8[23]-*'))], text=True)
        for line in run.splitlines():
            if 'run folders' in line or 'loop calls after the first' in line or 'costing more than the new' in line:
                print(line)
                assert line in (out/f'f_replay_v{v}.out').read_text()
