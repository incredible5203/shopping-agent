"""Drive X1 (agent_v1.py) on the live-shape world with an honest scripted interpreter. Prints only."""
import sys, json, copy, types, importlib.util, os, re, io, contextlib
from types import SimpleNamespace
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
for k in ('INFERENCE_PROVIDER', 'SANDBOX_MODEL', 'ORO_MINER_MODEL_PIN'): os.environ.pop(k, None)
for name in ('src', 'src.agent'): sys.modules.setdefault(name, types.ModuleType(name))
pc = types.ModuleType('src.agent.proxy_client')
class _Dummy:
    def __init__(self, **kw): raise RuntimeError('real proxy must not be used')
pc.ProxyClient = _Dummy; sys.modules['src.agent.proxy_client'] = pc
from world import LiveWorld, UNIT
from tasks import CFG

AGENT = os.environ.get('X1_AGENT', '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent_v1.py')
_n = [0]
def load():
    _n[0] += 1
    spec = importlib.util.spec_from_file_location('x1live_%d' % _n[0], AGENT)
    m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m)
    cap = []; orig = m.TransactionWorkflow.__init__
    def init(self, policy): orig(self, policy); cap.append(self)
    m.TransactionWorkflow.__init__ = init; m._captured = cap
    return m

INDIFF = re.compile(r"whichever|won't be fussed|no opinion|happy with whatever|i'm open|surprise me|anything works|leave that open|any option|any of them|no preference", re.I)

