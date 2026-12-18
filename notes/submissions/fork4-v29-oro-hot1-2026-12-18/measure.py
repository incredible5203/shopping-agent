"""Compare fork_4 archives without running agent code or opening a wallet."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
FORK = ROOT / 'forks/fork_4'
sys.path[:0] = [str(ROOT / 'forks/fork_1'), str(FORK / 'analysis/v1-build')]
import build_fork as gate
import originality as audit


def load(n):
    path = FORK / f'agent_v{n}.py'
    raw = path.read_bytes()
    record = json.loads(path.with_suffix('.json').read_bytes())
    digest = sha256(raw).hexdigest()
    assert record['artifact']['bytes'] == len(raw) and record['artifact']['sha256'] == digest
    if n == 0:
        assert digest == audit.BASELINE and (ROOT / record['upstream']['original']).read_bytes() == raw
    structure, matches, prompts = gate.features(path)
    names, normalized, reached, _, words, blocks = audit.inspect_source(raw)
    fp = audit.fingerprints(audit.tree_for(raw))
    models = {lhs.id: ast.unparse(node.value) for node in ast.parse(raw).body if isinstance(node, ast.Assign)
              for lhs in node.targets if isinstance(lhs, ast.Name) and lhs.id in ('HEAVY', 'LIGHT', 'MODEL_LANES')}
    metadata = dict(sha256=digest, bytes=len(raw), reachable=len(reached), indexed=len(names), models=models)
    metrics = dict(file_structure=structure, file_prompts=prompts, reachable_structure=blocks, reachable_prompts=words,
                   functions=set(fp['functions']), paragraphs=set(fp['paragraphs']))
    return metadata, metrics, matches, names, normalized


def overlap(a, b):
    same = len(a & b)
    return dict(left=len(a), right=len(b), intersection=same, union=len(a | b),
                jaccard=audit.ratio(same, len(a | b)), left_in_right=audit.ratio(same, len(a)),
                right_in_left=audit.ratio(same, len(b)))


def measure():
    files = {i: load(i) for i in (0, 11, 29)}
    pairs = {}
    for i, j in ((0, 11), (0, 29), (11, 29)):
        _, a, f, old, old_norm = files[i]
        _, b, g, new, new_norm = files[j]
        stats = {k: overlap(a[k], b[k]) for k in a}
        stats['gate_function_pairs'] = sum(len(f[k]) * len(g[k]) for k in f.keys() & g.keys())
        shared = old.keys() & new.keys()
        changed = {k for k in shared if old[k] != new[k]}
        stats['definitions'] = dict(unchanged=len(shared - changed), changed=len(changed),
                                    changed_structure=sum(old_norm[k] != new_norm[k] for k in changed),
                                    added=len(new.keys() - old.keys()), removed=len(old.keys() - new.keys()))
        if i == 0:
            previous = json.loads((FORK / f'dist/gate-v{j}.json').read_bytes())
            source = next(r for r in previous['similarity'] if r['against'] == 'source.hero_v1')
            assert source['structural_jaccard'] == stats['file_structure']['jaccard']
            assert source['prompt_jaccard'] == stats['file_prompts']['jaccard']
            assert source['identical_functions'] == stats['gate_function_pairs']
        else:
            base = files[0][1]
            stats['excluding_v0'] = {k: overlap(a[k] - base[k], b[k] - base[k]) for k in a}
        pairs[f'v{i}_v{j}'] = stats
    return dict(files={f'v{n}': item[0] for n, item in files.items()}, pairs=pairs)


if __name__ == '__main__':
    print(json.dumps(measure(), indent=2, sort_keys=True))
