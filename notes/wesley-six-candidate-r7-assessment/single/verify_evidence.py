"""Verify this assessment's output counts and preservation without modifying inputs."""
import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
main = json.loads((HERE/'entrypoints.json').read_text())
extra = json.loads((HERE/'supplement.json').read_text())
assert len(main['records']) == 362
assert len(extra['records']) == 24
assert all(r['exception'] is None for r in main['records']+extra['records'])
assert all((ROOT/path).stat().st_size == witness['bytes'] and hashlib.sha256((ROOT/path).read_bytes()).hexdigest() == witness['sha256'] for path, witness in main['identities'].items())
git = lambda *args: subprocess.run(['git', '-C', str(ROOT), *args], check=True, capture_output=True).stdout
changed_tracked = git('diff', 'HEAD', '--name-only').decode().splitlines()
assert not changed_tracked, changed_tracked
targets = ['miners/01_single_precision/agent.py', 'miners/01_single_precision/agent_v1.py',
           'implementations/single_precision/agent.py', 'implementations/single_precision/alternate.py']
for path in targets:
    assert (ROOT/path).read_bytes() == git('show', 'ec62c34:'+path)
protected = git('ls-files', 'notes/review-evidence/wesley-probes/round13-ec62c34',
                'miners/01_single_precision/REVIEW_Wesley_six_candidates_r7.md',
                'notes/wesley-six-candidate-r6-feedback-reply.md').decode().splitlines()
witnesses = {}
for path in protected:
    current = (ROOT/path).read_bytes()
    assert current == git('show', 'HEAD:'+path), path
    witnesses[path] = {'bytes': len(current), 'sha256': hashlib.sha256(current).hexdigest()}
result = {'starting_head': '6a94e86313a8a549b38fc6ecfea7e68468cef337',
          'current_head': git('rev-parse', 'HEAD').decode().strip(),
          'episodes': 386, 'exceptions': 0, 'tracked_changes': changed_tracked,
          'targets_equal_reviewed_ec62c34': True,
          'protected_original_count': len(protected), 'protected_originals': witnesses,
          'new_outputs': {p.name: {'bytes': p.stat().st_size, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}
                          for p in sorted(HERE.iterdir()) if p.is_file()}}
(HERE/'verification.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps({key: value for key, value in result.items() if key not in {'protected_originals','new_outputs'}}, indent=2))
