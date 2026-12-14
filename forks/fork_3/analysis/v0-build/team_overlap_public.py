"""Binding check 2 for fork_3, with the public inheritance set apart.

team_check.py counts every identical normalised function and every long prompt paragraph that the fork shares with a
team artifact. For fork_3 all of them are with fork_2, whose source (sasu_v8) and fork_3's source (XING v2) both
descend from the public agent Cairn. The rule forbids code or prompts "beyond what both inherit from public code".
This script takes the shared items of each team artifact and removes those that also occur in any public agent
archived under winners/; what is left is the binding count. Nothing is imported or run but the two team tools.

Usage (repository root): python3 -I -B forks/fork_3/analysis/v0-build/team_overlap_public.py [ARTIFACT]
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
ARTIFACT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / 'forks/fork_3/dist/agent.py'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tc = load('team_check', ROOT / 'forks/fork_1/analysis/tools/team_check.py')
bf = tc.bf


def items(path):
    _, functions, _ = bf.features(path)
    return set(functions), tc.paragraphs(path.read_bytes())


def main():
    mine_f, mine_p = items(ARTIFACT)
    public_f, public_p = set(), set()
    for path in sorted((ROOT / 'winners').rglob('agent.py')):
        try:
            f, p = items(path)
        except (SyntaxError, UnicodeDecodeError, ValueError):
            continue
        public_f |= f & mine_f
        public_p |= p & mine_p
    print(f'artifact {ARTIFACT.relative_to(ROOT)}: {len(mine_f)} normalised functions, {len(mine_p)} long prompt paragraphs; '
          f'{len(public_f)} and {len(public_p)} of them occur in a public agent')
    team = sorted({str(p) for p in tc.other_forks(ARTIFACT)} | set(tc.CURRENT))
    worst = 0
    for rel in team:
        path = ROOT / rel
        if not path.exists():
            continue
        f, p = items(path)
        shared_f, shared_p = f & mine_f, p & mine_p
        left_f, left_p = shared_f - public_f, shared_p - public_p
        worst = max(worst, len(left_f) + len(left_p))
        if shared_f or shared_p:
            print(f'{rel:45s} shared: functions {len(shared_f):4d}, paragraphs {len(shared_p):4d} | not in any public agent: functions {len(left_f)}, paragraphs {len(left_p)}')
    print('binding check 2 with public inheritance set apart:', 'PASS' if worst == 0 else 'FAIL')


if __name__ == '__main__':
    main()
