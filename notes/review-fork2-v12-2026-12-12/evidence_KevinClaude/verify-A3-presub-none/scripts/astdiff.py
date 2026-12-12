"""AST comparison of two agent files (parsed only, never executed)."""
import ast, sys, collections

def units(path):
    src = open(path, encoding='utf-8').read()
    tree = ast.parse(src)
    out = collections.OrderedDict()
    def walk(node, prefix):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                q = prefix + ch.name
                key = q
                n = 2
                while key in out:
                    key = f'{q}#{n}'; n += 1
                out[key] = ('func', ast.dump(ch, include_attributes=False), ch.lineno)
                walk(ch, q + '.')
            elif isinstance(ch, ast.ClassDef):
                q = prefix + ch.name
                # class body non-function statements
                other = [ast.dump(s, include_attributes=False) for s in ch.body if not isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
                out['class:' + q] = ('classbody', '\n'.join(other), ch.lineno)
                out['classbases:' + q] = ('bases', ast.dump(ast.Tuple(elts=ch.bases + [k.value for k in ch.keywords], ctx=ast.Load())), ch.lineno)
                walk(ch, q + '.')
            elif prefix == '' and not isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                k = 'module:%d' % len([x for x in out if x.startswith('module:')])
                out[k] = ('module', ast.dump(ch, include_attributes=False), ch.lineno)
    walk(tree, '')
    return out

a, b = units(sys.argv[1]), units(sys.argv[2])
fa = {k for k, v in a.items() if v[0] == 'func'}
fb = {k for k, v in b.items() if v[0] == 'func'}
print('functions A', len(fa), 'B', len(fb))
print('only in A:', sorted(fa - fb))
print('only in B:', sorted(fb - fa))
print('different:', sorted(k for k in fa & fb if a[k][1] != b[k][1]))
ca = {k for k in a if not k.startswith('module:') and a[k][0] != 'func'}
cb = {k for k in b if not k.startswith('module:') and b[k][0] != 'func'}
print('class keys only A', sorted(ca - cb), 'only B', sorted(cb - ca))
print('class body/bases different:', sorted(k for k in ca & cb if a[k][1] != b[k][1]))
ma = [v[1] for k, v in a.items() if k.startswith('module:')]
mb = [v[1] for k, v in b.items() if k.startswith('module:')]
print('module statements A', len(ma), 'B', len(mb), 'identical sequence:', ma == mb)
if ma != mb:
    import difflib
    sa, sb = set(ma), set(mb)
    print('module stmts only in A:', len(sa - sb), 'only in B:', len(sb - sa))
    for s in list(sa - sb)[:5]: print('  A:', s[:300])
    for s in list(sb - sa)[:5]: print('  B:', s[:300])
