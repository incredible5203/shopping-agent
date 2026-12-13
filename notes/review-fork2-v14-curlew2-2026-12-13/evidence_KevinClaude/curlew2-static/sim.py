import ast, sys, hashlib, json, collections

def load(p):
    return ast.parse(open(p).read())

class Alpha(ast.NodeTransformer):
    """alpha-rename identifiers in order of first appearance; drop docstrings"""
    def __init__(self):
        self.m = {}
    def n(self, s):
        if s not in self.m: self.m[s] = f"v{len(self.m)}"
        return self.m[s]
    def visit_Name(self, node):
        node.id = self.n(node.id); return node
    def visit_arg(self, node):
        node.arg = self.n(node.arg); node.annotation = None; return node
    def visit_Attribute(self, node):
        self.generic_visit(node); node.attr = self.n(node.attr); return node
    def visit_keyword(self, node):
        self.generic_visit(node)
        if node.arg: node.arg = self.n(node.arg)
        return node
    def visit_FunctionDef(self, node):
        node.name = self.n(node.name)
        node.returns = None
        node.decorator_list = []
        b = node.body
        if b and isinstance(b[0], ast.Expr) and isinstance(getattr(b[0], 'value', None), ast.Constant) and isinstance(b[0].value.value, str):
            node.body = b[1:] or [ast.Pass()]
        self.generic_visit(node); return node
    visit_AsyncFunctionDef = visit_FunctionDef

def funcs(tree):
    out = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.append(node)
    return out

def norm(fn, keep_consts=True):
    import copy
    f = copy.deepcopy(fn)
    f = Alpha().visit(f)
    if not keep_consts:
        for x in ast.walk(f):
            if isinstance(x, ast.Constant):
                x.value = type(x.value).__name__
    return ast.dump(f, annotate_fields=False, include_attributes=False)

def node_types(tree):
    seq = []
    def rec(n):
        seq.append(type(n).__name__)
        for c in ast.iter_child_nodes(n): rec(c)
    rec(tree); return seq

def shingles(seq, k):
    return set(tuple(seq[i:i+k]) for i in range(len(seq)-k+1))

def jac(a, b):
    return len(a & b) / max(1, len(a | b))

def strings(tree, minlen=25):
    s = set()
    for x in ast.walk(tree):
        if isinstance(x, ast.Constant) and isinstance(x.value, str) and len(x.value) >= minlen:
            s.add(" ".join(x.value.split()))
    return s

def info(p):
    t = load(p)
    fs = [f for f in funcs(t)]
    big = [f for f in fs if (f.end_lineno - f.lineno + 1) >= 3]
    h = {}
    hs = {}
    for f in big:
        k = hashlib.sha1(norm(f).encode()).hexdigest()
        h.setdefault(k, []).append((f.name, f.lineno, f.end_lineno))
        k2 = hashlib.sha1(norm(f, False).encode()).hexdigest()
        hs.setdefault(k2, []).append((f.name, f.lineno, f.end_lineno))
    seq = node_types(t)
    return dict(tree=t, nf=len(fs), nbig=len(big), h=h, hs=hs, sh=shingles(seq, 8), st=strings(t))

files = dict(arg.split("=",1) for arg in sys.argv[1:])
I = {k: info(v) for k, v in files.items()}
for k, v in I.items():
    print(k, "functions", v['nf'], ">=3 lines", v['nbig'], "shingles", len(v['sh']), "long strings", len(v['st']))
names = list(files)
print()
print("pair | fn-exact(alpha,consts) shared/min | fn-shape(alpha,no consts) shared/min | AST 8-shingle Jaccard | long-string Jaccard")
res = {}
for i in range(len(names)):
    for j in range(i+1, len(names)):
        a, b = I[names[i]], I[names[j]]
        e = set(a['h']) & set(b['h'])
        s = set(a['hs']) & set(b['hs'])
        ea = sum(len(a['h'][x]) for x in e); eb = sum(len(b['h'][x]) for x in e)
        print(f"{names[i]}~{names[j]} | exact {len(e)} keys ({ea}/{a['nbig']} vs {eb}/{b['nbig']}) | shape {len(s)} keys | J8={jac(a['sh'], b['sh']):.3f} | Jstr={jac(a['st'], b['st']):.3f}")
        res[f"{names[i]}~{names[j]}"] = dict(exact=[(a['h'][x], b['h'][x]) for x in e], shape=[(a['hs'][x], b['hs'][x]) for x in s])
json.dump(res, open("shared.json", "w"), indent=0)
