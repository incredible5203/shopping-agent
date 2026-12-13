# Parse-only comparison of agent_v15.py and agent_v16.py (no import). Usage: python3 -I -B scope_ast.py
import ast, sys, hashlib, collections
sys.dont_write_bytecode = True
R = '/work/_tensor/oro/private/oro/forks/fork_2/'
def load(p):
    src = open(p, encoding='utf-8').read()
    return src, ast.parse(src)
s15, t15 = load(R + 'agent_v15.py')
s16, t16 = load(R + 'agent_v16.py')
def defs(tree):
    out = {}
    def walk(node, prefix):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                q = prefix + ch.name
                out[q] = ch
                walk(ch, q + '.')
    walk(tree, '')
    return out
d15, d16 = defs(t15), defs(t16)
print('defs v15', len(d15), 'v16', len(d16))
print('only in v15:', sorted(set(d15) - set(d16)))
print('only in v16:', sorted(set(d16) - set(d15)))
changed = []
for q in sorted(set(d15) & set(d16)):
    a, b = d15[q], d16[q]
    if isinstance(a, ast.ClassDef):
        # compare class body minus nested defs
        continue
    if ast.dump(a, include_attributes=False) != ast.dump(b, include_attributes=False):
        changed.append(q)
    if [ast.dump(x) for x in a.decorator_list] != [ast.dump(x) for x in b.decorator_list]:
        print('DECORATOR CHANGED', q)
print('changed function ASTs:', changed)
# class-level non-def statements
for q in sorted(set(d15) & set(d16)):
    a, b = d15[q], d16[q]
    if isinstance(a, ast.ClassDef):
        na = [ast.dump(x) for x in a.body if not isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        nb = [ast.dump(x) for x in b.body if not isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        if na != nb:
            print('CLASS BODY CHANGED', q)
        if [ast.dump(x) for x in a.decorator_list] != [ast.dump(x) for x in b.decorator_list] or [ast.dump(x) for x in a.bases] != [ast.dump(x) for x in b.bases]:
            print('CLASS HEADER CHANGED', q)
m15 = [ast.dump(x) for x in t15.body if not isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
m16 = [ast.dump(x) for x in t16.body if not isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
print('module non-def statements', len(m15), len(m16), 'identical' if m15 == m16 else 'DIFFER')
# decorators of silent_on and its neighbours
for q in ['Ending.silent_on', 'Ending.silent_hold', 'Ending.others_cost', 'Ending.swap_line']:
    for d, n in ((d15, 'v15'), (d16, 'v16')):
        f = d.get(q)
        print(n, q, 'line', f.lineno if f else None, 'decorators', [ast.unparse(x) for x in f.decorator_list] if f else None)
# changed functions: show unparsed diff
import difflib
for q in changed:
    a = ast.unparse(d15[q]).splitlines(); b = ast.unparse(d16[q]).splitlines()
    print('--- diff', q, 'v16 line', d16[q].lineno)
    for l in difflib.unified_diff(a, b, lineterm='', n=0):
        print('   ', l)
# Strip pick_swap from v15 and the two edits; compare whole module dump to v16
class Strip(ast.NodeTransformer):
    def visit_ClassDef(self, node):
        node.body = [x for x in node.body if not (isinstance(x, ast.FunctionDef) and x.name == 'pick_swap')]
        self.generic_visit(node); return node
t15s = Strip().visit(ast.parse(s15))
print('v15 minus pick_swap == v16 (ignoring _state/buy_holds)?')
d15s = defs(t15s)
diffs = [q for q in set(d15s) | set(d16) if (q not in d15s or q not in d16 or ast.dump(d15s[q]) != ast.dump(d16[q])) and not isinstance(d16.get(q), ast.ClassDef)]
print('  remaining differing defs:', sorted(diffs))
# name references
def names(tree):
    c = collections.Counter()
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute): c[n.attr] += 1
        elif isinstance(n, ast.Name): c[n.id] += 1
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.isidentifier(): c['str:' + n.value] += 1
    return c
c15, c16 = names(t15), names(t16)
lost = sorted(k for k in c15 if c15[k] and not c16.get(k))
print('names referenced in v15 but nowhere in v16:', lost)
for k in ['proven_candidates', 'others_cost', 'swap_line', 'proven_refused', 'item_pick', 'price_of', 'line_items', 'tail', 'silent_hold', 'pick_swap', 'pick_swaps']:
    print(f'  {k}: v15 {c15.get(k,0)} v16 {c16.get(k,0)}')
for f in ['agent.py', 'agent_v16.py', 'agent_v15.py', 'dist/agent.py']:
    print(f, hashlib.sha256(open(R + f, 'rb').read()).hexdigest()[:8])
