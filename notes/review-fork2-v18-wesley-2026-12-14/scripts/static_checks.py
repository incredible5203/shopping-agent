"""Static checks of a fork build that a reviewer can repeat without running it: size, comments, docstrings,
the entry point, calls and imports the code requirements forbid, and strings that look like an identity.

Reads the file as text and as a syntax tree; nothing of the agent is executed. The builder's gate
(forks/build_fork.py) is the binding check; this is an independent second reading of the same rules
(AGENTS.md: "Submitted source explains nothing"; fork rules 3, 5 and 6).

usage: python3 -I -B static_checks.py AGENT_PATH
"""
import ast
import collections
import io
import re
import sys
import tokenize

sys.dont_write_bytecode = True
path = sys.argv[1]
raw = open(path, 'rb').read()
src = raw.decode('utf-8', errors='strict')
tree = ast.parse(src)
print(f'{path}: {len(raw):,} bytes (limit 900,000: {"ok" if len(raw) < 900000 else "OVER"}), {src.count(chr(10)):,} lines, strict UTF-8')
comments = [t for t in tokenize.generate_tokens(io.StringIO(src).readline) if t.type == tokenize.COMMENT]
print(f'comments: {len(comments)}')
bare = [st.lineno for node in ast.walk(tree) if isinstance(getattr(node, 'body', None), list) for st in node.body
        if isinstance(st, ast.Expr) and isinstance(st.value, ast.Constant) and isinstance(st.value.value, str)]
print(f'bare string statements (docstrings): {len(bare)}')
print('agent_main defined:', any(isinstance(n, ast.FunctionDef) and n.name == 'agent_main' for n in tree.body))
calls = collections.Counter()
for node in ast.walk(tree):
    if isinstance(node, ast.Call):
        f = node.func
        name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else '')
        if name in ('exec', 'eval', 'compile', '__import__', 'open', 'system', 'popen', 'urlopen', 'getattr', 'setattr', 'globals', 'locals'):
            calls[name + (' (a name)' if isinstance(f, ast.Name) else ' (an attribute, as in re.compile)')] += 1
print('calls worth a look:', dict(calls) or 'none')
imports = sorted({a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)})
print('imports:', ', '.join(imports))
strings = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
shapes = {'task id': r'\bt-[0-9a-f]{10}\b', 'listing id': r'\bp-[0-9a-f]{12}\b', 'world id': r'\bw-[0-9a-f]{6,}\b', 'ss58 key': r'\b5[A-HJ-NP-Za-km-z1-9]{47}\b',
          'uuid': r'\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b'}
print('strings shaped like an identity: ' + ', '.join(f'{k} {sum(bool(re.search(rx, s)) for s in strings)}' for k, rx in shapes.items()))
names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)} | {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
for word in ('sasu', 'xing', 'cairn', 'fork', 'wesley', 'kevin', 'anthony', 'emerald', 'ridge', 'briefing', 'v17', 'v18', 'race 5', 'oro-bench', 'qualifying', 'validator'):
    in_strings = [s for s in strings if re.search(r'\b' + re.escape(word), s, re.I)]
    in_names = sorted(n for n in names if word in n.lower())
    if in_strings or in_names:
        print(f"   '{word}': {len(in_strings)} strings; identifiers {in_names}")
