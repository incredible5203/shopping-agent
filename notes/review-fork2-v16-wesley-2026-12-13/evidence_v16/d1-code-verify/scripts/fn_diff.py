# Text-only: unparse a method from the source (control/agent_v8.py, parsed not executed) and from v16, and diff.
import sys
sys.dont_write_bytecode = True
import ast, difflib
R = '/work/_tensor/oro/private/oro/forks/fork_2/'
def fn(path, name):
    t = ast.parse(open(path, encoding='utf-8').read())
    for n in ast.walk(t):
        if isinstance(n, ast.FunctionDef) and n.name == name:
            return ast.unparse(n).splitlines(), n.lineno
    return [], None
for name in sys.argv[1:]:
    a, la = fn(R + 'control/agent_v8.py', name); b, lb = fn(R + 'agent_v16.py', name)
    print(f'== {name}: source line {la}, v16 line {lb}')
    for l in difflib.unified_diff(a, b, lineterm='', n=0):
        print('  ', l[:220])
