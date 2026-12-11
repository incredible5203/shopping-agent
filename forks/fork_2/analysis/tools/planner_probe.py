"""Which properties a Sasu-line agent asks about, on request texts whose held-back properties are known (D3, D2).

Paid probe for the agent_v2 plan (Phase 1, P2+P3). It runs the agent's own request reading and interview with real
model calls, on ORO practice-world tasks (opened under AGENTS.md D44) whose subject lists name held-back properties
("points") and decoys. The world code is not executed:
- the agent reads the task's real request text with the practice world's real tool list;
- it is given the first listings (by id, as the practice search orders them) of the set that meets the task's stated
  requirements, as rows and full records, as if it had searched and opened them;
- it then plans and sends its questions; every message gets the same no-preference reply, so the questions show the
  agent's own choice and order, not the effect of earlier reveals.

Model calls go through the paid runner's RealProxy (notes/submissions/r18-paid-eval-2026-12-08/paid_eval.py), which
checks the model allowlist, keeps the spend limit and logs every call without the key.

Per point, the result says whether the plan named it, its position, and how the questions asked it: alone, first in a
stacked question, later in a stacked question, or not at all; and whether a decoy was asked before it in the same
question.

Usage: python3 -I planner_probe.py --agent PATH --pack EXTRACTED_PACK --key-file KEY --out DIR [--tasks ...]
       [--runs 2] [--listings 8] [--limit-usd 0.5] [--dry]
"""
import argparse
import json
import re
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'notes' / 'submissions' / 'r18-paid-eval-2026-12-08'))
import paid_eval as pe  # noqa: E402

sys.path.insert(0, str(ROOT / 'forks' / 'fork_1'))
from fork_eval import SOURCE_MODELS  # noqa: E402  (the paid runner's allowlist for fork sources)
pe.r16.APPROVED.update(SOURCE_MODELS)

LIB = runpy.run_path(str(ROOT / 'forks' / 'fork_2' / 'checks' / 'finish.py'), run_name='lib')
REPLY = "Honestly I'm not picky on that, so choose whatever looks best."


def norm(text):
    return re.sub(r'[^a-z0-9]+', ' ', str(text).lower()).strip()


def question_props(text):
    match = re.search(r'(?:what|which) (.+?) (?:would you like|should|do you)', text.split('?')[0].lower())
    return [norm(p) for p in re.split(r',| or ', match.group(1)) if p.strip()] if match else []


def names(prop, subject):
    a, b = norm(prop), norm(subject)
    return a == b or a in b.split() or b in a or a in b


