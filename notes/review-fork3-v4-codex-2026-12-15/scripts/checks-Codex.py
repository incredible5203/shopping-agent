"""Run the fork's existing offline fixtures and saved result readers from private/oro."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

old, runs3, runs4 = (Path(s).resolve() for s in sys.argv[1:4])
fork = Path('forks/fork_3')
current = fork / 'agent_v4.py'
suite = fork / 'analysis/v4-build'
source3 = old.read_bytes()
source4 = current.read_bytes()
assert sha256(source3).hexdigest() == '58bf45d20fe4239af129956cb902f4f2ea54ed7846aea414fae63ce99bea037d'
gate = json.loads((fork / 'dist/gate-v4-build.json').read_text())
assert sha256(source4).hexdigest() == gate['artifact_sha256'] == 'cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed'
for version, data in [(3, source3), (4, source4)]:
    print('v' + str(version), len(data), 'bytes', sha256(data).hexdigest())
print('v4 headroom in bytes', gate['limit_bytes'] - len(source4))
for path in [fork / 'agent.py', fork / 'dist/agent.py']:
    print(path, 'same bytes as frozen v4', path.read_bytes() == source4)


def run(script, *args):
    return subprocess.run([sys.executable, '-I', '-B', script, *args], text=True,
                          stdout=subprocess.PIPE, check=True).stdout


# The v3 fixture prints its subject relative to the repository.
with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
    baseline = Path(temp) / 'agent_v3.py'
    baseline.write_bytes(source3)
    for version, path in [('v3', baseline), ('v4', current), ('v4c', suite / 'agent_v4c.py')]:
        for guard in [3, 4]:
            script = fork / f'analysis/v{guard}-build/guard_fixtures_v{guard}.py'
            options = ['--arm'] if version == 'v4c' and guard == 4 else []
            last = run(script, path, *options).splitlines()[-1]
            print(version, script.name, *options, last)
            assert last == ('passed 42 of 42' if guard == 3 else
                            {'v3': 'passed 9 of 24', 'v4': 'passed 24 of 24', 'v4c': 'passed 29 of 29'}[version])
        if version != 'v4c':
            lines = run(suite / 'replay_k4_v4.py', path).splitlines()
            for l in lines:
                if 'matched through' in l or 'cart write of' in l:
                    print(version, l.strip())
            assert sum('matched through 92' in l for l in lines) == 2
            assert sum('ordered True' in l for l in lines) == int(version == 'v4')


def normalized(text):
    lines = text.splitlines()
    heading, values = lines[-1].split('): ', 1)
    assert 'goals with an exclusion' in heading
    return lines[:-1], heading, sorted(ast.literal_eval(values), key=repr)


j34 = run(suite / 'judge34_read_v4.py', runs4, runs3)
assert normalized(j34) == normalized((suite / 'out/judge34_read_v4.out').read_text())
print('J3/J4 matched build report after sorting final list')
jc = run(suite / 'jc_read_v4.py', runs4.with_name(runs4.name + '-jc'))
assert jc == (suite / 'out/jc_read_v4.out').read_text()
print('JC matched build report')
print(jc.splitlines()[-1])
