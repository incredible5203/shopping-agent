"""What the fork's build gate computes, taken with the gate's own functions on files outside forks/.

The gate (forks/fork_1/build_fork.py --line fork_2 --all-public) reads forks/fork_2/agent.py and writes
forks/fork_2/dist/agent.py and a report. This script imports the gate's module and calls the same functions on the
files given, so that a reference kept outside forks/ can be read against the gate before the builder builds it.
It writes nothing: the values are printed. The gate itself, run by the builder, is the binding check.

Printed for each file: size, SHA-256, the entry point, security faults, identity findings, explanatory text, team
identity, how many artifacts it was compared with, the values against the fork's public source, and the worst
values against unpublished artifacts (the other forks' files and the team's six candidates), which is what the
gate's ceiling of 0.98 applies to.

The comparison with every archived public agent takes about ten minutes.

usage: python3 -I -B gate_expected.py LABEL=PATH [LABEL=PATH ...]      (paths from the repository root)
"""
import ast
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file() and (p / 'forks' / 'fork_2').is_dir())
LINE = 'fork_2'


def main():
    spec = importlib.util.spec_from_file_location('build_fork', ROOT / 'forks/fork_1/build_fork.py')
    bf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bf)
    bf.use_line(LINE)
    rows = [{'artifact': str(bf.CONTROL.relative_to(ROOT)), 'family': 'source', 'slot': bf.LINES[LINE]['control_slot']},
            {'artifact': str(bf.ANCESTOR.relative_to(ROOT)), 'family': 'public', 'slot': bf.LINES[LINE]['ancestor_slot']}]
    for other in sorted(bf.LINES):
        if other == LINE:
            continue
        base = ROOT / 'forks' / other
        for path in [base / 'dist' / 'agent.py'] + sorted(base.glob('agent_v*.py')):
            if path.exists():
                rows.append({'artifact': str(path.relative_to(ROOT)), 'family': 'other_fork', 'slot': f"{other}.{path.stem if path.parent == base else 'dist'}"})
    rows += [{'artifact': c['artifact'], 'family': 'team', 'slot': c['family'] + '.' + c['slot']} for c in json.loads(bf.SIX.read_text())['candidates']]
    seen = {p.resolve() for p in (bf.ANCESTOR, bf.CONTROL)}
    for path in sorted((ROOT / 'winners').rglob('agent.py')):
        if path.resolve() in seen or '06b14521-bc31-7f42-8000-069331c82c0b' in str(path):
            continue
        seen.add(path.resolve())
        rows.append({'artifact': str(path.relative_to(ROOT)), 'family': 'public', 'slot': path.parent.name})
    theirs = {}
    for row in rows:
        try:
            theirs[row['artifact']] = bf.features(ROOT / row['artifact'])
        except (SyntaxError, UnicodeDecodeError, ValueError):
            pass
    print('The build gate\'s values (forks/fork_1/build_fork.py --line fork_2 --all-public), computed with its own functions.')
    print('Nothing is written into forks/.')
    for given in sys.argv[1:]:
        label, rel = given.split('=', 1)
        path = ROOT / rel
        raw = path.read_bytes()
        text = raw.decode('utf-8', errors='strict')
        tree = ast.parse(text)
        a, fa, pa = bf.features(path)
        pairs = []
        for row in rows:
            if row['artifact'] not in theirs:
                continue
            b, fb, pb = theirs[row['artifact']]
            pairs.append({'against': row['family'] + '.' + row['slot'], 'structural_jaccard': round(len(a & b) / len(a | b), 6) if a | b else None,
                          'prompt_jaccard': round(len(pa & pb) / len(pa | pb), 6) if pa | pb else None,
                          'identical_functions': sum(len(fa[k]) * len(fb[k]) for k in set(fa) & set(fb))})
        unpublished = [p for p in pairs if not p['against'].startswith(('source.', 'public.'))]
        worst_code = max((p['structural_jaccard'] or 0 for p in unpublished), default=0)
        worst_prompt = max((p['prompt_jaccard'] or 0 for p in unpublished), default=0)
        faults = bf.security(tree) + bf.dunder_strings(tree)
        new, inherited = bf.new_identity(tree)
        similar = worst_code <= bf.SIMILARITY_CEILING and worst_prompt <= bf.SIMILARITY_CEILING
        entry = any(isinstance(n, ast.FunctionDef) and n.name == 'agent_main' for n in tree.body)
        ok = len(raw) < bf.LIMIT and entry and not faults and not bf.explanatory_text(text) and not bf.identities(text) and not new and similar
        source = next(p for p in pairs if p['against'].startswith('source.'))
        print(f'\n== {label}: {rel}')
        print(f'   artifact_bytes {len(raw)}; artifact_sha256 {hashlib.sha256(raw).hexdigest()}')
        print(f'   size_ok {len(raw) < bf.LIMIT}; agent_main {entry}; security_faults {faults}; identity_findings {bf.identities(text)}; '
              f'explanatory_text {bf.explanatory_text(text)}; team_identity {new}')
        print(f'   identity_inherited_from_source {len(inherited)}; identity_collisions_accepted {len(bf.team_identity(tree)[1])}; compared {len(pairs)}')
        print(f'   against {source["against"]}: structural_jaccard {source["structural_jaccard"]}, prompt_jaccard {source["prompt_jaccard"]}, '
              f'identical_functions {source["identical_functions"]}')
        print(f'   similarity_worst_unpublished: structural_jaccard {worst_code}, prompt_jaccard {worst_prompt}; similarity_ok {similar}')
        print(f'   ok {ok}')


if __name__ == '__main__':
    main()