def run_task(m, pack, task_id, listings, key, budget, log, run, dry=False):
    task = json.load(open(pack / 'tasks' / f'{task_id}.json'))
    answer = json.load(open(pack / 'answers' / f'{task_id}.json'))['answer']['dova'][0]['tufa'][0]
    catalog = run_task.catalog
    params = task['params']['bezifa']
    subjects = [(params['duno'][i], params['ligubo'][i]) for i in range(len(params['duno']))]
    tools = [{'type': 'function', 'function': tool} for tool in json.load(open(pack / 'world' / 'tools.json'))['tools']]
    proxy = pe.RealProxy(None, key=key, budget=budget, log=log, episode=f'{task_id}#{run}', dry=dry)
    m.ProxyClient = lambda **kwargs: proxy
    m._llm = proxy
    if isinstance(getattr(m, '_llm_short', None), dict):
        m._llm_short.clear()
    ep = m.Loom({'environment': {'policy_view': {'query': task['request_text'], 'tools': tools, 'max_steps': 38}, 'binding': {}}})
    ep.no_credit = True
    ep.read_request()
    ids = sorted(set(answer['reza']) | set(answer['lita']))[:listings]
    rows = []
    for i in ids:
        r = catalog[i]
        rows.append({'id': i, 'name': r.get('title'), 'aisle_name': r.get('category'), 'price': r.get('price'), 'stock_ok': r.get('in_stock')})
    ep.price_key, ep.stock_key = 'price', 'stock_ok'
    ep.absorb({'results': rows})
    for i in ids:
        r = catalog[i]
        ep.absorb({'id': i, 'name': r.get('title'), 'aisle_name': r.get('category'), 'price': r.get('price'), 'stock_ok': r.get('in_stock'),
                   'facts': r.get('facts') or {}})
    sent = []

    def send(questions, floor=6):
        out = []
        for number, label, text in questions:
            sent.append(text)
            out.append((number, text, REPLY))
        ep.msg_used += len(out)
        return out
    ep.send = send
    ep.msg_limit = int(ep.brief.get('messages') or 3) if isinstance(ep.brief.get('messages'), int) else 3
    ep.msg_used = 0
    error = None
    try:
        ep.interview()
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'[:200]
    plan = next((e for e in ep.trace if e.get('kind') == 'plan'), {})
    planned = [norm(a.get('label')) for a in (plan.get('ask') or []) if isinstance(a, dict)]
    hints = {norm(a.get('label')): a.get('hint') for a in (plan.get('ask') or []) if isinstance(a, dict) and a.get('hint')}
    points = []
    for subject, point in subjects:
        if point < 0:
            continue
        pos = next((k + 1 for k, p in enumerate(planned) if names(p, subject)), None)
        how, decoy_before = 'not asked', False
        for text in sent:
            props = question_props(text)
            hit = next((k for k, p in enumerate(props) if names(p, subject)), None)
            if hit is None:
                continue
            how = 'alone' if len(props) == 1 else ('first of several' if hit == 0 else 'later in a stacked question')
            decoy_before = any(names(p, s) for p in props[:hit] for s, q in subjects if q < 0)
            if how == 'alone':
                break
        points.append({'point': subject, 'plan_position': pos, 'hinted': any(names(k, subject) for k in hints), 'asked': how,
                       'decoy_before': decoy_before})
    return {'task': task_id, 'run': run, 'items': [i.name for i in ep.items], 'messages': ep.msg_limit, 'planned': planned,
            'hints': hints, 'questions': sent, 'points': points, 'decoys': [s for s, q in subjects if q < 0],
            'cost': round(proxy.episode_cost, 5), 'error': error,
            'roles': dict(ep.roles), 'trace': json.loads(json.dumps([e for e in ep.trace if e.get('kind') not in ('calls',)][-30:], default=str))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--agent', required=True)
    ap.add_argument('--pack', required=True, type=Path)
    ap.add_argument('--key-file', required=True)
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--tasks', nargs='*')
    ap.add_argument('--runs', type=int, default=2)
    ap.add_argument('--listings', type=int, default=8)
    ap.add_argument('--limit-usd', type=float, default=0.5)
    ap.add_argument('--dry', action='store_true', help='Answer every model call with {} and send nothing.')
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    key = open(args.key_file).read().strip()
    budget = pe.Budget(args.limit_usd, 60)
    m, _client = LIB['load'](args.agent)
    run_task.catalog = {json.loads(line)['id']: json.loads(line) for line in open(args.pack / 'world' / 'catalog.jsonl')}
    tasks = args.tasks or sorted(p.stem for p in (args.pack / 'tasks').glob('*.json')
                                 if any(x >= 0 for x in json.load(open(p))['params']['bezifa']['ligubo']))
    results = []
    for task_id in tasks:
        for run in range(1, args.runs + 1):
            r = run_task(m, args.pack, task_id, args.listings, key, budget, args.out / 'calls.jsonl', run, args.dry)
            results.append(r)
            with open(args.out / 'results.jsonl', 'a') as handle:
                handle.write(json.dumps(r) + '\n')
            print(json.dumps({k: r[k] for k in ('task', 'run', 'points', 'cost', 'error')}), flush=True)
    print('spent', round(budget.spent, 5), 'calls', budget.calls, 'refused', budget.refused)


if __name__ == '__main__':
    main()
