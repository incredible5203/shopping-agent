"""Binding check 2 for fork_3 v4 against fork_2 files that team_check.py does not list: the working source and any
untracked v20 preparation file of another session. Shared normalised functions and long prompt paragraphs are counted,
and those that also occur in a public agent are set apart, as in analysis/v0-build/team_overlap_public.py.

Usage (repository root): python3 -I -B forks/fork_3/analysis/v4-build/team_overlap_extra.py ARTIFACT OTHER [OTHER ...]
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location('team_overlap_public', ROOT / 'forks/fork_3/analysis/v0-build/team_overlap_public.py')
top = importlib.util.module_from_spec(spec)
sys.argv, keep = [sys.argv[0]], sys.argv[1:]
spec.loader.exec_module(top)
artifact, others = Path(keep[0]).resolve(), [Path(p).resolve() for p in keep[1:]]
mine_f, mine_p = top.items(artifact)
public_f, public_p = set(), set()
for path in sorted((ROOT / 'winners').rglob('agent.py')):
    try:
        f, p = top.items(path)
    except (SyntaxError, UnicodeDecodeError, ValueError):
        continue
    public_f |= f & mine_f
    public_p |= p & mine_p
worst = 0
for path in others:
    f, p = top.items(path)
    left_f, left_p = (f & mine_f) - public_f, (p & mine_p) - public_p
    worst = max(worst, len(left_f) + len(left_p))
    print(f'{path.relative_to(ROOT)}: shared functions {len(f & mine_f)}, paragraphs {len(p & mine_p)} | not in any public agent: functions {len(left_f)}, paragraphs {len(left_p)}')
print('binding check 2 against these files:', 'PASS' if worst == 0 else 'FAIL')
