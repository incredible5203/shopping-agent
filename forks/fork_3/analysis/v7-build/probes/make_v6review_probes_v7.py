"""Copies of Kevin's v6-review probes (notes/review-fork3-v6-codex-2026-12-15/scripts) that run frozen v6 and the v7
candidate (forks/fork_3/agent.py) instead of v5 and v6. The cases and stores are Kevin's. Changes: the loaders take
version 7 from agent.py, the version loops run (6, 7), and the one assertion that pins v6's defect (approval-retry: the
replacement price is paid) is reduced to "the episode ended". The desired outcomes are judged by b_fixtures_check.py.

usage (from private/oro): python3 -I -B forks/fork_3/analysis/v7-build/probes/make_v6review_probes_v7.py
"""
from pathlib import Path

src = Path('notes/review-fork3-v6-codex-2026-12-15/scripts')
out = Path(__file__).parent
common = [
    ("    agent = fork / f'agent_v{version}.py'\n    assert sha256(agent.read_bytes()).hexdigest() == json.loads(agent.with_suffix('.json').read_text())['artifact']['sha256']",
     "    agent = fork / (f'agent_v{version}.py' if version != 7 else 'agent.py')\n    assert version == 7 or sha256(agent.read_bytes()).hexdigest() == json.loads(agent.with_suffix('.json').read_text())['artifact']['sha256']"),
    ("    path = fork / f'agent_v{version}.py'\n    digest = sha256(path.read_bytes()).hexdigest()\n    assert digest == json.loads(path.with_suffix('.json').read_text())['artifact']['sha256']",
     "    path = fork / (f'agent_v{version}.py' if version != 7 else 'agent.py')\n    digest = sha256(path.read_bytes()).hexdigest()\n    assert version == 7 or digest == json.loads(path.with_suffix('.json').read_text())['artifact']['sha256']"),
    ("for version in (5, 6):", "for version in (6, 7):"),
    ("for v in (5, 6):", "for v in (6, 7):"),
    ("for v in [5, 6]:", "for v in (6, 7):"),
    ("for v in 5, 6:", "for v in (6, 7):"),
    ("if version == 6 and label in", "if version == 7 and label in"),
    ("    assert ep.finished and charges[-1] == replacement_price and paid == [replacement_price]\n", "    assert ep.finished\n"),
]
for name in ('cart', 'cart-pending', 'cart-budget', 'approval', 'approval-retry', 'approval-exclusions'):
    text = (src / f'{name}-Codex.py').read_text()
    hits = 0
    for old, new in common:
        if old in text:
            text = text.replace(old, new)
            hits += 1
    assert "(6, 7)" in text, name
    (out / f'{name}-v6review-on-v7.py').write_text(text)
    print('written', name, 'replacements', hits)
