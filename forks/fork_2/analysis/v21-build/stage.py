"""Shared steps of the v21 build scripts (make_b.py, make_a.py, make_c.py, make_d.py, make_f.py); v20-build/stage.py with
the v21 paths (the stage files, the record, the starting point v20).

Each build script reads the previous stage's file, checks its SHA-256 against the record the previous script wrote,
makes its edits inside the units it names (each old text must occur exactly once in that unit), compiles the result,
compares it with its input by syntax tree (the units that differ, are added and are removed must be exactly the ones
the script declares, and no top-level statement may differ), and only then writes its stage file and its record.
Nothing of the agent runs.
"""
import ast
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file() and (p / 'forks' / 'fork_2').is_dir())
FORK = ROOT / 'forks/fork_2'
STAGES = Path('/work/_tensor/oro/local-runs/anthony-2026-12-15/v21-stages')
RECORD = Path(__file__).resolve().parent / 'out' / 'stages.txt'
V20_SHA = '5bd97c54a80a862161c51296d7e0b44e52c813ed8b14dcf699e03772a1986b37'


def units(text):
    out = {}
    for node in ast.parse(text).body:
        if isinstance(node, ast.ClassDef):
            for member in node.body:
                if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out[f'{node.name}.{member.name}'] = member
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out[node.name] = node
    return out


def span(text, name):
    node = units(text)[name]
    start = min([node.lineno] + [d.lineno for d in node.decorator_list])
    return start, node.end_lineno


def edit(text, name, old, new):
    start, end = span(text, name)
    lines = text.split('\n')
    body = '\n'.join(lines[start - 1:end])
    assert body.count(old) == 1, f'{name}: the old text occurs {body.count(old)} times: {old[:70]!r}'
    return '\n'.join(lines[:start - 1] + [body.replace(old, new)] + lines[end:])


def remove(text, name):
    start, end = span(text, name)
    lines = text.split('\n')
    if end < len(lines) and lines[end].strip() == '':
        end += 1
    return '\n'.join(lines[:start - 1] + lines[end:])


def top_level(text):
    return [ast.dump(n, include_attributes=False) for n in ast.parse(text).body if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]


def recorded(stage):
    for line in RECORD.read_text().splitlines():
        name, sha = line.split()
        if name == stage:
            return sha
    raise AssertionError(f'no record of stage {stage}')


def build(stage, source, source_sha, steps, changed, added=(), removed=(), final=False):
    raw = source.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == source_sha, f'{source} is not the expected input'
    old = raw.decode('utf-8', errors='strict')
    text = old
    for kind, name, *rest in steps:
        text = edit(text, name, *rest) if kind == 'edit' else remove(text, name)
    compile(text, stage, 'exec')
    dump = lambda n: ast.dump(n, include_attributes=False)
    before, after = units(old), units(text)
    got_changed = sorted(n for n in after if n in before and dump(after[n]) != dump(before[n]))
    got_added = sorted(set(after) - set(before))
    got_removed = sorted(set(before) - set(after))
    assert got_changed == sorted(changed), f'changed units: {got_changed}'
    assert got_added == sorted(added), f'added units: {got_added}'
    assert got_removed == sorted(removed), f'removed units: {got_removed}'
    assert top_level(old) == top_level(text), 'a top-level statement differs'
    data = text.encode('utf-8')
    sha = hashlib.sha256(data).hexdigest()
    STAGES.mkdir(parents=True, exist_ok=True)
    out = STAGES / f'agent_v21_{stage}.py'
    out.write_bytes(data)
    lines = [l for l in (RECORD.read_text().splitlines() if RECORD.exists() else []) if not l.startswith(stage + ' ')]
    RECORD.write_text('\n'.join(lines + [f'{stage} {sha}']) + '\n')
    print(f'{stage}: input {source.name} ({source_sha[:12]}); units changed {got_changed}; added {got_added}; removed {got_removed}')
    print(f'{stage}: written {out} ({len(data)} bytes, SHA-256 {sha})')
    if final:
        (FORK / 'agent.py').write_bytes(data)
        assert (FORK / 'agent.py').read_bytes() == data
        print(f'{stage}: written forks/fork_2/agent.py ({len(data)} bytes, SHA-256 {sha})')
    return out, sha
