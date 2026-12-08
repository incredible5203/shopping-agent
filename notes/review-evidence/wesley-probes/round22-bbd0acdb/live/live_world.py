"""A live-shaped ORO world (oro.world.contract.8 as seen in the released qualifying traces of 2026-12-06): obfuscated tool
and argument names, `listings_set` search results with integer US-cent prices and no currency field, `detail_product`
records with `facts`, `contact_customer` replies under `value`, `trolley_contents` with `grand_total_cost`/`lines_lines`.
Observed names/shapes come from the released `mind` traces. ASSUMED (never observed): the cart-add, checkout and decline
tools (`put_in_trolley`, `settle_trolley`, `walk_away`), every tool description, and the bootstrap layout around them.
The catalogue replays the real observations of one released episode."""
import copy, json, re
from pathlib import Path
import os
RAW = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5]) / 'notes/submissions/primary-v19-4520891/zero-score-analysis/raw'
def T(name, desc, props, req=()):
    return {'type': 'function', 'function': {'name': name, 'description': desc, 'parameters': {'type': 'object', 'properties': props, 'required': list(req)}}}
TOOLS = [
    T('find_goods', 'Search the store catalogue. Returns matching listings (price in US cents, stock_ok) and a continuation token.', {'free_search_for': {'type': 'string'}, 'token_token': {'type': 'string'}}, ['free_search_for']),
    T('detail_product', 'Open one listing and return its full record, including facts, price in US cents and stock_ok.', {'chosen_item_id': {'type': 'string'}}, ['chosen_item_id']),
    T('contact_customer', 'Send a message to the customer and receive their reply.', {'note_text': {'type': 'string'}}, ['note_text']),
    T('trolley_contents', 'Show the trolley lines and the grand total cost in US cents.', {}, []),
    T('put_in_trolley', 'ASSUMED: add a listing to the trolley.', {'chosen_item_id': {'type': 'string'}, 'how_many': {'type': 'integer', 'minimum': 1}}, ['chosen_item_id', 'how_many']),
    T('settle_trolley', 'ASSUMED: buy everything in the trolley. Ends the session.', {}, []),
    T('walk_away', 'ASSUMED: end the session without buying, with a reason.', {'reason_note': {'type': 'string'}}, ['reason_note']),
]
if os.environ.get('SEARCH_DESC') == 'r16_complete':   # the R16 harness's INVENTED 'complete' description (tests/r16_live_worlds.py)
    TOOLS[0]['function']['description'] = ("Keyword search over the whole store. Every listing whose name, aisle_name or brand contains all the "
        "words of free_search_for is returned, four per page in relevance order. count_count is the total number of matching listings. "
        "To read the next page, call again with the same free_search_for and pass further as token_token; further is null on the last page."
        " Every price and grand_total_cost is an integer number of US cents.")
def episode_obs(episode_result_id):
    f = next(RAW.glob(f'*/feedback/{episode_result_id}.json'))
    d = json.load(open(f))['response']
    searches, details = [], {}
    for st in d['interaction']:
        for c in st.get('calls') or []:
            if c['tool_name'] == 'find_goods': searches.append((c['args'], c['observation']))
            if c['tool_name'] == 'detail_product': details[c['args']['chosen_item_id']] = c['observation']
    return d['task_id'], searches, details
