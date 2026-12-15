"""Copies of Kevin's v5-review probes (notes/review-fork3-v5-codex-2026-12-15/scripts) that also run the v6 candidate,
forks/fork_3/agent.py, beside v4 and v5. Only the loaders change: the candidate is loaded from agent.py and checked
against the SHA-256 given on the command line. The cases and their stores are Kevin's, unchanged.

usage (from private/oro): python3 -I -B forks/fork_3/analysis/v6-build/probes/make_probes_v6.py SHA256_OF_AGENT_PY
"""
import sys
from pathlib import Path

sha = sys.argv[1]
src = Path('notes/review-fork3-v5-codex-2026-12-15/scripts')
out = Path(__file__).parent
V5 = 'e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5'
patches = {
    'receipts': [("    source = FORK / f'agent_v{version}.py'", "    source = FORK / (f'agent_v{version}.py' if version != 6 else 'agent.py')"),
                 (f"    'v5': load(5, '{V5}'),", f"    'v5': load(5, '{V5}'),\n    'v6': load(6, '{sha}'),")],
    'retry': [("    agent = fork / f'agent_v{version}.py'\n    assert sha256(agent.read_bytes()).hexdigest() == json.loads(agent.with_suffix('.json').read_text())['artifact']['sha256']",
               f"    agent = fork / (f'agent_v{{version}}.py' if version != 6 else 'agent.py')\n    assert sha256(agent.read_bytes()).hexdigest() == (json.loads(agent.with_suffix('.json').read_text())['artifact']['sha256'] if version != 6 else '{sha}')"),
              ("for v in (4, 5)}", "for v in (4, 5, 6)}")],
    'approval': [(f"                        ('v5', '{V5}')]:", f"                        ('v5', '{V5}'), ('v6', '{sha}')]:"),
                 ("    path = FORK / f'agent_{version}.py'", "    path = FORK / (f'agent_{version}.py' if version != 'v6' else 'agent.py')")],
    'exclusions': [("    path = FORK / f'agent_{version}.py'", "    path = FORK / (f'agent_{version}.py' if version != 'v6' else 'agent.py')"),
                   (f"    'v5': load('v5', '{V5}'),", f"    'v5': load('v5', '{V5}'),\n    'v6': load('v6', '{sha}'),")],
}
for name, edits in patches.items():
    text = (src / f'{name}-Codex.py').read_text()
    for old, new in edits:
        assert text.count(old) == 1, (name, old[:60], text.count(old))
        text = text.replace(old, new)
    (out / f'{name}-Codex-on-v6.py').write_text(text)
    print('written', out / f'{name}-Codex-on-v6.py')
