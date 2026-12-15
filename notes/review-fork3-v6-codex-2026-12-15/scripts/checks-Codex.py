"""Verify the frozen v6 build, archived reports and negative checklist controls.
From private/oro, use --local to include race data and the recorded replica jobs.
"""
from pathlib import Path
from hashlib import sha256
import json
import shutil
import subprocess
import sys
import tempfile

root = Path.cwd()
fork = Path('forks/fork_3')
build = fork / 'analysis/v6-build'
out = build / 'out'
runs = (root / '../../local-runs/anthony-2026-12-15').resolve()
v6 = fork / 'agent_v6.py'
v5 = fork / 'agent_v5.py'
data = v6.read_bytes()
sha = sha256(data).hexdigest()
gate = json.loads((fork/'dist/gate-v6.json').read_text())
meta = json.loads(v6.with_suffix('.json').read_text())
assert len(data) == gate['artifact_bytes'] == meta['artifact']['bytes'] < 900000
assert sha == gate['artifact_sha256'] == meta['artifact']['sha256'] and gate['ok']
assert not any(gate[k] for k in ('security_faults', 'identity_findings', 'team_identity', 'explanatory_text'))
data.decode('utf-8')
print(sha, len(data), 'bytes, maximum additional bytes', 899999-len(data))
for rev, path in [('fda55bff7', fork/'agent.py'), (meta['build_commit'], fork/'agent.py'), ('e0be5a85a', v6)]:
    assert data == subprocess.check_output(['git', 'show', f'{rev}:{path}'])
    print('same bytes', rev, path)


def run(file, *args, cwd=root):
    return subprocess.check_output([sys.executable, '-I', '-B', (root/file).resolve(), *args], cwd=cwd, text=True)


with tempfile.TemporaryDirectory() as td:
    tmp = Path(td)
    (tmp/build).mkdir(parents=True)
    (tmp/'notes/qualifying-replica').mkdir(parents=True)
    (tmp/'notes/qualifying-replica/data').symlink_to(root/'notes/qualifying-replica/data')
    shutil.copyfile(v5, tmp/fork/'agent.py')
    shutil.copyfile(build/'make_v6.py', tmp/build/'make_v6.py')
    print(run(tmp/build/'make_v6.py', cwd=tmp).strip())
    assert (tmp/fork/'agent.py').read_bytes() == data
    print('clean build identical')
    # Use the exact same bytes for adapters that look for the moving source.
    (tmp/fork/'analysis/v4-build').symlink_to(root/fork/'analysis/v4-build')
    (tmp/fork/'analysis/v3-build').symlink_to(root/fork/'analysis/v3-build')
    (tmp/build/'checks').mkdir()
    shutil.copyfile(build/'checks/checks_v6.py', tmp/build/'checks/checks_v6.py')
    shutil.copytree(out, tmp/out)
    shutil.copyfile(build/'registered-checks.md', tmp/build/'registered-checks.md')
    log = fork/'build-log-agent-v6.md'
    shutil.copyfile(log, tmp/log)
    v3 = tmp/'v3.py'
    v3.write_bytes(subprocess.check_output(['git','show','9b48e488a:forks/fork_3/agent.py']))
    assert sha256(v3.read_bytes()).hexdigest().startswith('58bf45d20fe4239a')
    for name in ('gate', 'gate-native', 'cart', 'swap', 'exclusions'):
        result = run(build/f'probes/{name}-v4review-on-v6.py', v3, cwd=tmp)
        path = tmp/out/f'probes4/{name}.jsonl'
        assert list(map(json.loads, result.splitlines())) == list(map(json.loads, path.read_text().splitlines()))
        path.write_text(result)
        print(name, 'reproduced', len(result.splitlines()), 'rows')
    for file, target in [(fork/'analysis/v3-build/guard_fixtures_v3.py','guard_fixtures_v3_on_v6.out'),
                         (fork/'analysis/v4-build/guard_fixtures_v4.py','guard_fixtures_v4_on_v6.out'),
                         (tmp/build/'checks/checks_v6.py','checks_v6.out')]:
        result = run(file, v6) if not file.is_absolute() else run(file, cwd=tmp)
        print(target, result.strip().splitlines()[-1], [s for s in result.splitlines() if s.startswith('BAD')])
        assert result.strip().splitlines()[-1] == (out/target).read_text().strip().splitlines()[-1]
    check = build/'freeze_check.py'
    print('original checklist', run(check, sha).strip())
    cases = [('missing C1 results', 'receipt_race_check.out', ''),
             ('stale CE1 identity', 'ce1_read_v6.out', 'unrelated artifact\nB2: PASS\nB3: PASS\n'),
             ('one playback entry only', 'playback_v6.txt', "{'identical': 153}\n"),
             ('J5 missing coverage and error', 'judge5_read_v6.out', 'BAR: all 153 distinct cases present -> FAIL\n'
              'BAR: at least 102 of 153 -> PASS\nBAR: no group collapse -> PASS\nerrors, hangs: one\n'
              'orders after a refused cart write (trace by hand if any): none\n')]
    for label, fn, content in cases:
        path = tmp/out/fn
        path.write_text(content)
        print('negative control', label, '=>', run(check, sha, cwd=tmp).strip())
        shutil.copyfile(out/fn, path)
    print('empty event input', run(build/'ce1_read_v6.py', tmp, 'f3v6').strip())
if '--local' in sys.argv:
    for name, args in [('jc3_read_v6', [runs/'f3v6-jc3', runs/'f3v5-jc2']),
                       ('judge5_read_v6', [runs/'f3v6-j5', 'f3v6', runs/'f3v5']),
                       ('ce1_read_v6', [runs/'f3v6-j5', 'f3v6'])]:
        got = run(build/(name+'.py'), *args)
        saved = (out/(name+'.out')).read_text()
        assert got.strip() == saved.strip(), name
        print(name, 'exact match')
    got = run(build/'race_check/receipt_race_check.py', Path('private/oro')/v6,
              Path('private/oro')/v5, cwd=root.parents[1])
    assert got.splitlines()[1:] == (out/'receipt_race_check.out').read_text().splitlines()[1:]
    print('receipt replay exact match excluding source filename')
    print('\n'.join(got.splitlines()[1:13]+got.splitlines()[-3:]))
