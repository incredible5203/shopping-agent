"""Does a fork build hold a function or a long paragraph that the team wrote and that also stands in another of
the team's files not yet public? (AGENTS.md, fork rule 3, binding check 2, and rule 10 between forks.)

A function is "the team's" here when the build has it and the build's public source does not. Functions are
compared as syntax trees with docstrings left out, once with their names and once by arguments and body alone.
Paragraphs are the lines of every string constant, whitespace folded, of 120 characters or more. The files are
read as text; nothing is executed. The builder's own check (forks/team_check.py with the public agents set
apart) is the binding one; this repeats it by another route for one other file.

usage: python3 -I -B team_overlap.py BUILD PUBLIC_SOURCE OTHER_TEAM_FILE [EARLIER_VERSION_OF_THE_BUILD]
"""
import ast
import re
import sys

sys.dont_write_bytecode = True


def read(path):
    tree = ast.parse(open(path).read())
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], 'value', None), ast.Constant) and isinstance(body[0].value.value, str):
                node.body = body[1:] or [ast.Pass()]
    named, bodies = {}, {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            named.setdefault(ast.dump(node), node.name)
            bodies.setdefault((ast.dump(node.args), ast.dump(ast.Module(node.body, []))), node.name)
    paras = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            for line in node.value.split('\n'):
                line = ' '.join(line.split())
                if len(line) >= 120:
                    paras.add(line)
    return named, bodies, paras


build, source, other = (read(p) for p in sys.argv[1:4])
print(f'build {sys.argv[1]}: {len(build[0])} functions, {len(build[2])} long paragraphs; public source {sys.argv[2]}: {len(source[0])} functions; other file {sys.argv[3]}: {len(other[0])} functions')
for label, k in (('with their names', 0), ('by arguments and body', 1)):
    shared = set(build[k]) & set(other[k])
    ours = shared - set(source[k])
    print(f'functions the build shares with the other file, {label}: {len(shared)}; of them not in the public source: {len(ours)} {sorted(build[k][d] for d in ours)}')
shared = build[2] & other[2]
print(f'long paragraphs shared: {len(shared)}; of them not in the public source: {len(shared - source[2])}')
if len(sys.argv) > 4:
    earlier = read(sys.argv[4])
    new = set(build[1]) - set(earlier[1])
    print(f'functions new or changed against {sys.argv[4]}: {len(new)} ({", ".join(sorted(build[1][d] for d in new))}); of them in the other file: {len(new & set(other[1]))}')
    print(f'long paragraphs new against it: {len(build[2] - earlier[2])}; of them in the other file: {len((build[2] - earlier[2]) & other[2])}')
print('RESULT: ' + ('no function or paragraph of the team is shared' if not (set(build[1]) & set(other[1])) - set(source[1]) and not (build[2] & other[2]) - source[2] else 'SHARED TEAM CODE OR TEXT FOUND'))
