"""Static v1 evidence. Run from private/oro with python3 -IB <this file> PATH_TO_ARTIFACT."""
import argparse
import ast
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
FORK = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'forks' / name / 'analysis' / 'tools') for name in ('fork_1', 'fork_2')]
import team_check as team
import source_similarity as similarity
from candidate_structure import CanonicalStructure, shingles

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
BASELINE = '050a07efbd371cf12b466de93fbcfadd13c89fd1fbf5a4a308c9fc3f69ae4e8f'


def digest(data):
    return sha256(data).hexdigest()


def node_hash(node):
    return digest(ast.dump(node).encode())


def tree_for(raw):
    tree = ast.parse(raw.decode('utf-8', errors='strict'))
    for node in ast.walk(tree):
        if isinstance(node, (*FUNCTIONS, ast.ClassDef, ast.Module)) and ast.get_docstring(node, clean=False) is not None:
            node.body.pop(0)
    return tree


def paragraphs(tree):
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) >= 120:
            for part in n.value.splitlines():
                text = ' '.join(part.lower().split())
                if len(text) >= 80:
                    yield digest(text.encode())


def fingerprints(tree):
    # Transform once. Save original names and node counts before the in-place rewrite.
    prompts = set(paragraphs(tree))
    functions = [(n, n.name) for n in ast.walk(tree) if isinstance(n, FUNCTIONS)
                 and sum(1 for _ in ast.walk(n)) >= 25]
    CanonicalStructure().visit(tree)
    grouped = defaultdict(list)
    for n, name in functions:
        grouped[node_hash(n)].append(name)
    return dict(functions=dict(grouped), paragraphs=sorted(prompts))


def team_sources():
    for label, commit, path in team.SUBMITTED:
        yield label, team.git_bytes(commit, path)
    files = {ROOT / p for p in team.CURRENT}
    for pattern in ('xfamily/*/agent_v*.py', 'miners/*/agent*.py', 'miners/*/controls/*/agent*.py',
                    'miners/*/baselines/*/agent*.py', 'implementations/*/*.py', 'release/*/agent.py'):
        files.update(ROOT.glob(pattern))
    for line in (ROOT / 'forks').glob('fork_*'):
        if line == FORK or not line.is_dir():
            continue
        for pattern in ('agent*.py', 'dist/agent.py', 'candidates/*/agent.py', 'control/agent*.py',
                        'analysis/v*-build/agent_v*.py', 'analysis/v*-prep/*-trial/v*.py'):
            files.update(line.glob(pattern))
    for p in sorted(files):
        yield str(p.relative_to(ROOT)), p.read_bytes()


def compare_peers(raw, baseline, workers, cache):
    mine, base = fingerprints(tree_for(raw)), fingerprints(tree_for(baseline))
    new_f = set(mine['functions']) - set(base['functions'])
    new_p = set(mine['paragraphs']) - set(base['paragraphs'])
    by_hash = defaultdict(list)
    payloads = {}
    for label, data in team_sources():
        key = digest(data)
        by_hash[key].append(label)
        payloads[key] = data
    peers = {}
    if cache:
        cache.mkdir(exist_ok=True, parents=True)
        for key in by_hash:
            p = cache / (key + '.json')
            if p.exists():
                peers[key] = json.loads(p.read_bytes())
    pending = {key: data for key, data in payloads.items() if key not in peers}
    if pending:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for key, value in zip(pending, pool.map(index_one, pending.values())):
                peers[key] = value
                if cache:
                    with tempfile.NamedTemporaryFile('w', dir=cache, delete=False) as t:
                        json.dump(value, t)
                    Path(t.name).replace(cache / (key + '.json'))
    results = []
    overlap = set()
    for key in sorted(by_hash):
        peer = peers[key]
        f = set(mine['functions']) & set(peer['functions'])
        p = set(mine['paragraphs']) & set(peer['paragraphs'])
        overlap.update(f & new_f)
        overlap.update(p & new_p)
        results.append(dict(files=sorted(by_hash[key]), sha256=key, shared_functions=len(f), shared_paragraphs=len(p),
                            beyond_reference_functions={k: mine['functions'][k] for k in sorted(f & new_f)},
                            beyond_reference_paragraphs=sorted(p & new_p)))
    return dict(comparisons=sum(map(len, by_hash.values())), distinct_peer_hashes=len(by_hash),
                candidate_distinct_functions=len(mine['functions']), candidate_distinct_paragraphs=len(mine['paragraphs']),
                functions_beyond_reference=len(new_f), paragraphs_beyond_reference=len(new_p),
                unique_unexplained_matches=len(overlap), peers=results)


def index_one(raw):
    return fingerprints(tree_for(raw))


