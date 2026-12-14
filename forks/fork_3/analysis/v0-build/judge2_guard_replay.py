"""Judge 2 of fork_3 v0 (fork3-plan.md, section 7): the guard, offline, on M0's own call logs.

M0 ran XING v2 unmodified on the replica with every call logged (cost, model, request). This script loads the fork
file with a stub proxy client (nothing is sent anywhere) and puts each logged call, in order, to the fork's own guard:
`_spend_kind` on the call's messages, `_spend_fits` on the spend so far, and `_spend_note` after it, exactly as
`think` does. The request reading's reply gives the number of goals (rule 2a) and the steps due (rule 4).

An episode is followed up to the first call the guard would not admit, since it would go on differently after it.
Read: which episodes are touched and by which call; the spend at that point; and whether any episode, followed so
far, ends above the ceiling by more than the estimate of its last admitted call (the plan's bar).

Usage (repository root): python3 -I -B forks/fork_3/analysis/v0-build/judge2_guard_replay.py RUN_ROOT [RUN_ROOT ...]
"""
import collections
import glob
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[4]
AGENT = ROOT / 'forks/fork_3/agent.py'


def load():
    stub = Path(tempfile.mkdtemp())
    (stub / 'src' / 'agent').mkdir(parents=True)
    (stub / 'src' / '__init__.py').write_text('')
    (stub / 'src' / 'agent' / '__init__.py').write_text('')
    (stub / 'src' / 'agent' / 'proxy_client.py').write_text('class ProxyClient:\n    def __init__(self, *a, **k):\n        pass\n')
    sys.path.insert(0, str(stub))
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location('fork3_guard', AGENT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def brief_of(rows, m):
    for r in rows:
        msgs = (r.get('request') or {}).get('messages') or []
        if m._spend_kind(msgs) == 'brief':
            content = (((r.get('response') or {}).get('choices') or [{}])[0].get('message') or {}).get('content')
            try:
                return json.loads(content)
            except (TypeError, ValueError):
                return {}
    return {}


def main():
    m = load()
    ceiling = m.SPEND_CEILING
    touched = collections.Counter()
    first = collections.Counter()
    worst = []
    episodes = 0
    lines = []
    for root in sys.argv[1:]:
        for run in sorted(glob.glob(os.path.join(root, '*-s[0-9]*/'))):
            log = os.path.join(run, 'calls.jsonl')
            if not os.path.exists(log):
                continue
            cell = os.path.basename(run.rstrip('/')).split('-')[0]
            by = collections.defaultdict(list)
            for line in open(log):
                r = json.loads(line)
                by[r['episode']].append(r)
            for ep, rows in sorted(by.items()):
                if any(r.get('status') in (402, 403) for r in rows) or not sum(r.get('cost') or 0 for r in rows):
                    continue
                episodes += 1
                brief = brief_of(rows, m)
                items = brief.get('items') if isinstance(brief.get('items'), list) else []
                process = [p for p in (brief.get('process') or []) if isinstance(p, dict)]
                obj = SimpleNamespace(cost=0.0, items=list(items) or [None], process=process)
                stopped = None
                last_guess = 0.0
                for r in rows:
                    kind = m._spend_kind((r.get('request') or {}).get('messages') or [])
                    model = r.get('model') or ''
                    guess = m._spend_guess(obj, kind, model)
                    if not m._spend_fits(obj, kind, model):
                        stopped = (kind or 'other', 'heavy' if model == m.HEAVY else 'light', round(obj.cost, 4))
                        break
                    cost = r.get('cost') or 0.0
                    obj.cost += cost
                    m._spend_note(obj, kind, model, cost)
                    last_guess = guess
                shape = 'one item' if len(items) <= 1 else f'{len(items)} goals'
                if stopped:
                    touched[shape] += 1
                    first[stopped[:2]] += 1
                    lines.append(f'   {cell:3s} {ep:40s} {shape:8s} first call not admitted: {stopped[0]} ({stopped[1]}) at ${stopped[2]:.4f}')
                over = obj.cost - ceiling
                worst.append((over - last_guess, over, ep, cell))
    print(f'fork file {AGENT.relative_to(ROOT)}; ceiling ${ceiling:.4f}; whole episodes read: {episodes}')
    print(f'episodes touched (the guard would not admit some call): {sum(touched.values())}; by shape {dict(sorted(touched.items()))}')
    print(f'the first call not admitted, by kind and model: {dict(first.most_common())}')
    worst.sort(reverse=True)
    beyond = [w for w in worst if w[0] > 1e-12]
    print(f'largest spend above the ceiling, followed up to the first call not admitted: ${max(w[1] for w in worst):.4f}')
    print(f'episodes above the ceiling by more than the estimate of their last admitted call: {len(beyond)}  -> {"PASS" if not beyond else "FAIL"}')
    for w in beyond[:10]:
        print('   ', w)
    print('touched episodes:')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
