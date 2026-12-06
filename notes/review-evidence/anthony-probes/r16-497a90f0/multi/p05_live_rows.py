"""P05 - replay of the two live search-only episodes with the exact released listings rows.
World search returns the released observation for each released query (count_count, further, 4 rows) and zero rows for
the long phrases that returned zero live. detail_product facts are invented (never observed live for these ids).
Contract variants (honest except where stated): A correct records mapping (requires knowing live result keys at compile
time); B detail action omitted (team mechanism 3); C search rows path wrong (['results']); D search records omitted;
E no title/category paths; Cz/Cn = C with a first query returning zero/some rows (matched pair); T only title path
guessed ['title']; G compile-time TF6-style guesses (rows results, product_id, title, in_stock) for search AND
detail; H as G with id/name guessed right. The scripted relate answers every record_binding_request honestly with the
actual live keys (rows listings_set, id, name, price, stock_ok).
Target live sequences: cola  = find_goods(cola) find_goods(I want a cola) STOP
                       dining = find_goods(<long>) find_goods(dining room set) find_goods(something from dining room sets) find_goods(solid) STOP"""
import sys, json, copy, glob
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import lw

FB = '/work/_tensor/oro/private/oro/notes/submissions/primary-v19-4520891/zero-score-analysis/raw/win/feedback/'
LIVE = {}
for f in ['e826b74d-1504-449e-a8d0-8f7c89dc9023', 'cbaf276a-c578-4358-b06b-1f145a0bdf35']:
    d = json.load(open(FB + f + '.json'))['response']
    LIVE[d['task_id']] = [(c['args']['free_search_for'], c['observation']) for s in d['interaction'] for c in s['calls']]


class ReplayWorld(lw.LiveWorld):
    def __init__(self, query, task, facts, **kw):
        self.replay = {qq.casefold(): obs for qq, obs in LIVE[task]}
        rows = {r['id']: r for _, obs in LIVE[task] for r in obs['listings_set']}
        products = [{**r, 'facts': copy.deepcopy(facts)} for r in rows.values()]
        super().__init__(query, products, **kw)

    def handle(self, name, a):
        if name == 'find_goods':
            obs = self.replay.get(str(a.get('free_search_for', '')).casefold())
            if obs is not None:
                return copy.deepcopy(obs)
            words = str(a.get('free_search_for', '')).split()
            return copy.deepcopy(self.replay['cola' if 'cola' in self.replay else 'dining room set']) if len(words) == 1 else {'count_count': 0, 'further': None, 'listings_set': []}
        return super().handle(name, a)


CASES = {'t-3254025544': ('cola_single_live', {'pack type': 'single pack'}),
         't-6d9462687c': ('dining_solid_live', {'table base': 'solid'})}


def mutate(c, v):
    c = copy.deepcopy(c)
    s = next(a for a in c['actions'] if a['role'] == 'search')
    if v == 'B':
        c['actions'] = [a for a in c['actions'] if a['role'] not in ('detail',)]
    elif v == 'C':
        s['records']['rows'] = ['results']
    elif v == 'D':
        s.pop('records')
    elif v == 'E':
        for k in ('title', 'category'):
            s['records'].pop(k)
    elif v == 'G':  # compile-time guess of result keys (the model has seen no observation yet): TF6-style names
        s['records'] = {'rows': ['results'], 'id': ['product_id'], 'title': ['title'], 'price': ['price'], 'stock': ['in_stock']}
        d = next(a for a in c['actions'] if a['role'] == 'detail')
        d['records'] = {'rows': [], 'id': ['product_id'], 'title': ['title'], 'attributes': ['facts'], 'price': ['price'], 'stock': ['in_stock']}
    elif v == 'T':  # only the title path guessed wrong (rows/id/price/stock right) - isolates the title->name witness rule
        s['records']['title'] = ['title']
        d = next(a for a in c['actions'] if a['role'] == 'detail')
        d['records']['title'] = ['title']
    elif v in ('Cz', 'Cn'):  # C (rows path wrong) with the FIRST query forced to return zero rows (Cz) / some rows (Cn)
        s['records']['rows'] = ['results']
        s['args']['free_search_for'] = {'Cz': 'single pack cola on shelf', 'Cn': 'dining room set'}[v] if c['items'][0]['kind'] == 'cola' or v == 'Cn' else s['args']['free_search_for']
        if c['items'][0]['kind'] != 'cola' and v == 'Cz':
            s['args']['free_search_for'] = 'dining room set solid table base on shelf'
        if c['items'][0]['kind'] == 'cola' and v == 'Cn':
            s['args']['free_search_for'] = 'cola'
    elif v == 'H':  # as G but the guess happens to use 'id' and 'name'
        s['records'] = {'rows': ['results'], 'id': ['id'], 'title': ['name'], 'price': ['price'], 'stock': ['in_stock']}
        d = next(a for a in c['actions'] if a['role'] == 'detail')
        d['records'] = {'rows': [], 'id': ['id'], 'title': ['name'], 'attributes': ['facts'], 'price': ['price'], 'stock': ['in_stock']}
    return c


print('live sequences:', {k: [qq for qq, _ in v] for k, v in LIVE.items()})
for task, (g, facts) in CASES.items():
    query = lw.q(task)
    for search in ['plain', 'cents']:
        for v in ['A', 'B', 'C', 'Cz', 'Cn', 'D', 'E', 'G', 'H', 'T']:
            for label, eng in lw.ENGINES:
                tools = lw.make_tools(search=search)
                base = lw.contract(g, tools, unit_cents=(search == 'cents'))
                if task == 't-6d9462687c':  # the live model's first query
                    next(a for a in base['actions'] if a['role'] == 'search')['args']['free_search_for'] = 'dining room set solid table base on shelf'
                w = ReplayWorld(query, task, facts, tools=tools)
                r = lw.run(eng, w, lw.compiler(mutate(base, v)))
                lw.line(f'{label} {task} search={search} V{v}', r)
