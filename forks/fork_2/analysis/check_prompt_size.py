"""The final check's prompt rebuilt by a source, against the prompt the recorded episode sent.

For each recorded heavy final check of the given paid runs (fork_2 slots), the episode's state is rebuilt offline:
the brief's items and requirements (the episode's trace), each item's pick rule as a per-item brief would read it
(cheapest when the item's own goal text asks for the lowest price, else "any"; single goals keep the brief's rule),
the listings the episode had in view (every listing id its trace and its recorded check prompt name, with their replica
records), and the cart the check judged. The source then builds the check prompt for that cart, and its length is set
against the recorded prompt's. Requirements added later in the episode (answers, chains) are not rebuilt, so the
rebuilt prompts are slightly short of the requirements and points sections; the listings section is the one compared.

Usage: python3 -I check_prompt_size.py AGENT_PATH CATALOGUE_JSONL_GZ TASKS_JSON_GZ EVAL_DIR [EVAL_DIR ...]
"""
import collections
import gzip
import json
import re
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'forks' / 'fork_1'))
sys.path.insert(0, str(ROOT / 'tests'))
import replica_basket as RB  # noqa: E402

CHEAPEST = re.compile(r'cheapest|lowest price|least expensive', re.I)
IDS = re.compile(r'p-[0-9a-f]{12}')


def main():
    lib = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'checks' / 'finish.py'), run_name='lib')
    m, client = lib['load'](sys.argv[1])
    records = {}
    for line in gzip.open(sys.argv[2]):
        entry = json.loads(line)
        if entry.get('detail'):
            records[entry['detail']['id']] = entry['detail']
    tasks = json.load(gzip.open(sys.argv[3]))
    store = RB.RW.Store.get()
    tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                               'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in lib['TOOLS']]
    sizes = collections.defaultdict(lambda: collections.defaultdict(list))
    for folder in map(Path, sys.argv[4:]):
        slots = {s for s, (p, _) in json.load(open(folder / 'plan.json'))['artifacts'].items() if p == 'forks/fork_2/agent.py'}
        sent = {}
        for line in gzip.open(folder / 'calls.jsonl.gz'):
            row = json.loads(line)
            q = row.get('request')
            if row['episode'].split(':')[0] not in slots or not isinstance(q, dict) or 'sonnet' not in str(q.get('model')):
                continue
            text = ''.join(m_.get('content') if isinstance(m_.get('content'), str) else json.dumps(m_.get('content')) for m_ in q.get('messages') or [])
            if text.startswith('You are the last check'):
                sent[row['episode']] = text
        for episode, text in sent.items():
            slot, task = episode.split(':', 1)
            trace = json.load(open(folder / 'events' / f'{slot}-{task}.json'))
            brief = next((e['brief'] for e in trace if isinstance(e, dict) and e.get('kind') == 'brief'), {})
            check = next((e for e in reversed(trace) if isinstance(e, dict) and e.get('kind') == 'check' and e.get('cart')), None)
            if not check:
                continue
            goals = task.split('+')
            aisles = {RB.aisle_of(g, store): g for g in goals}
            seen = set(IDS.findall(json.dumps(trace))) | set(IDS.findall(text))
            listings = [records[i] for i in seen if i in records]
            items = []
            for entry in brief.get('items') or []:
                if not isinstance(entry, dict):
                    continue
                words = set(str(entry.get('name', '')).lower().split())
                aisle = max(aisles, key=lambda a: len(words & set(a.lower().split())) + (str(entry.get('shelf', '')).lower() == a.lower()) * 3)
                items.append((str(entry.get('name') or aisle), aisle, int(entry.get('quantity') or 1), [str(x) for x in entry.get('musts') or []], aisles[aisle]))
            if not items:
                continue
            store_ = lib['Store']({r['id']: {'price': r.get('price') or 0} for r in listings})
            client.handler = store_.respond
            ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
            ep.no_credit = True
            ep.roles = dict(lib['ROLES'])
            ep.request = brief.get('request') or ''
            ep.brief = {'roles': dict(lib['ROLES']), 'pick': brief.get('pick') or 'any', 'process': [], 'budget_scope': brief.get('budget_scope')}
            ep.items = [m.Item(name, aisle, qty, musts) for name, aisle, qty, musts, _ in items]
            if len(items) > 1 and hasattr(ep, 'item_pick'):
                for item, (_, _, _, _, goal) in zip(ep.items, items):
                    item.pick = 'cheapest' if CHEAPEST.search(tasks[goal]['goal_text']) else 'any'
            ep.price_key, ep.stock_key = 'price', 'stock_ok'
            ep.absorb({'results': [{k: r.get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for r in listings]})
            for r in listings:
                ep.absorb(dict(r))
            cart = [i for i in check['cart'] if i in ep.full]
            if not cart:
                continue
            _, built = ep.check_prompt(True, cart)
            size = len(goals)
            sizes[size]['recorded'].append(len(text))
            sizes[size]['rebuilt'].append(len(built))
            for label, prompt in (('recorded', text), ('rebuilt', built)):
                cut = [prompt.find(h) for h in ('OTHER LISTINGS SEEN', 'OTHER LISTINGS THAT COULD CHANGE THE VERDICT') if prompt.find(h) >= 0]
                sizes[size][label + ' listings section'].append(len(prompt) - cut[0] if cut else 0)
    for size, table in sorted(sizes.items()):
        n = len(table['recorded'])
        print(f'{size}-goal episodes, {n} final checks: ' + '; '.join(f'{k} mean {sum(v) / len(v):.0f} chars' for k, v in table.items()))


if __name__ == '__main__':
    main()
