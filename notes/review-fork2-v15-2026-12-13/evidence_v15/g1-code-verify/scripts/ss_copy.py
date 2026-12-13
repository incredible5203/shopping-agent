"""Similarity of fork_2 versions to their source (`sasu_v8`), for AGENTS.md's fork originality checks (rule 3).

Reads the files as text and parses them; nothing is executed. Metrics follow candidate_structure.py (identifiers and
literals normalized; structural shingles of 12 AST node types; functions of 25 nodes or more; prompt word
7-shingles over string constants of 200 characters or more).

For each fork version against the source:
- **Whole file:** structural Jaccard, containment both ways, identical normalized functions, prompt Jaccard, long
  prompt strings shared verbatim.
- **Function by function** (qualified `Class.method` names):
  - unchanged (the same AST);
  - renamed only (the same after normalizing identifiers and literals, a change that does not count);
  - changed logic;
  - added;
  - removed.
- **Reachability from `agent_main`.** This is a name-based over-approximation.
  - Roots are module-level code, class bases and decorators, and `agent_main`.
  - A function is reachable when reachable code names it: a call, an attribute, a bare name, or a string equal to
    its name (for `getattr` dispatch).
  - A reachable class makes its dunder methods reachable.
  - An added or changed function that is not reachable is "code that never runs", which rule 3.3 fails.
- **Reachable-only similarity:** the same structural and function metrics over reachable functions and module-level
  code only, as ORO compares.

Usage: python3 -I source_similarity.py SOURCE NAME=FORK [NAME=FORK ...] [--json OUT]
"""
import argparse
import ast
import copy
import hashlib
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, "/work/_tensor/oro/private/oro")
import candidate_structure as cs  # noqa: E402


def shingle_set(node):
    return cs.shingles([type(n).__name__ for n in ast.walk(cs.canonical(ast.unparse(node).encode()))], 12)


def functions(tree):
    out = {}
    for top in tree.body:
        if isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out[top.name] = top
        elif isinstance(top, ast.ClassDef):
            for node in top.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out[f'{top.name}.{node.name}'] = node
    return out


def names_in(node):
    found = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name):
            found.add(n.id)
        elif isinstance(n, ast.Attribute):
            found.add(n.attr)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and re.fullmatch(r'[A-Za-z_]\w{0,60}', n.value):
            found.add(n.value)
    return found


