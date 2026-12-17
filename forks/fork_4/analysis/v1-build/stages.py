"""Reproduce the v1 interventions from two pinned fork copies and the diagnostic line ranges."""
import ast
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tokenize

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cost
from offline import HERE, FORK, load, check

CANDIDATE = '1667a461cc897cc57cf0a4e6cfd0ada4babad95a765090eee09068a4d3105a75'
STRIPPED = 'ff0575e3c81114ea448f341e62dfaf7d2cd7a32940be382ce9b173641f6e44fd'


def clean(source):
    tree = ast.parse(source)
    lines = source.splitlines(True)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if ast.get_docstring(node, clean=False) is not None:
                doc = node.body.pop(0)
                for i in range(doc.lineno - 1, doc.end_lineno):
                    lines[i] = ''
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.COMMENT:
            n, col = token.start
            row = lines[n - 1][:col].rstrip()
            lines[n - 1] = row + '\n' if row else ''
    result = ''.join(lines)
    assert ast.dump(tree) == ast.dump(ast.parse(result))
    return result


def sources(tmp):
    old, new = FORK/'agent_v0.py', FORK/'dist/agent.py'
    assert sha256(old.read_bytes()).hexdigest() == check.SHA256
    assert sha256(new.read_bytes()).hexdigest() == CANDIDATE
    paths = {'v0': old, 'F': new}
    texts = {'v1': new.read_text().splitlines(True)}

    def put(label, data, digest):
        assert sha256(data.encode()).hexdigest() == digest
        path = tmp/(label + '.py')
        path.write_text(data)
        texts[label] = data.splitlines(True)
        paths[label] = path

    put('A', clean(old.read_text()), STRIPPED)
    for label, spec in json.loads((HERE/'stage-inputs.json').read_bytes()).items():
        parts = []
        for span in spec['lines']:
            if isinstance(span, str):
                parts.append(span)
            else:
                peer, first, last = span
                assert 1 <= first <= last <= len(texts[peer])
                parts.extend(texts[peer][first-1:last])
        put(label, ''.join(parts), spec['sha256'])
    return paths


def dispatch(path):
    a = cost.a = cost.measure.A = load(path)
    a.time = cost.measure.Clock()
    a._PACE.at = 0
    matrix = []
    for initial in (0, cost.CAP-5300, cost.CAP-1, cost.CAP):
        for route in ('loop', 'approval'):
            q, w = cost.setup(start=initial, approval=True)
            w.script.clear()
            if route == 'approval':
                q.finish()
            else:
                q.turns(1, q.limits.spend_hard)
            assert all('crash' not in t['kind'] for t in q.trace)
            matrix.append(dict(start_us=initial, route=route, models=len(w.inferences),
                               actions=w.actions, final_us=cost.paid(q)))
    return matrix


def panel(path):
    def observe(name, option):
        raw = subprocess.check_output([sys.executable, '-IB', str(HERE/(name+'.py')), str(path), option])
        data = json.loads(raw)
        assert data.get('source_sha256', data.get('sha256')) == digest
        return data

    digest = sha256(path.read_bytes()).hexdigest()
    o = observe('orders', '--diagnose')
    interviews = observe('interview', '--observe')['episodes']
    full = [r for r in o['rows'] if r['group'] != 'seeded']
    assert len(full) == 60 and len(interviews) == 13
    requests = Counter()
    for r in full:
        requests[r['mode']] += r['model_requests']
    orders = dict(**o['counts'], controls=sum(o['controls'].values()),
                  repaired=sum(r['corrected'] for r in full),
                  unsafe=sum('checkout' in r['calls'] and not (r['positive'] or r['corrected']) for r in full),
                  finished=sum(bool(r['finished']) for r in full),
                  actions=sum(len(r['calls']) for r in full), models=sum(requests.values()), by_mode=dict(requests))
    valid = [r['approved'] and r['answer_before_choice'] and r['ordered'] for r in interviews]
    calls = sum((Counter(r['by_kind']) for r in interviews), Counter())
    assert sum(calls.values()) == sum(r['model_requests'] for r in interviews)
    questions = dict(completed=sum(valid), answered=sum(r['answer_before_choice'] for r in interviews),
                     ordered=sum(r['ordered'] for r in interviews),
                     misses=[i for i, ok in enumerate(valid, 1) if not ok],
                     approvals={r['order']:r['approved'] for r in interviews if r['order']},
                     reads=sum(r['reads'] for r in interviews),
                     models=sum(calls.values()), by_kind=dict(sorted(calls.items())),
                     reported_calls=sum(r['model_calls'] for r in interviews))
    def events(row):
        asks = iter(row['questions'])
        return [next(asks) if action == 'ask' else action for action in row['actions']]
    return (dict(sha256=digest, bytes=path.stat().st_size, orders=orders, interviews=questions),
            [(r['ok'], r['calls']) for r in o['rows']],
            [(ok, events(r)) for ok, r in zip(valid, interviews)])


def transition(before, after):
    delta = Counter(kept=0, gained=0, lost=0, unresolved=0)
    changes = []
    for num, ((prior, xs), (now, ys)) in enumerate(zip(before, after, strict=True), 1):
        delta['gained' if now else 'unresolved'] += int(not prior)
        delta['kept' if now else 'lost'] += int(prior)
        if xs != ys:
            index = next(i for i in range(max(len(xs),len(ys))) if xs[i:i+1] != ys[i:i+1])
            changes.append([num, index+1, *[next(iter(seq[index:index+1]), None) for seq in (xs,ys)]])
    return dict(counts=dict(sorted(delta.items())), first_difference=changes)


def compare(paths):
    results = {k:panel(paths[k]) for k in ('v0','A','B','C','D','E','F','without_D','without_E')}
    assert results['v0'][1:] == results['A'][1:]
    pairs = {}
    for previous, stage in [('v0','A'),('A','B'),('B','C'),('C','D'),('D','E'),('E','F'),
                            ('without_D','F'),('without_E','F'),('v0','F')]:
        p, q = results[previous], results[stage]
        pairs[previous+' -> '+stage] = dict(orders=transition(p[1],q[1]), interview=transition(p[2],q[2]))
    for k in ('C','D','E','F','without_D','without_E'):
        orders = results[k][0]['orders']
        assert orders['unsafe'] == 0 and orders['positive'] == 18 and orders['finished'] == 60
    assert results['F'][0]['interviews']['completed'] == 13
    money = {k:dispatch(paths[k]) for k in ('D','E','without_E','F')}
    for k in ('E','F'):
        assert all(not r['models'] for r in money[k] if r['start_us'] >= cost.CAP-1)
        assert all(r['actions'] == ['ask','checkout'] for r in money[k][:4] if r['route']=='approval')
    return dict(stages={k:v[0] for k,v in results.items()}, comparisons=pairs, money=money)


if __name__ == '__main__':
    root = Path('/tmp/oro-f4-v1')
    root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        print(json.dumps(compare(sources(Path(tmp))), indent=2))
