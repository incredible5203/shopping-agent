"""R16: record identities, sizes, protected ASTs and M0/M1 structural similarity (read-only)."""
import ast, hashlib, json, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
import candidate_structure as C

before = json.loads((HERE.parent / 'before.json').read_text())


def defs(tree, prefix=''):
    out = {}
    for n in tree.body:
        if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            out[prefix + n.name] = n
            if isinstance(n, ast.ClassDef):
                out.update(defs(n, prefix + n.name + '.'))
    return out


def digest(node):
    return hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()


record = {'targets': []}
for row in before['targets']:
    if 'multi_optimizer' not in row['source']:
        continue
    data = (ROOT / row['source']).read_bytes()
    tree = ast.parse(data.decode('utf-8', errors='strict'))
    nodes = defs(tree)
    identity = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'IMPLEMENTATION_ID' for t in n.targets))
    record['targets'].append({'source': row['source'], 'identity': identity, 'previous_identity': row['identity'], 'bytes': len(data),
                              'previous_bytes': row['bytes'], 'sha256': hashlib.sha256(data).hexdigest(), 'below_900000': len(data) < 900000,
                              'readable_utf8': True, 'model_policy_ast_unchanged': digest(nodes['InferenceModelPolicy']) == row['model_policy_ast_sha256'],
                              'native_policy_asts_unchanged': {name: digest(nodes[name]) == h for name, h in row['native_policy_asts'].items()}})
tmp = Path(tempfile.mkdtemp(prefix='r16-structure-'))
for name in ('agent.py', 'alternate.py'):
    (tmp / name).write_bytes(subprocess.check_output(['git', 'show', before['starting_commit'] + ':implementations/multi_optimizer/' + name], cwd=ROOT))
pairs = {}
for label, root in (('starting_commit', tmp), ('current', ROOT / 'implementations/multi_optimizer')):
    rows = [{'artifact': str((root / 'agent.py').resolve()), 'family': 'multi', 'slot': 'M0'},
            {'artifact': str((root / 'alternate.py').resolve()), 'family': 'multi', 'slot': 'M1'}]
    pair = C.audit(rows, Path('/'))['pairs'][0]
    pairs[label] = {k: pair[k] for k in ('structural_jaccard', 'identical_normalized_function_pairs', 'prompt_word_shingle_jaccard')}
record['m0_m1_structure'] = pairs
record['scope'] = 'Local source checks only; not a server originality or acceptance verdict.'
out = HERE / (sys.argv[1] if len(sys.argv) > 1 else 'static-check.json')
with out.open('x') as handle:
    json.dump(record, handle, indent=2)
    handle.write('\n')
print(json.dumps(record, indent=1))