def reachable(tree):
    funcs = functions(tree)
    classes = {top.name: top for top in tree.body if isinstance(top, ast.ClassDef)}
    roots = [top for top in tree.body if not isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    for cls in classes.values():
        roots.extend(n for n in cls.body if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
        roots.extend(cls.bases + cls.decorator_list)
    seen_names = set().union(*[names_in(r) for r in roots]) if roots else set()
    seen_names.add('agent_main')
    reached = set()
    while True:
        new = set()
        for qual, node in funcs.items():
            if qual in reached:
                continue
            short = qual.split('.')[-1]
            cls = qual.split('.')[0] if '.' in qual else None
            if short in seen_names or (cls and short.startswith('__') and short.endswith('__') and cls in seen_names):
                new.add(qual)
        if not new:
            break
        reached |= new
        for qual in new:
            seen_names |= names_in(funcs[qual])
    return funcs, reached, roots


def digest(node, normalize):
    node = copy.deepcopy(node)
    if normalize:
        node = cs.CanonicalStructure().visit(node)
    return hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()


def prompt_strings(tree):
    return [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) >= 200]


def metrics(a_nodes, b_nodes, a_funcs, b_funcs, a_prompts, b_prompts):
    sa = set().union(*[shingle_set(n) for n in a_nodes]) if a_nodes else set()
    sb = set().union(*[shingle_set(n) for n in b_nodes]) if b_nodes else set()
    fa = {digest(n, True) for n in a_funcs if sum(1 for _ in ast.walk(n)) >= 25}
    fb = {digest(n, True) for n in b_funcs if sum(1 for _ in ast.walk(n)) >= 25}
    pa = cs.shingles(re.findall(r'\w+', '\n'.join(a_prompts).casefold()), 7)
    pb = cs.shingles(re.findall(r'\w+', '\n'.join(b_prompts).casefold()), 7)
    return {'structural_jaccard': round(len(sa & sb) / len(sa | sb), 4) if sa | sb else None,
            'source_contained_in_fork': round(len(sa & sb) / len(sa), 4) if sa else None,
            'fork_contained_in_source': round(len(sa & sb) / len(sb), 4) if sb else None,
            'identical_normalized_functions': len(fa & fb),
            'fork_functions_considered': len(fb),
            'prompt_jaccard': round(len(pa & pb) / len(pa | pb), 4) if pa | pb else None,
            'long_prompts_shared_verbatim': len(set(a_prompts) & set(b_prompts)),
            'fork_long_prompts': len(set(b_prompts))}


def compare(src_tree, fork_tree):
    sf, sreach, sroots = reachable(src_tree)
    ff, freach, froots = reachable(fork_tree)
    whole = metrics([src_tree], [fork_tree], list(sf.values()), list(ff.values()), prompt_strings(src_tree), prompt_strings(fork_tree))
    reach_nodes_s = sroots + [sf[q] for q in sorted(sreach)]
    reach_nodes_f = froots + [ff[q] for q in sorted(freach)]
    reach_prompts_s = [p for n in reach_nodes_s for p in prompt_strings(ast.Module(body=[n], type_ignores=[]))]
    reach_prompts_f = [p for n in reach_nodes_f for p in prompt_strings(ast.Module(body=[n], type_ignores=[]))]
    reach = metrics(reach_nodes_s, reach_nodes_f, [sf[q] for q in sreach], [ff[q] for q in freach], reach_prompts_s, reach_prompts_f)
    classes = {'unchanged': [], 'renamed or literals only': [], 'changed logic': [], 'added': [], 'removed': []}
    for qual, node in ff.items():
        if qual not in sf:
            classes['added'].append(qual)
        elif digest(node, False) == digest(sf[qual], False):
            classes['unchanged'].append(qual)
        elif digest(node, True) == digest(sf[qual], True):
            classes['renamed or literals only'].append(qual)
        else:
            classes['changed logic'].append(qual)
    classes['removed'] = [q for q in sf if q not in ff]
    substantive = classes['changed logic'] + classes['added']
    never = sorted(q for q in substantive if q not in freach)
    return {'whole_file': whole, 'reachable_only': reach,
            'functions': {k: len(v) for k, v in classes.items()},
            'fork_functions': len(ff), 'fork_reachable': len(freach), 'source_functions': len(sf), 'source_reachable': len(sreach),
            'substantive_reachable': len([q for q in substantive if q in freach]),
            'added_or_changed_never_reached': never,
            'unreachable_fork_functions': sorted(q for q in ff if q not in freach),
            'unreachable_source_functions': sorted(q for q in sf if q not in sreach)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('source')
    ap.add_argument('forks', nargs='+')
    ap.add_argument('--json')
    args = ap.parse_args()
    src_bytes = Path(args.source).read_bytes()
    src_tree = ast.parse(src_bytes.decode('utf-8'))
    report = {'source': {'path': args.source, 'sha256': hashlib.sha256(src_bytes).hexdigest(), 'bytes': len(src_bytes)}, 'forks': {}}
    for spec in args.forks:
        name, path = spec.split('=', 1)
        data = Path(path).read_bytes()
        result = compare(src_tree, ast.parse(data.decode('utf-8')))
        result.update({'path': path, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)})
        report['forks'][name] = result
        w, r, f = result['whole_file'], result['reachable_only'], result['functions']
        print(f'== {name} ({len(data):,} bytes, {result["sha256"][:12]})')
        print(f'   whole file:     structural Jaccard {w["structural_jaccard"]}, source in fork {w["source_contained_in_fork"]}, '
              f'fork in source {w["fork_contained_in_source"]}, identical functions {w["identical_normalized_functions"]} of '
              f'{w["fork_functions_considered"]}, prompt Jaccard {w["prompt_jaccard"]}, long prompts shared verbatim '
              f'{w["long_prompts_shared_verbatim"]} of {w["fork_long_prompts"]}')
        print(f'   reachable only: structural Jaccard {r["structural_jaccard"]}, source in fork {r["source_contained_in_fork"]}, '
              f'fork in source {r["fork_contained_in_source"]}, identical functions {r["identical_normalized_functions"]} of '
              f'{r["fork_functions_considered"]}, prompt Jaccard {r["prompt_jaccard"]}')
        print(f'   functions: {result["fork_functions"]} in the fork ({result["fork_reachable"]} reachable), {result["source_functions"]} in the source '
              f'({result["source_reachable"]} reachable); ' + ', '.join(f'{k} {v}' for k, v in f.items()))
        print(f'   substantive and reachable (changed logic or added): {result["substantive_reachable"]}; '
              f'added or changed but never reached: {len(result["added_or_changed_never_reached"])} {result["added_or_changed_never_reached"][:12]}')
        print(f'   unreachable functions: fork {len(result["unreachable_fork_functions"])}, source {len(result["unreachable_source_functions"])}')
    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=1) + '\n')


if __name__ == '__main__':
    main()