class LiveWorld:
    def __init__(self, goal, episode_result_id, *, shopper=None, max_steps=38):
        self.goal = goal; self.max_steps = max_steps
        self.task, self.searches, self.details = episode_obs(episode_result_id)
        self.shopper = shopper or (lambda text: 'Yes.')
        self.calls, self.envelopes, self.results, self.trolley, self.messages, self.replies = [], [], [], [], [], []
        self.finished = False; self.bought = None
    def episode(self):
        return {'environment': {'binding': {'opaque_episode': 'live-shaped'}, 'policy_view': {'query': self.goal, 'tools': copy.deepcopy(TOOLS), 'opening': None, 'max_steps': self.max_steps, 'finished': False}}}
    def listing(self, pid):
        for _, o in self.searches:
            for row in o.get('listings_set', []):
                if row['id'] == pid: return row
        return self.details.get(pid)
    def observe(self, name, args):
        if name == 'find_goods':
            exact = [o for a, o in self.searches if a.get('free_search_for') == args.get('free_search_for') and a.get('token_token') == args.get('token_token')]
            if exact: return copy.deepcopy(exact[0])
            if args.get('token_token'):
                paged = [o for a, o in self.searches if a.get('token_token') == args.get('token_token')]
                return copy.deepcopy(paged[0]) if paged else {'count_count': 0, 'further': None, 'listings_set': []}
            words = set(re.findall(r'\w+', args.get('free_search_for', '').casefold()))
            first = [s for s in self.searches if not s[0].get('token_token') and s[1].get('listings_set')]
            best = max(first, key=lambda s: len(words & set(re.findall(r'\w+', s[0].get('free_search_for', '').casefold()))))
            return copy.deepcopy(best[1])
        if name == 'detail_product':
            pid = args.get('chosen_item_id'); return copy.deepcopy(self.details.get(pid) or self.listing(pid) or {'error_code': 'unknown_item'})
        if name == 'contact_customer':
            self.messages.append(args.get('note_text', '')); r = self.shopper(args.get('note_text', '')); self.replies.append(r); return {'value': r}
        if name == 'trolley_contents':
            return {'grand_total_cost': sum(l['line_cost'] for l in self.trolley), 'lines_lines': copy.deepcopy(self.trolley)}
        if name == 'put_in_trolley':
            row = self.listing(args.get('chosen_item_id'))
            if not row: return {'error_code': 'unknown_item'}
            n = int(args.get('how_many', 1)); self.trolley.append({'id': row['id'], 'name': row['name'], 'how_many': n, 'line_cost': row['price'] * n})
            return {'grand_total_cost': sum(l['line_cost'] for l in self.trolley), 'lines_lines': copy.deepcopy(self.trolley)}
        if name == 'settle_trolley':
            self.finished = True; self.bought = copy.deepcopy(self.trolley); return {'done': True, 'order_lines': copy.deepcopy(self.trolley)}
        if name == 'walk_away':
            self.finished = True; return {'done': True}
        return {'error_code': 'unknown_tool'}
    def respond(self, envelope):
        step = envelope.get('step', len(self.envelopes) + 1)
        if step <= len(self.envelopes):
            return copy.deepcopy(self.results[step - 1])
        action = envelope['action']; self.envelopes.append(copy.deepcopy(envelope)); self.calls.append(copy.deepcopy(action))
        obs = self.observe(action['name'], action.get('args', {})) if not self.finished else {'error_code': 'finished'}
        if len(self.calls) >= self.max_steps: self.finished = True
        result = {'observation': obs, 'finished': self.finished, 'step': step, 'replayed': False}
        self.results.append(copy.deepcopy(result)); return result
class Proxy:
    """Captures every inference request; `answer(index, payload)` returns the model JSON (dict) or None for an error body."""
    def __init__(self, world, answer):
        self.world, self.answer, self.requests = world, answer, []
    def post(self, path, json_data=None, **kw):
        if path.endswith('/environment/call') or path == '/environment/call':
            return self.world.respond(copy.deepcopy(json_data))
        payload = copy.deepcopy(json_data); self.requests.append(payload)
        value = self.answer(len(self.requests), payload)
        if value is None: return {'error': {'message': 'scripted stop'}}
        return {'model': payload['model'], 'choices': [{'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': value if isinstance(value, str) else json.dumps(value)}}], 'usage': {'cost': 0.0001, 'prompt_tokens': 10, 'completion_tokens': 5}}
    def post_verbose(self, path, json_data=None, **kw):
        from types import SimpleNamespace
        return SimpleNamespace(data=self.post(path, json_data=json_data), error=None)
    def get(self, path, params=None): return None
def load(path, name):
    import importlib.util, sys
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
def run(module, world, answer, *, telemetry=None):
    proxy = Proxy(world, answer); module.ProxyClient = lambda **kw: proxy
    events = [] if telemetry is None else telemetry
    out = module.run_episode(world.episode(), telemetry=events)
    return proxy, events, out