def conflicts(tree):
    """Look for state fields hiding methods, including inherited methods of the concrete agent."""
    classes = {n.name:n for n in tree.body if isinstance(n, ast.ClassDef)}
    family = {'Heron'}
    while True:
        ancestors = {b.id for name in family for b in classes[name].bases if isinstance(b,ast.Name) and b.id in classes}
        if ancestors <= family:
            break
        family |= ancestors
    collisions = set()
    for group in [family] + [{name} for name in set(classes) - family]:
        methods = {n.name for name in group for n in classes[name].body if isinstance(n,FUNCTIONS)}
        fields = {n.attr for name in group for n in ast.walk(classes[name])
                  if isinstance(n,ast.Attribute) and isinstance(n.ctx,ast.Store)
                  and isinstance(n.value,ast.Name) and n.value.id == 'self'}
        collisions.update(('Heron' if group == family else next(iter(group))) + '.' + n for n in methods & fields)
    return collisions


def inspect_source(raw):
    tree = tree_for(raw)
    funcs, reached, roots = similarity.reachable(tree)
    names = {k:node_hash(v) for k,v in funcs.items()}
    collisions = conflicts(tree)
    live = roots + [funcs[k] for k in sorted(reached)]
    texts = [n.value for f in live for n in ast.walk(f) if isinstance(n,ast.Constant)
             and isinstance(n.value,str) and len(n.value) >= 200]
    words = shingles(re.findall(r'\w+', '\n'.join(texts).casefold()), 7)
    CanonicalStructure().visit(tree)
    logic = {k:node_hash(v) for k,v in funcs.items()}
    structure = set()
    for f in live:
        structure.update(shingles([type(n).__name__ for n in ast.walk(f)],12))
    return names, logic, reached, collisions, words, structure


def ratio(a,b):
    return round(a / b, 6) if b else None


def comparison(baseline,raw):
    old, ofn, oreach, oc, ow, os = inspect_source(baseline)
    now, nfn, nreach, nc, nw, ns = inspect_source(raw)
    added = set(now) - set(old)
    changed = {k for k in old.keys() & now.keys() if old[k] != now[k]}
    logic = {k for k in changed if ofn[k] != nfn[k]}
    altered = added | changed
    return dict(added=sorted(added), removed=sorted(old.keys() - now.keys()),
                changed_structure=sorted(logic), changed_same_normal_form=sorted(changed - logic),
                changed_or_added_reached=len(altered & nreach),
                added_or_changed_without_static_path=sorted(altered - nreach),
                newly_unreachable=sorted((oreach & now.keys()) - nreach),
                inherited_unreachable=sorted((set(now) - nreach) - altered - oreach),
                new_self_method_collisions=sorted(nc - oc), inherited_self_method_collisions=sorted(nc & oc),
                reach=dict(reference=[len(oreach),len(old)], candidate=[len(nreach),len(now)],
                           structure_jaccard=ratio(len(os&ns),len(os|ns)),
                           reference_contained=ratio(len(os&ns),len(os)), candidate_contained=ratio(len(os&ns),len(ns)),
                           prompt_jaccard=ratio(len(ow&nw),len(ow|nw))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('artifact', type=Path)
    parser.add_argument('--cache', type=Path, help='Optional local cache for content-addressed peer fingerprints')
    parser.add_argument('--workers', type=int, default=3)
    args = parser.parse_args()
    baseline = (FORK / 'agent_v0.py').read_bytes()
    assert digest(baseline) == BASELINE
    raw = args.artifact.read_bytes()
    cache = args.cache
    if cache:
        salt = Path(__file__).read_bytes().split(b'def conflicts(')[0]
        salt += b''.join(Path(p).read_bytes() for p in (team.__file__, similarity.__file__, ROOT/'candidate_structure.py'))
        cache = cache / (sys.implementation.cache_tag + '-' + digest(salt)[:16])
    peers = compare_peers(raw, baseline, args.workers, cache)
    delta = comparison(baseline,raw)
    report = dict(sha256=digest(raw), reference_sha256=BASELINE, bytes=len(raw),
                  scope=[
                      'Read-only AST checks. Team snapshots from team_check.SUBMITTED and local S/M/X, releases, fork sources, frozen versions, distributions and selected preparation copies. Coverage ends at the listed inputs.',
                      'Functions with at least 25 nodes use candidate_structure normalization after docstring removal. Prompt lines use lowercased collapsed whitespace, minimum length 80 within strings of 120+ characters. Subtract public v0 matches only.',
                      'Name-based reach from module roots and agent_main includes same-name methods and dynamic string references. Reach metrics use per-root and per-function structural 12-shingles, plus 7-word shingles of strings of length 200 or more.',
                      'Static reach can overcount actual dispatch. Run offline traces separately. This diagnostic cannot establish server acceptance.'],
                  delta=delta, team=peers)
    report['static_checks_pass'] = bool(delta['added'] or delta['changed_structure']) and not (
        peers['unique_unexplained_matches'] or delta['added_or_changed_without_static_path']
        or delta['newly_unreachable'] or delta['new_self_method_collisions'])
    print(json.dumps(report, indent=2))
    if not report['static_checks_pass']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
