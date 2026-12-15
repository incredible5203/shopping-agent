"""fork_3 v6 replaces 22 KmAsk methods by Cairn's methods with identical syntax trees, assigned after the classes
(`setattr(KmAsk, name, Cairn.__dict__[name])`). Identical trees do not always mean identical behaviour in another
class. This checks, by syntax tree (nothing is imported or run), each aliased Cairn method for what would differ:
- an attribute `self.__x` (name mangling compiles it per class);
- a zero-argument `super()` or `__class__` (bound to the defining class);
- default arguments (evaluated where the function was defined);
- decorators (a `staticmethod` must stay one; a cache would be shared).
It also lists the `self.x` methods the aliased ones call that both classes define differently (dispatch at run time
reaches each class's own version, as before).

usage: python3 -I -B alias_check.py AGENT_V6
"""
import ast
import re
import sys

src = open(sys.argv[1], encoding='utf-8').read()
tree = ast.parse(src)
loop = next(n for n in tree.body if isinstance(n, ast.For) and 'setattr' in ast.unparse(n) and 'KmAsk' in ast.unparse(n))
names = [elt.value for elt in loop.iter.elts]
cairn = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Cairn')
km = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'KmAsk')
fns = {m.name: m for m in cairn.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))}
kms = {m.name: m for m in km.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))}
print(f'aliased names ({len(names)}): {names}')
print(f'still defined in KmAsk: {[n for n in names if n in kms]}')
issues = []
called = set()
for name in names:
    f = fns.get(name)
    if f is None:
        issues.append((name, 'not a Cairn method'))
        continue
    body = ast.unparse(f)
    mangled = sorted(set(re.findall(r'\bself\.(__[A-Za-z]\w*?)(?<!__)\b', body)))
    if mangled:
        issues.append((name, f'mangled names {mangled}'))
    if re.search(r'\bsuper\(\s*\)', body):
        issues.append((name, 'zero-argument super()'))
    if '__class__' in body:
        issues.append((name, '__class__'))
    if f.decorator_list:
        issues.append((name, 'decorators ' + str([ast.unparse(d) for d in f.decorator_list])))
    defaults = f.args.defaults + [d for d in f.args.kw_defaults if d is not None]
    if defaults:
        issues.append((name, 'defaults ' + str([ast.unparse(d) for d in defaults])))
    for node in ast.walk(f):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == 'self':
            called.add(node.attr)
print(f'findings: {issues if issues else "none"}')
both = sorted(a for a in called if a in kms and a in fns and ast.dump(kms[a]) != ast.dump(fns[a]))
print(f'self.x methods they call that the two classes define differently ({len(both)}): {both}')
