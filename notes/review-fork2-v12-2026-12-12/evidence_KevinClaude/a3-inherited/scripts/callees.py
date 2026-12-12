"""For each named function (read as TEXT from both files), list the names it references (calls on self./cls./bare
names and module-level constants), and whether each referenced function/constant is identical between A and B.
Transitive up to depth D. No execution."""
import ast, sys, io, tokenize, textwrap

def norm(src):
    out = []
    for t in tokenize.generate_tokens(io.StringIO(src).readline):
        if t.type in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER):
            continue
        out.append(t.string)
    return ' '.join(out)

def index(path):
    text = open(path).read(); tree = ast.parse(text); lines = text.splitlines(True)
    funcs, consts = {}, {}
    def seg(n):
        s = (n.decorator_list[0].lineno if getattr(n, 'decorator_list', None) else n.lineno) - 1
        return norm(textwrap.dedent(''.join(lines[s:n.end_lineno])))
    def visit(node, owner):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                funcs.setdefault(ch.name, []).append((owner, ch, seg(ch)))
                visit(ch, owner)
            elif isinstance(ch, ast.ClassDef):
                visit(ch, ch.name)
            elif isinstance(ch, (ast.Assign, ast.AnnAssign)) and isinstance(node, (ast.Module, ast.ClassDef)):
                tg = ch.targets if isinstance(ch, ast.Assign) else [ch.target]
                for t in tg:
                    if isinstance(t, ast.Name):
                        consts.setdefault(t.id, []).append((owner, seg(ch)))
            else:
                visit(ch, owner)
    visit(tree, '<module>')
    return funcs, consts

def refs(fn):
    names = set()
    for n in ast.walk(fn):
        if isinstance(n, ast.Attribute):
            names.add(n.attr)
        elif isinstance(n, ast.Name):
            names.add(n.id)
    return names

A = index(sys.argv[1]); B = index(sys.argv[2])
depth = int(sys.argv[3])
for root in sys.argv[4:]:
    seen = {root}; frontier = [root]; diffs = []
    for d in range(depth):
        nxt = []
        for f in frontier:
            for (oa, node, s) in B[0].get(f, []):
                for r in refs(node):
                    if r in seen: continue
                    if r in B[0] or r in A[0]:
                        seen.add(r); nxt.append(r)
                        sa = [x[2] for x in A[0].get(r, [])]; sb = [x[2] for x in B[0].get(r, [])]
                        if sa != sb: diffs.append(f'fn {r} ({"only B" if not sa else "only A" if not sb else "differs"}) via {f}')
                    elif r in B[1] or r in A[1]:
                        seen.add(r)
                        sa = [x[1] for x in A[1].get(r, [])]; sb = [x[1] for x in B[1].get(r, [])]
                        if sa != sb: diffs.append(f'const {r} ({"only B" if not sa else "only A" if not sb else "differs"}) via {f}')
        frontier = nxt
    print(f'== {root}: reached {len(seen)} names within depth {depth}; differing: {len(diffs)}')
    for x in diffs: print('   ', x)
