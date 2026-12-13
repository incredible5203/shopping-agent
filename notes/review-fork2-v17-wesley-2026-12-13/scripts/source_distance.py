"""What still differs between fork_2 v17 and its source (the control copy of sasu_v8), function by function.

Both files are read as text and parsed; nothing is imported or run. A function is identified by its qualified
name; two functions are equal when their syntax trees are equal (docstrings and comments do not count).

usage: python3 -I -B source_distance.py [version]
"""
import ast
import sys

F = '/work/_tensor/oro/private/oro/forks/fork_2/'
version = sys.argv[1] if len(sys.argv) > 1 else 'v17'


def functions(path):
    src = open(path).read()
    tree = ast.parse(src)
    out, consts = {}, {}

    def walk(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                out[prefix + child.name] = child
                walk(child, prefix + child.name + '.')
            elif isinstance(child, ast.ClassDef):
                walk(child, prefix + child.name + '.')
    walk(tree, '')
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for t in targets:
                if isinstance(t, ast.Name):
                    consts[t.id] = ast.dump(node.value) if node.value is not None else ''
    return out, consts, src


def size(node):
    return (node.end_lineno or node.lineno) - node.lineno + 1


a, ca, sa = functions(F + 'control/agent_v8.py')
b, cb, sb = functions(F + f'agent_{version}.py')
same = [n for n in a if n in b and ast.dump(a[n]) == ast.dump(b[n])]
changed = [n for n in a if n in b and ast.dump(a[n]) != ast.dump(b[n])]
gone = [n for n in a if n not in b]
new = [n for n in b if n not in a]
print(f"source: {len(a)} functions, {len(sa.splitlines())} lines; {version}: {len(b)} functions, {len(sb.splitlines())} lines")
print(f"equal {len(same)} ({sum(size(a[n]) for n in same)} lines); changed {len(changed)} (source {sum(size(a[n]) for n in changed)} lines -> {version} {sum(size(b[n]) for n in changed)} lines); "
      f"only in the source {len(gone)} ({sum(size(a[n]) for n in gone)} lines); only in {version} {len(new)} ({sum(size(b[n]) for n in new)} lines)")
print(f"module constants: equal {sum(1 for k in ca if k in cb and ca[k] == cb[k])}, changed {sum(1 for k in ca if k in cb and ca[k] != cb[k])}, only in the source {sum(1 for k in ca if k not in cb)}, only in {version} {sum(1 for k in cb if k not in ca)}")
print('\nchanged constants: ' + ', '.join(sorted(k for k in ca if k in cb and ca[k] != cb[k])))
print('constants only in the source: ' + ', '.join(sorted(k for k in ca if k not in cb)))
print(f'constants only in {version}: ' + ', '.join(sorted(k for k in cb if k not in ca)))
print(f'\n== functions only in {version} (largest first) ==')
for n in sorted(new, key=lambda n: -size(b[n])):
    print(f"   {size(b[n]):4d} lines  {n}  (line {b[n].lineno})")
print('\n== functions only in the source ==')
for n in sorted(gone, key=lambda n: -size(a[n])):
    print(f"   {size(a[n]):4d} lines  {n}")
print(f'\n== functions changed (source lines -> {version} lines; largest change in size first) ==')
import difflib
for n in sorted(changed, key=lambda n: -abs(size(b[n]) - size(a[n]))):
    la = ast.unparse(a[n]).splitlines()
    lb = ast.unparse(b[n]).splitlines()
    d = list(difflib.unified_diff(la, lb, lineterm='', n=0))
    plus = sum(1 for x in d if x.startswith('+') and not x.startswith('+++'))
    minus = sum(1 for x in d if x.startswith('-') and not x.startswith('---'))
    print(f"   {size(a[n]):4d} -> {size(b[n]):4d}  (+{plus} -{minus})  {n}")
