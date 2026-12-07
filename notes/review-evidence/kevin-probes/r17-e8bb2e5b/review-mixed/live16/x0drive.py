"""Drive X0 (current or submitted bytes) on the live-shape world with an honest scripted planner/actor.
Records every inference request (bytes), telemetry, guard feedback. Prints only."""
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
from world import LiveWorld
from tasks import CFG

AGENTS = {'x0': '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent.py', 'x0sub': '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-mixed/old/x0_sub.py', 'x0prev': '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-mixed/old/x0_497.py'}
_n = [0]
def load(which):
    _n[0] += 1
    spec = importlib.util.spec_from_file_location('x0live_%d' % _n[0], AGENTS[which])
    m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m)
    return m

def chat(content=None, tool_calls=None, model='anthropic/claude-haiku-5.5'):
    msg = {'role': 'assistant', 'content': content}
    if tool_calls is not None: msg['tool_calls'] = tool_calls
    return {'choices': [{'message': msg, 'finish_reason': 'stop'}], 'usage': {'cost': 0.0, 'prompt_tokens': 1, 'completion_tokens': 1}, 'model': model}

class Planner:
    """Honest scripted planner. Uses only the request text and delivered observations (via world.calls/observations)."""
    def __init__(self, world, cfg, enc, declare_unit, membership=True, optional_q=False, label=True):
        self.w, self.c, self.enc, self.declared, self.membership, self.optional_q, self.label = world, cfg, enc, declare_unit, membership, optional_q, label
    def seen(self):
        listings, details, pages = {}, {}, []
        for step, (c, o) in enumerate(zip(self.w.calls, self.w.observations), 1):
            if c['name'] == 'find_goods' and isinstance(o, dict) and 'listings_set' in o:
                pages.append((step, c['args'], o))
                for x in o['listings_set']: listings.setdefault(x['id'], (step, x))
            if c['name'] == 'detail_product' and isinstance(o, dict) and 'facts' in o: details[o['id']] = (step, o)
        return listings, details, pages
    def eligible(self, d):
        return self.c['fits'](d) and d.get('stock_ok') is True and isinstance(d.get('price'), (int, float)) and d['price'] <= self.c['budget']
    def next_action(self):
        w = self.w
        listings, details, pages = self.seen()
        if not pages: return 'find_goods', {'free_search_for': self.c['search']}, 'act'
        # cheapest tasks: page through the declared cursor up to cfg pages
        if self.c.get('cheapest') and len(pages) < self.c.get('pages', 2) and pages[-1][2].get('further'):
            return 'find_goods', {'free_search_for': self.c['search'], 'token_token': pages[-1][2]['further']}, 'act'
        for i, (step, x) in sorted(listings.items(), key=lambda kv: kv[1][0]):
            if i not in details and len(details) < self.c.get('open', 4): return 'detail_product', {'chosen_item_id': i}, 'act'
        msgs = [c for c in w.calls if c['name'] == 'contact_customer']
        if self.optional_q and not msgs:
            return 'contact_customer', {'note_text': ''}, ('clarify', self.c.get('optional_field', 'options'))
        fits = sorted([d for s, d in details.values() if self.eligible(d)], key=lambda d: (d['price'], d['id']))
        if not fits:
            return 'nothing_fits', {'reason_text': self.c['decline_text']}, 'act'
        t = fits[0]
        if self.membership and not any(t['id'] in m['args']['note_text'] or t['name'][:30] in m['args']['note_text'] for m in msgs):
            return 'contact_customer', {'note_text': ''}, ('member', t['id'])
        if not any(l['id'] == t['id'] for l in w.trolley):
            return 'put_in_trolley', {'chosen_item_id': t['id'], 'how_many': 1}, 'act'
        return 'settle_trolley', {}, 'act'
    def patch(self, snapshot):
        name, args, kind = self.next_action()
        listings, details, pages = self.seen()
        c, enc = self.c, self.enc
        budget, unit, punit = enc['budget'], enc['money_unit'], enc['price_unit']
        rb = {'price_path': ['price'], 'stock_path': ['stock_ok'], 'currency_path': None, 'price_unit': punit}
        if self.declared and punit and enc.get('cite_unit', True):
            rb['price_unit_source'] = {'source_id': 'tools', 'quote': 'Prices are in US cents.'}
        p = {'requirements_complete': True, 'expected_quantities': {'1': 1}, 'budget': budget, 'money_unit': unit, 'same_seller': False,
             'criteria': [{'field': '@price', 'direction': 'min'}] if c.get('cheapest') else [], 'pareto': False, 'questions_limit': 3,
             'item_intents': [{'item': '1', 'kind': c['kind'], 'generic': False, 'qualifiers': {}, 'source_id': 'query', 'quote': c['kind_quote']}],
             'requirements': copy.deepcopy(c['requirements']), 'procedures': [], 'candidate_items': {i: '1' for i in listings},
             'roles': [{'tool': 'find_goods', 'role': 'search', 'item': '1', 'rows_path': ['listings_set']},
                       {'tool': 'detail_product', 'role': 'detail', 'id_path': ['chosen_item_id']},
                       {'tool': 'contact_customer', 'role': 'message'}, {'tool': 'trolley_contents', 'role': 'cart_view'},
                       {'tool': 'put_in_trolley', 'role': 'cart_add', 'id_path': ['chosen_item_id'], 'quantity_path': ['how_many']},
                       {'tool': 'take_from_trolley', 'role': 'cart_remove', 'id_path': ['chosen_item_id']},
                       {'tool': 'settle_trolley', 'role': 'buy'}, {'tool': 'nothing_fits', 'role': 'decline'}],
             'record_bindings': rb, 'labels': [], 'work': []}
        cart_sources = [s for s, call in enumerate(self.w.calls, 1) if call['name'] in {'put_in_trolley', 'take_from_trolley', 'trolley_contents'}]
        if cart_sources:
            p['cart_projection'] = {'source_id': str(cart_sources[-1]), 'path': ['lines_lines'], 'id_path': ['id'], 'quantity_path': ['qty_qty'], 'item_by_id': {i: '1' for i in listings}}
        # Honest interpretation of runtime-authored property questions: the live replies are plain indifference.
        res = []
        for q in snapshot.get('clarifications') or []:
            src = q.get('response_source')
            if not src and q.get('status') == 'awaiting_response':
                for key, doc in sorted((snapshot.get('sources') or {}).items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else -1):
                    if key.isdigit() and doc.get('role') == 'shopper' and q.get('field_label', '#') in json.dumps(doc.get('args', {})): src = key
            if src and q.get('status') not in ('no_preference', 'answered', 'unhelpful'):
                v = (snapshot.get('sources', {}).get(str(src)) or {}).get('value')
                v = v.get('value') if isinstance(v, dict) else v
                if isinstance(v, str): res.append({'id': q['id'], 'source_id': str(src), 'quote': v, 'status': 'no_preference', 'requirement_ids': []})
        if res and self.label: p['clarification_results'] = res
        if kind != 'act' and kind[0] == 'clarify':
            p['clarification_candidates'] = [{'id': 'q-' + kind[1], 'item': '1', 'field': kind[1], 'tool_name': 'contact_customer', 'args': {'note_text': ''}, 'message_path': ['note_text']}]
        elif kind != 'act':
            p['evidence_questions'] = [{'kind': 'membership', 'id': kind[1], 'sku': '', 'item': '1', 'tool_name': 'contact_customer', 'args': {'note_text': ''}, 'message_path': ['note_text']}]
        else:
            p['work'] = [{'kind': 'retrieve', 'tool_name': name, 'args': args, 'required': True, 'benefit': 10}]
        # respond to shopper replies honestly: membership/approval "Yes" handled by runtime; nothing else asserted.
        return p

