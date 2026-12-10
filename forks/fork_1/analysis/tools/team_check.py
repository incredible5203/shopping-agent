"""Binding originality check 2 for a fork build: no unpublished team code or prompts.

Compares the fork artifact with every team version submitted on another hotkey
(read from Git at its recorded build commit) and with the team's current
unpublished sources (tracked files at HEAD): the S/M/X sources, the X-family
version files and release artifacts, and every version file and build of the
other forks. Reports structural Jaccard and identical normalised functions (as
build_fork.features computes them) and long prompt paragraphs shared word for
word.

Usage: python3 -I team_check.py [--artifact PATH] [--json PATH]
(the default artifact is forks/fork_1/dist/agent.py)
"""
import argparse
import ast
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[4]
FORK = ROOT / 'forks' / 'fork_1'
spec = importlib.util.spec_from_file_location('build_fork', FORK / 'build_fork.py')
bf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bf)

SUBMITTED = [
    ('submitted/hot1-S0v19 (free)', '4520891', 'miners/01_single_precision/agent.py'),
    ('submitted/hot2-M0v19', '4520891', 'miners/02_multi_optimizer/agent.py'),
    ('submitted/hot3-X0v19 (mind)', '4520891', 'miners/03_mixed_adaptive/agent.py'),
    ('submitted/hot2-M0v21', '86830260', 'miners/02_multi_optimizer/agent.py'),
    ('submitted/hot3-X0v33 (find_goods)', '50aeef122', 'miners/03_mixed_adaptive/agent.py'),
]
CURRENT = [
    'implementations/mixed_adaptive/agent.py', 'implementations/mixed_adaptive/alternate.py', 'implementations/mixed_adaptive/x2.py',
    'implementations/multi_optimizer/agent.py', 'implementations/multi_optimizer/alternate.py',
    'implementations/single_precision/agent.py', 'implementations/single_precision/alternate.py',
    'miners/01_single_precision/agent.py', 'miners/01_single_precision/agent_v1.py',
    'miners/02_multi_optimizer/agent.py', 'miners/02_multi_optimizer/agent_v1.py',
    'miners/03_mixed_adaptive/agent.py', 'miners/03_mixed_adaptive/agent_v1.py',
    'release/x0/agent.py', 'release/x2/agent.py', 'xfamily/X0/agent_v0.py', 'xfamily/X2/agent_v0.py',
]


def tracked(pattern):
    out = subprocess.run(['git', '-c', f'safe.directory={ROOT}', 'ls-files', pattern], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [line for line in out.splitlines() if line.strip()]


def other_forks(artifact):
    own = artifact.resolve().relative_to(ROOT).parts[:2]
    paths = tracked('forks/fork_*/agent_v*.py') + tracked('forks/fork_*/dist/agent.py')
    return sorted(p for p in paths if tuple(Path(p).parts[:2]) != own)


def git_bytes(commit, path):
    return subprocess.run(['git', '-c', f'safe.directory={ROOT}', 'show', f'{commit}:{path}'], cwd=ROOT,
                          capture_output=True, check=True).stdout


def paragraphs(payload):
    found = set()
    for node in ast.walk(ast.parse(payload.decode('utf-8'))):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) >= 120:
            for part in re.split(r'\n+', node.value):
                text = ' '.join(part.lower().split())
                if len(text) >= 80:
                    found.add(text)
    return found


def compare(mine, mine_par, label, payload, tmp):
    path = Path(tmp) / 'other.py'
    path.write_bytes(payload)
    try:
        theirs = bf.features(path)
    except (SyntaxError, UnicodeDecodeError, ValueError) as error:
        return {'against': label, 'error': type(error).__name__}
    a, fa, _ = mine
    b, fb, _ = theirs
    return {'against': label, 'bytes': len(payload),
            'structural_jaccard': round(len(a & b) / len(a | b), 6) if a | b else None,
            'identical_functions': sum(len(fa[k]) * len(fb[k]) for k in set(fa) & set(fb)),
            'shared_prompt_paragraphs': len(mine_par & paragraphs(payload))}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--json')
    parser.add_argument('--artifact')
    args = parser.parse_args()
    artifact = Path(args.artifact).resolve() if args.artifact else FORK / 'dist' / 'agent.py'
    mine = bf.features(artifact)
    mine_par = paragraphs(artifact.read_bytes())
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for label, commit, path in SUBMITTED:
            rows.append(compare(mine, mine_par, label, git_bytes(commit, path), tmp))
        for path in CURRENT + other_forks(artifact):
            if not tracked(path):
                rows.append({'against': 'HEAD/' + path, 'error': 'not tracked at HEAD'})
                continue
            rows.append(compare(mine, mine_par, 'HEAD/' + path, git_bytes('HEAD', path), tmp))
    report = {'artifact': str(artifact.relative_to(ROOT)), 'rows': rows,
              'max_structural_jaccard': max(r.get('structural_jaccard') or 0 for r in rows),
              'identical_functions': sum(r.get('identical_functions') or 0 for r in rows),
              'shared_prompt_paragraphs': sum(r.get('shared_prompt_paragraphs') or 0 for r in rows)}
    report['ok'] = report['identical_functions'] == 0 and report['shared_prompt_paragraphs'] == 0
    print(json.dumps(report, indent=1))
    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=1) + '\n')


if __name__ == '__main__':
    main()
