# Show unified diffs of selected definitions between two sources (ast.parse text only).
import ast, sys, difflib
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/tools')
def defs(path):
    src = open(path, encoding='utf-8').read()
    tree = ast.parse(src)
    lines = src.splitlines()
    out = {}
    def walk(node, prefix=""):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = prefix + ch.name
                seg = lines[ch.lineno-1:ch.end_lineno]
                key = name; i = 2
                while key in out: key = f"{name}#{i}"; i += 1
                out[key] = (ch.lineno, ch.end_lineno, seg)
                walk(ch, name + ".")
            elif isinstance(ch, ast.ClassDef):
                walk(ch, prefix + ch.name + ".")
            elif isinstance(ch, (ast.Assign, ast.AnnAssign)) and node is tree:
                tg = ch.targets[0] if isinstance(ch, ast.Assign) else ch.target
                if isinstance(tg, ast.Name):
                    out['=' + tg.id] = (ch.lineno, ch.end_lineno, lines[ch.lineno-1:ch.end_lineno])
    walk(tree)
    return out
a = defs(sys.argv[1]); b = defs(sys.argv[2])
for k in sys.argv[3:]:
    A = a.get(k); B = b.get(k)
    print('#' * 10, k, 'src', A[:2] if A else None, 'new', B[:2] if B else None)
    if A and B:
        for x in difflib.unified_diff(A[2], B[2], lineterm='', n=1, fromfile='src', tofile='new'):
            print(x[:600])
    elif B:
        print('\n'.join(B[2])[:4000])
