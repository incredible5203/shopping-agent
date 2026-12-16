"""Generate one deletion-only offline arm without modifying the source.

Usage from private/oro: python3 -IB deletion_trial.py forks/fork_2/agent.py /tmp/local-arm.py
The output path must be new. The source must have the v23 development hash.
"""
from pathlib import Path
from hashlib import sha256
import ast
import json
import sys


def arm(raw):
    assert sha256(raw).hexdigest() == '3eb3572b7d6ec76730a0ffa916c86b396a4196a082ca17a59668622ec105dda9'
    lines = raw.decode('utf-8').splitlines(keepends=True)
    tree = ast.parse(raw)
    methods = {'Request.line_money_unit', 'Interview.groups_for', 'Interview.ask_group'}
    constants = {'QUESTION_FIRST', 'PROBE_LABELS', 'MIX_LABELS'}
    fields = {'_Limits.wide_msgs', '_Limits.follow_keep', '_EnvLane.deadline'}
    drops = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in constants:
                drops[name] = node
        if not isinstance(node, ast.ClassDef):
            continue
        for fn in node.body:
            if not isinstance(fn, ast.FunctionDef):
                continue
            key = node.name + '.' + fn.name
            if key in methods:
                assert not fn.decorator_list
                drops[key] = fn
            if fn.name in ('__init__', 'set_routine_steps'):
                for stmt in fn.body:
                    if not isinstance(stmt, ast.Assign) or not isinstance(stmt.targets[0], ast.Attribute):
                        continue
                    key = node.name + '.' + stmt.targets[0].attr
                    if key in fields:
                        assert isinstance(stmt.value, (ast.Name, ast.Constant))
                        drops[key] = stmt
    assert set(drops) == methods | constants | fields, (methods | constants | fields) - set(drops)
    cuts = set()
    rows = []
    for key, node in drops.items():
        cuts.update(range(node.lineno, node.end_lineno + 1))
        removed = ''.join(lines[node.lineno-1:node.end_lineno]).encode()
        rows.append(dict(name=key, start=node.lineno, end=node.end_lineno, removed=len(removed)))
    data = ''.join(text for i, text in enumerate(lines, 1) if i not in cuts).encode()
    assert len(data) < 900000
    after = ast.parse(data)
    gone = constants | {key.rsplit('.', 1)[1] for key in fields | methods}
    for node in ast.walk(after):
        if isinstance(node, ast.Attribute):
            assert node.attr not in gone
        if isinstance(node, ast.Name):
            assert node.id not in constants
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            assert node.value not in gone
    return data, rows


if __name__ == '__main__':
    source = Path(sys.argv[1]).read_bytes()
    data, rows = arm(source)
    with Path(sys.argv[2]).open('xb') as handle:
        handle.write(data)
    print(json.dumps(dict(source=sha256(source).hexdigest(), sha256=sha256(data).hexdigest(),
                          bytes=len(data), saved=len(source)-len(data), cuts=rows), indent=2))
