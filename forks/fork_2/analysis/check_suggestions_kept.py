"""Would the final check's targeted listings still show the listings its past suggestions put into final orders?

For every recorded fork_2 check under a cheapest rule that said ok=false and named a listing the final order then took,
the check's state is rebuilt offline (the brief's items and requirements; per-item pick rules as a per-item brief would
read them, from each goal's own text; the listings the trace names, with their replica records; the cart the check
judged), and the given source builds the check prompt for that cart. Each taken listing is reported as kept in the
targeted block or not.

Usage: python3 -I check_suggestions_kept.py AGENT_PATH
"""
import gzip, json, re, runpy, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'forks/fork_1')); sys.path.insert(0, str(ROOT / 'tests'))
import replica_basket as RB
lib = runpy.run_path(str(ROOT / 'forks/fork_2/checks/finish.py'), run_name='lib')
m, client = lib['load'](sys.argv[1])
records = {json.loads(l)['detail']['id']: json.loads(l)['detail'] for l in gzip.open(ROOT / 'notes/qualifying-replica/data/catalogue.jsonl.gz') if json.loads(l).get('detail')}
tasks = json.load(gzip.open(ROOT / 'notes/qualifying-replica/data/tasks.json.gz'))
store = RB.RW.Store.get()
CHEAP = re.compile(r'cheapest|lowest price|least expensive', re.I); IDS = re.compile(r'p-[0-9a-f]{12}')
tools = [{'type': 'function', 'function': {'name': n, 'description': n, 'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in lib['TOOLS']]
for folder in sorted((ROOT / 'forks/fork_2/eval').glob('run*')):
    if not (folder / 'plan.json').exists() or not (folder / 'episodes.jsonl').exists():
        continue
    slots = {s for s, (p, _) in json.load(open(folder / 'plan.json'))['artifacts'].items() if p == 'forks/fork_2/agent.py'}
    for line in open(folder / 'episodes.jsonl'):
        e = json.loads(line)
        tp = folder / 'events' / f"{e['slot']}-{e['task']}.json"
        if e['slot'] not in slots or not tp.exists():
            continue
        trace = json.load(open(tp)); brief = next((x['brief'] for x in trace if isinstance(x, dict) and x.get('kind') == 'brief'), {})
        if (brief.get('pick') or 'any') != 'cheapest':
            continue
        final = {l['id'] for o in (e.get('orders') or [])[-1:] for l in o.get('lines') or []}
        for x in trace:
            if not isinstance(x, dict) or x.get('kind') != 'check' or not isinstance(x.get('got'), dict) or x['got'].get('ok') is not False:
                continue
            took = [str(b) for b in x['got'].get('better') or [] if str(b) in final]
            if not took:
                continue
            goals = e['task'].split('+'); aisles = {RB.aisle_of(g, store): g for g in goals}
            listings = [records[i] for i in set(IDS.findall(json.dumps(trace))) if i in records]
            items = []
            for entry in brief.get('items') or []:
                words = set(str(entry.get('name', '')).lower().split())
                aisle = max(aisles, key=lambda a: len(words & set(a.lower().split())) + (str(entry.get('shelf', '')).lower() == a.lower()) * 3)
                items.append((str(entry.get('name') or aisle), aisle, int(entry.get('quantity') or 1), [str(v) for v in entry.get('musts') or []], aisles[aisle]))
            st = lib['Store']({r['id']: {'price': r.get('price') or 0} for r in listings}); client.handler = st.respond
            ep = m.Loom({'environment': {'policy_view': {'query': 'x', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
            ep.no_credit = True; ep.roles = dict(lib['ROLES'])
            ep.brief = {'roles': dict(lib['ROLES']), 'pick': 'cheapest', 'process': []}
            ep.items = [m.Item(n, a, q, mu) for n, a, q, mu, _ in items]
            if len(items) > 1:
                for it, (_, _, _, _, g) in zip(ep.items, items):
                    it.pick = 'cheapest' if CHEAP.search(tasks[g]['goal_text']) else 'any'
            ep.price_key, ep.stock_key = 'price', 'stock_ok'
            ep.absorb({'results': [{k: r.get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for r in listings]})
            for r in listings: ep.absorb(dict(r))
            cart = [i for i in x['cart'] if i in ep.full]
            _, prompt = ep.check_prompt(False, cart)
            block = prompt.split('OTHER LISTINGS THAT COULD CHANGE THE VERDICT')[-1] if 'OTHER LISTINGS THAT COULD CHANGE THE VERDICT' in prompt else ''
            for t in took:
                print(folder.name[:5], e['task'][:26], t, 'kept in the new block' if t in block else 'NOT in the new block', '| items', [it.pick for it in ep.items])
