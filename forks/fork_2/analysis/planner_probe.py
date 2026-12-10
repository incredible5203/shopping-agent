"""Paid probe: which properties does a Sasu-line agent's question planner choose for an item, on real model output?

For each qualifying task with a recorded hidden need, each agent source reads the N cheapest listings of the task's
aisle (exact replica detail records; N defaults to 8, about what the agent has opened at its first question). It gets
the task's real goal text, and the item and requirements of paid run 25's plan. Its own `plan_lanes` then runs. The
planner call goes through the paid runner's RealProxy (budget, call log, key check). The planner model's picks and the
resulting lane are compared with the hidden fields. Nothing else in the episode runs.

Usage: python3 -I planner_probe.py --agent NAME=PATH [--agent NAME=PATH ...] --plans PLAN_CALLS_JSONL
       --tasks TASKS_JSON_GZ --catalogue CATALOGUE_JSONL_GZ --out DIR --key-file KEY_FILE [--limit-usd 0.5] [--read 8] [--dry]
"""
import argparse
import collections
import gzip
import importlib.util
import json
from pathlib import Path
import runpy
import sys
import types

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'notes' / 'submissions' / 'r18-paid-eval-2026-12-08'))
import paid_eval as pe  # noqa: E402

pe.r16.APPROVED.add('anthropic/claude-sonnet-5.5')
HOLD = {}


def load(name, path):
    stub = types.ModuleType('src.agent.proxy_client')

    class ProxyClient:
        def __init__(self, **kwargs):
            pass

        def post_verbose(self, route, body):
            if route == '/environment/call':
                return types.SimpleNamespace(data=HOLD['store'].respond(body), error=None)
            return HOLD['proxy'].post_verbose(route, body)
    stub.ProxyClient = ProxyClient
    for part in ('src', 'src.agent'):
        sys.modules.setdefault(part, types.ModuleType(part))
    sys.modules['src.agent.proxy_client'] = stub
    spec = importlib.util.spec_from_file_location(f'planner_probe_{name}', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.time.sleep = lambda seconds: None
    return module


def same(m, label, field):
    a, b = m._spelled(label), m._spelled(field)
    return bool(a) and bool(b) and (m._names(a, b) or m._names(b, a))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--agent', action='append', required=True)
    ap.add_argument('--plans', required=True)
    ap.add_argument('--tasks', required=True)
    ap.add_argument('--catalogue', required=True)
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--key-file', required=True)
    ap.add_argument('--limit-usd', type=float, default=0.5)
    ap.add_argument('--read', type=int, default=8)
    ap.add_argument('--dry', action='store_true')
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    key = Path(args.key_file).read_text().strip()
    budget = pe.Budget(args.limit_usd, 20)
    here = Path(__file__).resolve().parents[1] / 'checks'
    lib = runpy.run_path(str(here / 'finish.py'), run_name='lib')
    vm = runpy.run_path(str(here / 'value_match.py'), run_name='lib')
    plans = vm['plans_of'](args.plans)
    tasks = json.load(gzip.open(args.tasks))
    records = {}
    for line in gzip.open(args.catalogue):
        entry = json.loads(line)
        if entry.get('detail'):
            records[entry['detail']['id']] = entry['detail']
    aisles = collections.defaultdict(list)
    for record in records.values():
        aisles[record.get('aisle_name')].append(record)
    rows, totals = [], collections.Counter()
    for spec in args.agent:
        name, path = spec.split('=', 1)
        m = load(name, path)
        for task, data in sorted(tasks.items()):
            hidden = [h['field'] for h in data.get('hidden_needs') or []]
            if not hidden or task not in plans:
                continue
            labels = {json.loads(k)[0][0] for k in (data['labels'].get('orders') or {}) if len(json.loads(k)) == 1}
            aisle = collections.Counter(records[i]['aisle_name'] for i in labels if i in records).most_common(1)[0][0]
            chosen = sorted(aisles[aisle], key=lambda r: r.get('price') or 0)[:args.read]
            HOLD['store'] = lib['Store']({r['id']: {'price': r.get('price') or 0} for r in chosen})
            HOLD['proxy'] = pe.RealProxy(None, key=key, budget=budget, log=args.out / 'calls.jsonl', episode=f'{name}:{task}', dry=args.dry)
            tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                                       'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in lib['TOOLS']]
            ep = m.Loom({'environment': {'policy_view': {'query': data['goal_text'], 'tools': tools, 'max_steps': 38}, 'binding': {}}})
            ep.roles = dict(lib['ROLES'])
            ep.brief = {'roles': dict(lib['ROLES']), 'pick': 'any', 'process': []}
            item = plans[task]['items'][0]
            ep.items = [m.Item(item['name'], aisle, 1, [x for x in (vm['must'](n) for n in item['needs']) if x])]
            ep.absorb({'results': [{k: r.get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for r in chosen]})
            for r in chosen:
                ep.absorb(dict(r))
            lane = ep.plan_lanes(3).get(1) or []
            entry = next((e for e in reversed(ep.trace) if isinstance(e, dict) and e.get('kind') == 'plan'), {})
            picks = [p.get('label') for p in (entry.get('ask') or []) if isinstance(p, dict) and (p.get('item') in (1, '1', None))]
            hit_pick = any(same(m, picks[0], h) for h in hidden) if picks else False
            hit_two = any(same(m, label, h) for label in lane[:2] for h in hidden)
            totals[(name, 'tasks')] += 1
            totals[(name, 'model first pick')] += hit_pick
            totals[(name, 'lane first two')] += hit_two
            rows.append({'agent': name, 'task': task, 'aisle': aisle, 'hidden': hidden, 'model_picks': picks[:3], 'lane': lane[:3],
                         'hit_model_first': hit_pick, 'hit_lane_two': hit_two, 'calls': HOLD['proxy'].episode_calls,
                         'cost': round(HOLD['proxy'].episode_cost, 6)})
            print(json.dumps(rows[-1]), flush=True)
    for spec in args.agent:
        name = spec.split('=', 1)[0]
        n = totals[(name, 'tasks')]
        print(f"{name}: model's first pick is a hidden field {totals[(name, 'model first pick')]} of {n}; "
              f"lane's first two hold one {totals[(name, 'lane first two')]} of {n}")
    print(json.dumps({'spent_usd': round(budget.spent, 6), 'calls': budget.calls, 'refused_by_limit': budget.refused}))
    (args.out / 'probe.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))


if __name__ == '__main__':
    main()
