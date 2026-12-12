"""Independent function identity check: compare each function's raw source text (comments and blank lines removed,
via tokenize) between two files read as TEXT. No execution of either file.
Usage: python3 -I fn_text.py A.py B.py name [name...]
Prints: same / DIFFERENT (+ unified diff line counts) / only in A / only in B, with (class, line) of each definition."""
import ast, io, sys, tokenize, difflib


def norm(src):
    out = []
    toks = tokenize.generate_tokens(io.StringIO(src).readline)
    prev_line = None
    line = []
    for t in toks:
        if t.type in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT,
                      tokenize.ENDMARKER):
            if t.type in (tokenize.NEWLINE,) and line:
                out.append(' '.join(line)); line = []
            continue
        line.append(t.string)
    if line:
        out.append(' '.join(line))
    return out


def defs(path):
    text = open(path).read()
    tree = ast.parse(text)
    lines = text.splitlines(True)
    res = {}
    def visit(node, owner):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                start = (ch.decorator_list[0].lineno if ch.decorator_list else ch.lineno) - 1
                seg = ''.join(lines[start:ch.end_lineno])
                import textwrap
                seg = textwrap.dedent(seg)
                res.setdefault(ch.name, []).append((owner, ch.lineno, ch.end_lineno, norm(seg)))
                visit(ch, owner + '.' + ch.name)
            elif isinstance(ch, ast.ClassDef):
                visit(ch, ch.name)
            else:
                visit(ch, owner)
    visit(tree, '<module>')
    return res


A, B = defs(sys.argv[1]), defs(sys.argv[2])
for n in sys.argv[3:]:
    fa, fb = A.get(n), B.get(n)
    if not fa and not fb:
        print(f'{n}: absent in both'); continue
    if not fa:
        print(f'{n}: only in B {[(o, l) for o, l, e, _ in fb]}'); continue
    if not fb:
        print(f'{n}: only in A {[(o, l) for o, l, e, _ in fa]}'); continue
    if len(fa) != len(fb):
        print(f'{n}: DIFFERENT count A {len(fa)} B {len(fb)}')
    for (oa, la, ea, ta), (ob, lb, eb, tb) in zip(fa, fb):
        if ta == tb:
            print(f'{n}: same  A {oa}:{la}-{ea}  B {ob}:{lb}-{eb}')
        else:
            d = [x for x in difflib.unified_diff(ta, tb, lineterm='', n=0) if x[:1] in '+-' and x[:3] not in ('+++', '---')]
            print(f'{n}: DIFFERENT  A {oa}:{la}-{ea} ({len(ta)} stmts)  B {ob}:{lb}-{eb} ({len(tb)} stmts)  -{sum(1 for x in d if x[0]=="-")} +{sum(1 for x in d if x[0]=="+")}')
