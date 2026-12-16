"""Conservative name and repeated-body inventory. No agent import. Run with a source path."""
import ast
from collections import defaultdict
from hashlib import sha256
from itertools import accumulate
import json
from pathlib import Path
import sys


def inventory(raw):
    tree = ast.parse(raw)
    offsets = list(accumulate([0, *map(len, raw.splitlines(keepends=True))]))
    functions, by_name, bodies = {}, defaultdict(list), defaultdict(list)
    sizes, roots = {}, {'agent_main'}
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            sizes[node.name] = offsets[node.end_lineno-1] + node.end_col_offset - offsets[node.lineno-1]
            for fn in node.body:
                if isinstance(fn, ast.FunctionDef):
                    key = node.name + '.' + fn.name
                    functions[key] = fn
                    by_name[fn.name].append(key)
                    if fn.name in {'__init__', '_state'}:
                        roots.add(key)
        elif isinstance(node, ast.FunctionDef):
            functions[node.name] = node

    def links(parent):
        for node in ast.walk(parent):
            if isinstance(node, ast.Name) and node.id in functions:
                yield node.id
            if isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Load):
                yield from by_name.get(node.attr, ())
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                yield from by_name.get(node.value, ())

    for node in tree.body:
        if not isinstance(node, (ast.ClassDef, ast.FunctionDef)):
            roots.update(links(node))
    live = set()
    while roots:
        key = roots.pop()
        live.add(key)
        roots.update(set(links(functions[key])) - live)

    names, attrs, strings = set(), set(), set()
    writes, params, after_exit = defaultdict(list), [], []
    repeated = defaultdict(list)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            bodies[tuple(ast.dump(s) for s in node.body)].append([node.name, node.lineno])
            loads = {v.id for v in ast.walk(node) if isinstance(v, ast.Name) and isinstance(v.ctx, ast.Load)}
            for arg in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
                if arg.arg not in loads and arg.arg not in {'self', 'cls', '_'}:
                    params.append([node.lineno, node.name, arg.arg])
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            names.add(node.id)
        if isinstance(node, ast.Attribute):
            if isinstance(node.ctx, ast.Load):
                attrs.add(node.attr)
            elif isinstance(node.ctx, ast.Store):
                writes[node.attr].append(node.lineno)
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            strings.add(node.value)
        for _, seq in ast.iter_fields(node):
            if not isinstance(seq, list) or not seq or not isinstance(seq[0], ast.stmt):
                continue
            for i, first in enumerate(seq[:-1]):
                if isinstance(first, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
                    after_exit.append(seq[i+1].lineno)
                for end in range(i+2, min(len(seq), i+10)+1):
                    last = seq[end-1]
                    width = offsets[last.end_lineno-1] + last.end_col_offset - offsets[first.lineno-1] - first.col_offset
                    block = seq[i:end]
                    if any(isinstance(v, (ast.FunctionDef, ast.ClassDef)) for v in block):
                        break
                    if width >= 85:
                        repeated[tuple(ast.dump(v) for v in block)].append(first.lineno)
    constants = {v.targets[0].id: v.lineno for v in tree.body if isinstance(v, ast.Assign)
                 and isinstance(v.targets[0], ast.Name) and v.targets[0].id not in names | strings}
    return dict(sha256=sha256(raw).hexdigest(), bytes=len(raw), class_spans=sizes,
                all_functions=sum(map(len, bodies.values())), equal_bodies=[v for v in bodies.values() if len(v)>1],
                direct_functions=len(functions), conservatively_reachable=len(live),
                unlinked={k: functions[k].lineno for k in sorted(functions.keys()-live)},
                unread_globals=constants, fields_without_explicit_load={k: v for k,v in writes.items() if k not in attrs | strings},
                unread_parameters=sorted(params), after_exit=after_exit,
                repeated_blocks=[dict(lines=sorted(v), statements=len(k)) for k,v in repeated.items() if len(v)>1])


if __name__ == '__main__':
    print(json.dumps(inventory(Path(sys.argv[1]).read_bytes()), indent=2))
