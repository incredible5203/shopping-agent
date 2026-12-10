"""Per-goal failure analysis of a paid long-basket run (``fork_eval.py --replica-basket N`` output).

For every basket it prints, per goal:
* the stated requirements (replica rules) against what the request reading (plan trace) wrote down;
* the goal's hidden needs and its verdict;
* each order line: whether the agent had read the listing (detail or comparison) before the order, and what the
  listing states for each stated requirement.
For every basket it also prints each message to the shopper with the reply's kind (pacing, confused, answer), and the
aisle questions asked and answered empty. The read check comes from an exact offline replay of the run's recorded
model output on the agent version that made it (``replica_basket_replay.py``); a replay that diverges is reported.

Usage: python3 -I forks/fork_1/analysis/tools/basket_rca.py RUN_DIR AGENT_PATH
"""
import collections
import glob
import importlib.util
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'forks' / 'fork_1')]
import r20_replica_world as RW  # noqa: E402
import replica_basket as RB  # noqa: E402
import replica_basket_replay as RBR  # noqa: E402
import replay  # noqa: E402

READS = ('open', 'ReadOffer', 'line_up_options', 'MatchUpOptions', 'detail_product', 'contrast_products')
PACING = set(RW.PACING_REPLIES)
run, agent = Path(sys.argv[1]), Path(sys.argv[2])
store = RW.Store.get()
episodes = replay.load_calls(run / 'calls.jsonl')
rates = RBR.model_rates(episodes)


def facts(ident):
    return ((store.catalogue.get(ident) or {}).get('detail') or {}).get('facts') or {}


def replayed(task):
    name = f'rca_{abs(hash((str(agent), task)))}'
    spec = importlib.util.spec_from_file_location(name, agent)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    world = RB.ReplicaBasket(task.split('+'))
    proxy = RBR.BasketProxy(world, episodes[task], rates)
    module.ProxyClient = lambda **kwargs: proxy
    clock = {'t': 1000.0}

    def monotonic():
        clock['t'] += 0.05
        return clock['t']
    module.time = SimpleNamespace(monotonic=monotonic, time=lambda: clock['t'], sleep=lambda s: None)
    module.agent_main(world.episode())
    return world, proxy


def messages(task):
    seen = []
    for row in episodes[task]:
        for message in (row.get('request') or {}).get('messages') or []:
            text = message.get('content') if isinstance(message.get('content'), str) else ''
            i, j = text.find('\nMESSAGE:\n'), text.find('\nREPLY:\n')
            if i < 0 or j < 0:
                continue
            sent, reply = text[i + 10:j].strip(), text[j + 8:].split('\n\n')[0].strip()
            if (sent, reply) not in seen:
                seen.append((sent, reply))
    return seen


summary = collections.Counter()
for task in sorted(episodes):
    events = json.load(open(glob.glob(str(run / 'events' / f'X0-{task}.json'))[0]))
    plan = next((e for e in events if e.get('kind') == 'plan'), {})
    world, proxy = replayed(task)
    verdict = world.basket_verdict()
    read_at = {}
    for step, call in enumerate(world.calls, 1):
        if call.get('name') in READS:
            for ident in re.findall(r'p-[0-9a-f]{12}', json.dumps(call.get('args') or {})):
                read_at.setdefault(ident, step)
    order = world.orders[-1] if world.orders else {}
    print(f'== {task}  (replay diverged at {proxy.diverged}; order at step {order.get("step")}; {verdict["steps"]} steps)')
    for k, goal in enumerate(world.tasks):
        rules = store.tasks[goal]['labels'].get('rules') or {}
        stated = [f"{c['field']} {c['op']} {c['value']!r}" for c in rules.get('constraints') or []]
        hidden = [h['field'] for h in store.tasks[goal]['hidden_needs']]
        category = next((p['category'] for p in verdict['parts'] if p['task'] == goal), None)
        read = (plan.get('needs') or [])[k] if k < len(plan.get('needs') or []) else None
        summary[category] += 1
        print(f'  {goal} {category}: stated {stated}; plan read {read}; hidden {hidden}')
        for line in order.get('lines') or []:
            if RB._row(store, line['id']).get('aisle_name') != world.aisles[k]:
                continue
            said = {c['field']: facts(line['id']).get(c['field'], facts(line['id']).get(c['field'].replace('_', ' ')))
                    for c in rules.get('constraints') or []}
            unread = line['id'] not in read_at
            summary['lines'] += 1
            summary['lines unread at order'] += unread
            print(f"      line {line['id']}: read at step {read_at.get(line['id'])}; listing states {said}")
    for sent, reply in messages(task):
        kind = 'pacing' if any(p in reply for p in PACING) else 'answer'
        summary['messages'] += 1
        summary['pacing replies'] += kind == 'pacing'
        print(f'    message [{kind}] {sent[:150]}')
    aisle = [e for e in events if e.get('kind') == 'aisle']
    summary['aisle questions'] += len(aisle)
    summary['aisle answered empty'] += sum(1 for e in aisle if not e.get('labels'))
print(json.dumps(summary))