class Interp:
    def __init__(self, world, cfg, enc, declared, optional_q=False, membership=True):
        self.w, self.c, self.enc, self.declared, self.optional_q, self.membership = world, cfg, enc, declared, optional_q, membership
    def interfaces(self, tools):
        d = {t['function']['name']: t['function']['description'] for t in self.w.tools}
        pu = {'price_unit': {'value': self.enc['price_unit'], 'quote': UNIT.strip()}} if self.declared and self.enc['price_unit'] and self.enc.get('cite_unit', True) else {}
        rows = [
            {'tool': 'find_goods', 'effect': 'discover', 'quote': d['find_goods'], 'item': '1', 'read': {'rows': ['listings_set'], 'id': ['id'], 'title': ['name'], 'price': ['price'], 'stock': ['stock_ok'], 'category': ['aisle_name'], **pu}},
            {'tool': 'detail_product', 'effect': 'inspect', 'quote': d['detail_product'], 'slots': {'id': ['chosen_item_id']}, 'read': {'rows': [], 'id': ['id'], 'title': ['name'], 'attributes': ['facts'], 'price': ['price'], 'stock': ['stock_ok'], 'category': ['aisle_name'], **pu}},
            {'tool': 'contact_customer', 'effect': 'ask', 'quote': d['contact_customer'], 'slots': {'message': ['note_text']}},
            {'tool': 'trolley_contents', 'effect': 'cart_read', 'quote': d['trolley_contents'], 'read': {'cart_lines': ['lines_lines'], 'id': ['id'], 'quantity': ['qty_qty'], 'cart_price': ['price'], 'cart_stock': ['stock_ok'], 'total': ['grand_total_cost'], **pu}},
            {'tool': 'put_in_trolley', 'effect': 'cart_insert', 'quote': d['put_in_trolley'], 'slots': {'id': ['chosen_item_id'], 'quantity': ['how_many']}, 'read': {'cart_lines': ['lines_lines'], 'id': ['id'], 'quantity': ['qty_qty'], 'cart_price': ['price'], 'cart_stock': ['stock_ok'], 'total': ['grand_total_cost'], **pu}},
            {'tool': 'take_from_trolley', 'effect': 'cart_remove', 'quote': d['take_from_trolley'], 'slots': {'id': ['chosen_item_id']}, 'read': {'cart_lines': ['lines_lines'], 'id': ['id'], 'quantity': ['qty_qty']}},
            {'tool': 'settle_trolley', 'effect': 'purchase', 'quote': d['settle_trolley']},
            {'tool': 'nothing_fits', 'effect': 'decline', 'quote': d['nothing_fits'], 'slots': {'message': ['reason_text']}},
        ]
        return [r for r in rows if r['tool'] in tools]
    def goals(self):
        c = self.c
        tests = {r['id']: {'item': '1', 'field': r['field'], 'op': r['op'], 'value': r['value'], 'hard': True, 'quote': r['quote']} for r in c['requirements']}
        bq = re.search(r'I(?: can spend|\'ve got) %d US cents' % c['budget'], self.w.query)
        g = {'complete': True, 'items': {'1': {'kind': c['kind'], 'generic': False, 'quantity': 1, 'quote': c['kind_quote']}}, 'tests': tests,
             'budget': self.enc['budget'], 'currency': self.enc['money_unit'], 'budget_quote': bq[0] if bq else str(c['budget']),
             'objective': {'kind': 'payable_total', 'quote': 'the cheapest one gets the lead role'} if c.get('cheapest') else {'kind': 'none'},
             'duties': [], 'requires_cart': True, 'questions_limit': 3}
        return g
    def propose(self, snap, request):
        out = {}
        tools = {t['name'] for t in snap['tools']}
        if snap.get('goals') is None:
            out['goals'] = self.goals(); out['interfaces'] = self.interfaces(tools)
        resp = []
        for key, doc in snap['sources'].items():
            if doc.get('role') == 'shopper' and key != 'query' and isinstance(doc.get('value'), str) and doc.get('action'):
                text = doc['value']
                prop = doc.get('response_proposition')
                if INDIFF.search(text) and not prop: kind = 'optional'
                elif text.lower().startswith(('yes', 'yep', 'sure')): kind = 'yes'
                elif text.lower().startswith('no'): kind = 'no'
                elif INDIFF.search(text): kind = 'optional'
                else: kind = 'context'
                resp.append({'source': key, 'call': {'tool': doc['action']['tool'], 'args': doc['action']['args']}, 'proposition': prop,
                             'pieces': [{'range': [0, len(text)], 'text': text, 'type': kind}]})
        if resp: out['responses'] = resp
        out['next'] = self.next(snap, tools)
        return out
    def eligible(self, l):
        a = l.get('attributes') or {}
        d = {'facts': a, 'price': l.get('price'), 'stock_ok': l.get('stock')}
        return l.get('opened') and self.c['fits'](d) and l.get('stock') is True and l.get('price') is not None and float(l['price']) <= self.c['budget']
    def next(self, snap, tools):
        listings, cart, sources = snap['listings'], snap['actual_cart'] or [], snap['sources']
        searches = [d for d in sources.values() if d.get('effect') == 'discover']
        if not searches: return {'tool': 'find_goods', 'args': {'free_search_for': self.c['search']}}
        if self.c.get('cheapest') and len(searches) < self.c.get('pages', 2):
            last = [o for c, o in zip(self.w.calls, self.w.observations) if c['name'] == 'find_goods'][-1]
            if last.get('further'): return {'tool': 'find_goods', 'args': {'free_search_for': self.c['search'], 'token_token': last['further']}}
        opened = [l for l in listings if l.get('opened')]
        for l in listings:
            if not l.get('opened') and len(opened) < self.c.get('open', 4):
                return {'tool': 'detail_product', 'args': {'chosen_item_id': l['id']}}
        asked = [d for d in sources.values() if d.get('effect') == 'ask' or (d.get('action') or {}).get('tool') == 'contact_customer']
        if self.optional_q and not asked:
            return {'tool': 'contact_customer', 'args': {'note_text': self.c['optional_question']}, 'question': {'kind': 'property', 'item': '1', 'field': self.c.get('optional_field', 'options')}, 'optional': True}
        ok = sorted([l for l in listings if self.eligible(l)], key=lambda l: (float(l['price']), l['id']))
        if not ok:
            return {'tool': 'nothing_fits', 'args': {'reason_text': self.c['decline_text']}}
        t = ok[0]; key = [t['id'], t.get('sku', '')]
        line = [{'id': t['id'], 'sku': t.get('sku', ''), 'quantity': 1, 'item': '1'}]
        member_asked = any((d.get('action') or {}).get('question', {}).get('key') == key for d in sources.values())
        if self.membership and not member_asked:
            return {'tool': 'contact_customer', 'args': {'note_text': ''}, 'question': {'kind': 'membership', 'item': '1', 'key': key}}
        if not any(l['id'] == t['id'] for l in cart):
            return {'tool': 'put_in_trolley', 'args': {'chosen_item_id': t['id'], 'how_many': 1}, 'lines': line}
        return {'tool': 'settle_trolley', 'args': {}, 'lines': line}

def run(task, enc, declare_unit=False, nopref=None, vocab='trolley', **kw):
    m = load()
    w = LiveWorld(task, declare_unit=declare_unit, vocab=vocab, **({'nopref': nopref} if nopref else {}))
    it = Interp(w, CFG[task], enc, declare_unit, **kw)
    reqs = []
    class Proxy:
        def __init__(self): self.timeout, self.max_retries = 40, 1
        def post_verbose(self, path, json_data=None):
            if path == '/environment/call':
                return SimpleNamespace(data=w.respond(json_data), error=None)
            reqs.append({'kind': 'interp', 'bytes': len(json.dumps(json_data, ensure_ascii=False).encode()), 'system_bytes': len(json_data['messages'][0]['content'].encode()),
                         'user_bytes': len(json_data['messages'][-1]['content'].encode()), 'step': len(w.calls), 'model': json_data.get('model')})
            snap = json.loads(json_data['messages'][-1]['content'])
            out = it.propose(snap, json_data)
            body = {'choices': [{'message': {'content': json.dumps(out)}, 'finish_reason': 'stop'}], 'model': json_data['model'], 'usage': {'cost': 0.0}}
            return SimpleNamespace(data=body, error=None)
    m.ProxyClient = lambda **k: Proxy()
    log = []
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        m.run_episode(w.episode(), telemetry=log)
    wf = m._captured[-1] if m._captured else None
    return w, reqs, wf, log
