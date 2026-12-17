"""Trace candidate function calls and changed statement lines through the offline v1 panels."""
import ast
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import threading

HERE = Path(__file__).resolve().parent
PANELS = {'orders': [], 'interview': ['--require-duties'], 'cost': [], 'basket': [], 'routes': []}


def observe(subject, panel):
    """Run each test script in a separate interpreter to keep its imports and in-memory proxies isolated."""
    hits = defaultdict(set)
    visits = Counter()
    public = False
    source = str(subject)

    def visit(frame, event, arg):
        nonlocal public
        code = frame.f_code
        if code.co_filename != source:
            return
        name = code.co_qualname.split('.<locals>.')[0]
        if code.co_name == 'agent_main':
            if event == 'call':
                public = True
            elif event == 'return':
                public = False
        key = ('main' if public else 'component', name)
        if event == 'call' and code.co_qualname == name:
            visits[key] += 1
        if event == 'line':
            hits[key].add(frame.f_lineno)
        return visit

    script = HERE / (panel + '.py')
    sys.argv = [str(script), source, *PANELS[panel]]
    stream = io.StringIO()
    try:
        threading.settrace(visit)
        sys.settrace(visit)
        with redirect_stdout(stream):
            runpy.run_path(str(script), run_name='__main__')
    finally:
        sys.settrace(None)
        threading.settrace(None)
    data = json.loads(stream.getvalue())
    measured = data.get('source_sha256', data.get('sha256'))
    assert measured == sha256(subject.read_bytes()).hexdigest()
    return dict(sha256=measured, observations=[[scope, name, visits[scope, name], sorted(lines)]
                                              for (scope, name), lines in sorted(hits.items())])


def statements(fn):
    if fn is None:
        return
    for stmt in ast.walk(fn):
        if stmt is fn or not isinstance(stmt, ast.stmt):
            continue
        parts = []
        for field, value in ast.iter_fields(stmt):
            if field in ('body', 'orelse', 'finalbody', 'handlers'):
                continue
            if isinstance(value, list):
                value = tuple(ast.dump(v) if isinstance(v, ast.AST) else v for v in value)
            elif isinstance(value, ast.AST):
                value = ast.dump(value)
            parts.append((field, value))
        yield repr((type(stmt).__name__,parts)), stmt.lineno


def audit(subject):
    sys.path.insert(0,str(HERE))
    from originality import tree_for, similarity, node_hash, BASELINE, FORK
    old, raw = (FORK/'agent_v0.py').read_bytes(), subject.read_bytes()
    assert sha256(old).hexdigest() == BASELINE
    sha = sha256(raw).hexdigest()
    previous = similarity.functions(tree_for(old))
    functions = similarity.functions(tree_for(raw))
    changes = {}
    for name, fn in sorted(functions.items()):
        before = previous.get(name)
        if before and node_hash(before) == node_hash(fn):
            continue
        previous_rows = Counter(key for key, _ in statements(before))
        added_rows = set()
        for key, row in statements(fn):
            if previous_rows[key] == 0:
                added_rows.add(row)
            else:
                previous_rows[key] -= 1
        changes[name] = dict(added=before is None, definition=fn.lineno, changed_rows=sorted(added_rows),
                             observations={})
    public_episodes = {}
    for panel in PANELS:
        command = [sys.executable,'-IB',str(Path(__file__).resolve()),str(subject),'--panel',panel]
        data = json.loads(subprocess.check_output(command))
        assert data['sha256'] == sha
        public_episodes[panel] = 0
        for scope, name, calls, lines in data['observations']:
            if name == 'agent_main':
                public_episodes[panel] += calls
            if name in changes:
                hits = sorted(set(changes[name]['changed_rows']).intersection(lines))
                changes[name]['observations'][panel + '/' + scope] = dict(calls=calls, changed_rows_hit=hits)
    new = {name for name, r in changes.items() if r['added']}
    hit = {name for name, r in changes.items() if r['observations']}
    main = {name for name, r in changes.items() if any(k.endswith('/main') for k in r['observations'])}
    no_rows = [name for name, r in changes.items() if r['changed_rows'] and r['observations']
               and not any(o['changed_rows_hit'] for o in r['observations'].values())]
    assert sha256(subject.read_bytes()).hexdigest() == sha
    return dict(sha256=sha, reference_sha256=BASELINE, public_entry_episodes=public_episodes,
                scope=['The five checked panels use the local candidate and in-memory mocks. The optional G experiment is excluded.',
                       'Main means code executed during an agent_main call including its workers. Component means a seeded invocation.',
                       'Statement lines use the candidate-only multiset of AST statement headers and simple statements by method. Removed statements have no candidate line.',
                       'A recorded call or line establishes execution. Branch coverage and live outcome quality still require separate evidence.'],
                added=len(new), added_hit=len(new & hit), added_without_calls=sorted(new-hit),
                changed_or_added=len(changes), observed=len(hit), observed_in_main=len(main),
                observed_in_components_only=sorted(hit-main), no_call_observed=sorted(set(changes)-hit),
                observed_without_changed_line_hit=no_rows, functions=changes)


if __name__ == '__main__':
    assert __debug__
    subject = Path(sys.argv[1]).resolve(strict=True)
    if len(sys.argv) == 4 and sys.argv[2] == '--panel':
        print(json.dumps(observe(subject, sys.argv[3])))
    else:
        print(json.dumps(audit(subject), indent=2))