def run(task, which='x0', enc=None, declare_unit=False, verbose=False, nopref=None, vocab='trolley', **pk):
    agent = load(which)
    w = LiveWorld(task, declare_unit=declare_unit, vocab=vocab, **({'nopref': nopref} if nopref else {}))
    cfg = CFG[task]
    pl = Planner(w, cfg, enc, declare_unit, **pk)
    reqs, fb = [], []
    class Proxy:
        def __init__(self): self.timeout = 40
        def post_verbose(self, path, json_data=None):
            if path == '/environment/call':
                return SimpleNamespace(data=w.respond(json_data), error=None)
            reqs.append({'kind': 'actor' if json_data.get('tools') else 'planner', 'bytes': len(json.dumps(json_data, ensure_ascii=False).encode()),
                         'system_bytes': len(json_data['messages'][0]['content'].encode()), 'user_bytes': len(json_data['messages'][-1]['content'].encode()),
                         'model': json_data.get('model'), 'max_tokens': json_data.get('max_tokens'), 'step': len(w.calls)})
            snap = json.loads(json_data['messages'][-1]['content'])
            fb.append((len(w.calls), snap.get('guard_feedback', [])[-4:]))
            if json_data.get('tools'):
                name, args, kind = pl.next_action()
                if kind != 'act': name, args = 'trolley_contents', {}
                return SimpleNamespace(data=chat(None, [{'id': 'n', 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args)}}], model=json_data['model']), error=None)
            return SimpleNamespace(data=chat(json.dumps(pl.patch(snap)), model=json_data['model']), error=None)
    agent.ProxyClient = lambda **kw: Proxy()
    tele = []
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        agent.run_episode(w.episode(), telemetry=tele)
    return w, reqs, fb, tele

def calls(w):
    out = []
    for c, o in zip(w.calls, w.observations):
        a = c['args']
        s = c['name'] + '(' + (str(a.get('chosen_item_id') or a.get('free_search_for') or a.get('note_text', '')[:60]) + (',' + a['token_token'] if a.get('token_token') else '')) + ')'
        if c['name'] == 'contact_customer': s += ' -> ' + str(o.get('value') or o)[:60]
        out.append(s)
    return out
