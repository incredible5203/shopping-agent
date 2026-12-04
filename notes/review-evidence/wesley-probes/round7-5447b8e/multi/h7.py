"""Review-7 portable harness for the multi-optimizer pair (M0 agent.py, M1 agent_v1.py).

Self-contained: no import from earlier review directories, no network, scripted inference only,
nothing under winners/ is imported or executed.

Repository root: ORO_PRIVATE_ROOT (default: the repository that contains this file).
Public root:     ORO_PUBLIC_ROOT (default <private>/../../public/oro), used only for src.agent.proxy_client.
Agents:          PROBE_AGENT (comma-separated paths); default both files in miners/02_multi_optimizer/.
Every output line starts with the actual agent file name, e.g. "[agent_v1.py]".
"""
from __future__ import annotations

import copy
import importlib.util
import json
import os
import re
import sys
import threading
import time
import types
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
PRIVATE = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
PUBLIC = Path(os.environ.get('ORO_PUBLIC_ROOT') or (PRIVATE.parents[1] / 'public' / 'oro'))
sys.path.insert(0, str(PUBLIC))
sys.dont_write_bytecode = True
MINER = PRIVATE / 'miners' / '02_multi_optimizer'
AGENTS = [Path(p) for p in os.environ['PROBE_AGENT'].split(',')] if os.environ.get('PROBE_AGENT') else [MINER / 'agent.py', MINER / 'agent_v1.py']
HAIKU, SONNET, LUNA = 'anthropic/claude-haiku-5.5', 'anthropic/claude-sonnet-5', 'openai/gpt-6-luna'
APPROVED = {HAIKU, SONNET, LUNA}


def load(agent):
    name = 'review7_%s_%d' % (Path(agent).stem, len(sys.modules))
    spec = importlib.util.spec_from_file_location(name, str(agent))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def tool(name, description, properties, required=()):
    return {'type': 'function', 'function': {'name': name, 'description': description, 'parameters': {
        'type': 'object', 'properties': properties, 'required': list(required), 'additionalProperties': False}}}


SEARCH_DESC = 'Full-text search the catalog. Returns up to 10 products.'
EX = 'Enumerate all products in the requested catalogue; results exhaust that catalogue when has_more is false.'
LINE = {'type': 'object', 'properties': {'product_id': {'type': 'string'}, 'quantity': {'type': 'integer', 'minimum': 1}},
        'required': ['product_id', 'quantity'], 'additionalProperties': False}


def plain_tools(lines_buy=False):
    buy = tool('buy', 'Buy the listed products. Ends the session.', {'lines': {'type': 'array', 'items': LINE}}, ['lines']) if lines_buy else \
        tool('buy', 'Buy the specified product and quantity. Ends the session.', {'product_id': {'type': 'string'}, 'quantity': {'type': 'integer', 'minimum': 1}}, ['product_id', 'quantity'])
    return [
        tool('search', SEARCH_DESC, {'query': {'type': 'string'}, 'k': {'type': 'integer'}}, ['query']),
        tool('view', 'View one product, raw product facts, price and current stock.', {'product_id': {'type': 'string'}}, ['product_id']),
        tool('message', 'Send a short message to the shopper.', {'content': {'type': 'string'}}, ['content']),
        buy,
        tool('decline', 'Decline the request when nothing fits. Ends the session.', {'reason': {'type': 'string'}}, []),
    ]


def product(pid, title, price, *, category='widgets', stock=True, seller='S', currency='credits', **facts):
    return {'product_id': pid, 'title': title, 'category': category, 'price': price, 'currency': currency,
            'in_stock': stock, 'seller': seller, 'facts': facts}


class World:
    """Ordinary ORO-like world. Search = BM25-like top-k over title+category, no total."""

    def __init__(self, products, query, *, tools=None, max_steps=30, shopper=None, k=10, opening=None, exhaustive=False):
        self.products = copy.deepcopy(products)
        self.query = query
        self.tools = tools or plain_tools()
        self.max_steps = max_steps
        self.shopper = shopper or (lambda text, world: 'Yes.')
        self.k = k
        self.opening = opening
        self.exhaustive = exhaustive
        self.calls, self.results, self.envelopes = [], [], []
        self.finished = False
        self.messages, self.replies = [], []
        self.cart = []
        self.on_call = None
        if exhaustive:
            self.tools[0]['function']['description'] = EX

    def episode(self):
        return {'environment': {'binding': {'session_id': 'review7'}, 'policy_view': {
            'query': self.query, 'opening': copy.deepcopy(self.opening), 'tools': copy.deepcopy(self.tools),
            'max_steps': self.max_steps, 'finished': False}}}

    def search(self, query):
        if self.exhaustive:
            rows = [p for p in self.products if p['category'] == query]
            return {'results': [{k: p[k] for k in ('product_id', 'title', 'price', 'currency', 'in_stock')} for p in rows], 'total': len(rows), 'has_more': False}
        words = re.findall(r'\w+', query.casefold())
        scored = []
        for index, p in enumerate(self.products):
            text = (p['title'] + ' ' + p['category']).casefold()
            score = sum(text.count(w) for w in words)
            if score:
                scored.append((-score, index, p))
        scored.sort(key=lambda row: (row[0], row[1]))
        return {'results': [{'product_id': p['product_id'], 'title': p['title'], 'price': p['price'], 'currency': p['currency'], 'in_stock': p['in_stock']} for _, _, p in scored[:self.k]]}

    def respond(self, envelope):
        step = envelope['step']
        if step <= len(self.envelopes):
            if envelope == self.envelopes[step - 1]:
                return {**copy.deepcopy(self.results[step - 1]), 'replayed': True}
            return {'observation': {'error': 'step mismatch'}, 'finished': self.finished, 'step': len(self.envelopes) + 1, 'replayed': False}
        assert not self.finished, 'call after finish'
        assert step == len(self.envelopes) + 1, ('non-sequential step', step, len(self.envelopes))
        self.envelopes.append(copy.deepcopy(envelope))
        action = envelope['action']
        name, args = action['name'], action['args']
        self.calls.append(copy.deepcopy(action))
        observation = self.on_call(self, name, args) if self.on_call else None
        if observation is None:
            if step > self.max_steps:
                observation = {'error': 'step limit reached'}
                self.finished = True
            elif name == 'search':
                observation = self.search(args.get('query', ''))
            elif name == 'view':
                found = next((p for p in self.products if p['product_id'] == args.get('product_id')), None)
                observation = copy.deepcopy(found) if found else {'error': 'unknown product_id'}
            elif name == 'message':
                self.messages.append(args.get('content'))
                reply = self.shopper(args.get('content'), self)
                self.replies.append(reply)
                observation = {'reply': reply}
            elif name == 'buy':
                observation = {'ordered': copy.deepcopy(args)}
                self.finished = True
            elif name == 'decline':
                observation = {'declined': True}
                self.finished = True
            else:
                observation = {'error': 'unknown tool'}
        result = {'observation': observation, 'finished': self.finished, 'step': step, 'replayed': False}
        self.results.append(copy.deepcopy(result))
        return result

    @property
    def purchases(self):
        return [c['args'] for c in self.calls if c['name'] in ('buy', 'checkout', 'place_test_order')]


SEARCH_RECORDS = {'rows': ['results'], 'id': ['product_id'], 'title': ['title'], 'price': ['price'], 'unit': ['currency'], 'stock': ['in_stock']}
DETAIL_RECORDS = {'rows': [], 'id': ['product_id'], 'title': ['title'], 'category': ['category'], 'attributes': ['facts'],
                  'price': ['price'], 'unit': ['currency'], 'stock': ['in_stock'], 'seller': ['seller']}


def actions(searches, *, exhaustive=False, lines_buy=False):
    out = []
    for item, query in searches:
        a = {'role': 'search', 'tool': 'search', 'args': {'query': query}, 'item': item, 'records': copy.deepcopy(SEARCH_RECORDS)}
        if exhaustive:
            a['scope'] = {'description_quote': EX, 'total': ['total'], 'has_more': ['has_more']}
        out.append(a)
    buy = {'role': 'purchase', 'tool': 'buy', 'args': {}, 'slots': {'id': ['product_id'], 'quantity': ['quantity']}}
    if lines_buy:
        buy = {'role': 'purchase', 'tool': 'buy', 'args': {}, 'slots': {'lines': ['lines']}, 'line_slots': {'id': ['product_id'], 'quantity': ['quantity']}}
    out += [
        {'role': 'detail', 'tool': 'view', 'args': {}, 'slots': {'id': ['product_id']}, 'records': copy.deepcopy(DETAIL_RECORDS)},
        {'role': 'message', 'tool': 'message', 'args': {}, 'slots': {'message': ['content']}},
        buy,
        {'role': 'decline', 'tool': 'decline', 'args': {'reason': 'No listed product satisfies every requirement.'}, 'slots': {}},
    ]
    return out


def item(key, kind=None, quote=None, quantity=1):
    kind = kind or key
    return {'key': key, 'kind': kind, 'quote': quote or kind, 'quantity': quantity, 'generic': False}


def approval_duty(quote, when=None, content='May I buy this?'):
    d = {'key': 'approval', 'kind': 'approval', 'quote': quote, 'action': {'tool': 'message', 'args': {'content': content}}, 'repeat_on_change': True, 'depends_on': []}
    if when:
        d['when'] = when
    return d


def contract(*, items, predicates=(), budget=None, objective=None, question_limit=None, duties=(), searches=None,
             clarifications=(), same_seller=None, exhaustive=False, lines_buy=False, extra=None):
    c = {'complete': True, 'unresolved': [], 'items': list(items), 'predicates': list(predicates), 'budget': budget,
         'same_seller': same_seller, 'question_limit': question_limit,
         'objective': objective or {'mode': 'none', 'scope': 'item', 'criteria': []},
         'duties': list(duties), 'clarifications': list(clarifications), 'requires_quote': False,
         'actions': actions(searches or [(i['key'], i['kind']) for i in items], exhaustive=exhaustive, lines_buy=lines_buy)}
    if extra:
        c.update(extra)
    return c


def relate_title(context, world):
    """Membership: kind word in title (or category equals kind); string facts compared case-insensitively."""
    obs = context.get('observation', {})
    if not isinstance(obs, dict) or 'product_id' not in obs:
        return {'meanings': [], 'values': [], 'bindings': []}
    source = str(context['source'])
    meanings, values = [], []
    for key, it in context['items'].items():
        kind = it['kind'].casefold()
        member = kind in obs.get('title', '').casefold() or obs.get('category', '').casefold() == kind
        meanings.append({'item': key, 'id': obs['product_id'], 'sku': '', 'member': member, 'source': source, 'quote': obs.get('title', '')})
    for pkey, p in context['predicates'].items():
        actual = obs.get('facts', {}).get(p.get('field'))
        if isinstance(actual, str) and isinstance(p.get('value'), str):
            values.append({'item': p['item'], 'id': obs['product_id'], 'sku': '', 'field': p['field'], 'actual': actual, 'expected': p['value'],
                           'relation': 'equal' if actual.casefold() == p['value'].casefold() else 'different', 'source': source, 'quote': actual})
    return {'meanings': meanings, 'values': values, 'bindings': []}


def relate_member_only(context, world):
    out = relate_title(context, world)
    out['values'] = []
    return out


AFFIRM = re.compile(r"^\s*(yes|yeah|sure|ok|okay|certainly|absolutely|go ahead|please do|sounds good|that works)\b", re.I)
NEG = re.compile(r"^\s*(no|nope|don't|do not|not)\b", re.I)


def reply_text(reply):
    if isinstance(reply, dict) and 'reply' in reply:
        reply = reply['reply']
    if isinstance(reply, dict) and len(reply) == 1:
        reply = next(iter(reply.values()))
    return reply if isinstance(reply, str) else json.dumps(reply)


def interpreter(table=None, preference=None, default=None):
    """Ideal scripted interpreter. table: reply text -> (answer, revisions[, unresolved]).
    preference: reply text -> clarification dict. default(text, kind) -> (answer, revisions) for unlisted replies."""
    table = table or {}
    preference = preference or {}

    def interpret(question, kind, reply):
        text = reply_text(reply)
        if text in table:
            row = table[text]
        elif default:
            row = default(text, kind)
        else:
            row = ('yes' if AFFIRM.search(text) else 'no' if NEG.search(text) else 'unknown', [])
        out = {'reply': {'answer': row[0], 'quote': text}, 'revisions': copy.deepcopy(row[1]), 'unresolved': copy.deepcopy(row[2] if len(row) > 2 else [])}
        if kind == 'preference':
            out['clarification'] = copy.deepcopy(preference.get(text)) or {'status': 'no_preference', 'quote': text}
        return out
    return interpret


class Proxy:
    def __init__(self, world, compiled, *, interpret=None, relate=None, reject=None, clock=None, infer_seconds=0.0):
        self.world = world
        self.compiled = compiled
        self.interpret = interpret or interpreter()
        self.relate = relate or relate_title
        self.reject = reject
        self.requests, self.purposes, self.kinds = [], [], []
        self.timeout = 45
        self.clock = clock
        self.infer_seconds = infer_seconds

    @staticmethod
    def purpose(payload):
        system = payload['messages'][0]['content']
        if system.startswith('Extract a shopping constraint-table'):
            return 'compile'
        if system.startswith('Interpret an actually opened listing'):
            return 'relate'
        return 'interpret'

    def model_output(self, payload):
        purpose = self.purpose(payload)
        context = json.loads(payload['messages'][-1]['content'])
        if purpose == 'compile':
            return copy.deepcopy(self.compiled)
        if purpose == 'relate':
            return self.relate(context, self.world)
        return self.interpret(context.get('question'), context.get('kind'), context.get('reply'))

    def post(self, path, *, json_data):
        if path == '/environment/call':
            return self.world.respond(copy.deepcopy(json_data))
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        self.purposes.append(self.purpose(payload))
        try:
            self.kinds.append(json.loads(payload['messages'][-1]['content']).get('kind'))
        except Exception:
            self.kinds.append(None)
        assert payload['model'] in APPROVED, payload['model']
        if self.clock is not None and self.infer_seconds:
            start = self.clock['t']
            limit = float(self.timeout or 45)
            self.clock['t'] += min(self.infer_seconds, limit)
            self.clock.setdefault('calls', []).append((start, self.clock['t'], limit))
            if self.infer_seconds > limit:
                raise TimeoutError('scripted inference exceeded the agent timeout')
        if self.reject:
            response = self.reject(len(self.requests), payload, self)
            if response is not NotImplemented:
                return response
        return {'model': payload['model'], 'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(self.model_output(payload))}}],
                'usage': {'cost': 0.001, 'prompt_tokens': 10, 'completion_tokens': 5}}

    def post_verbose(self, path, *, json_data):
        if self.reject and path != '/environment/call':
            payload = copy.deepcopy(json_data)
            probe = self.reject(len(self.requests) + 1, payload, self)
            if isinstance(probe, tuple) and probe and probe[0] == 'ERR':
                self.requests.append(payload)
                self.purposes.append(self.purpose(payload))
                self.kinds.append(None)
                return SimpleNamespace(data=None, error={'kind': 'upstream', 'status': probe[1], 'body': 'scripted'})
        try:
            data = self.post(path, json_data=json_data)
        except TimeoutError:
            return SimpleNamespace(data=None, error={'kind': 'network', 'status': None, 'body': 'no response (network error or timeout)'})
        return SimpleNamespace(data=data, error=None)


def run(agent, world, compiled, *, env=None, fake_clock=False, tick=0.001, watchdog=120, infer_seconds=0.0, **proxy_kwargs):
    """Run one episode through run_episode. fake_clock: deterministic monotonic clock advancing `tick` per read
    (and infer_seconds per inference call) so deadline-bounded loops terminate quickly."""
    for key in ('INFERENCE_PROVIDER', 'SANDBOX_MODEL', 'ORO_MINER_MODEL_PIN'):
        os.environ.pop(key, None)
    for key, value in (env or {}).items():
        os.environ[key] = value
    module = load(agent)
    clock = {'t': 1000.0, 'reads': 0}
    proxy = Proxy(world, compiled, clock=clock if fake_clock else None, infer_seconds=infer_seconds, **proxy_kwargs)
    module.ProxyClient = lambda **kw: proxy
    if fake_clock:
        def monotonic():
            clock['reads'] += 1
            clock['t'] += tick
            return clock['t']
        module.time = types.SimpleNamespace(monotonic=monotonic, time=time.time, sleep=lambda s: None, perf_counter=time.perf_counter)
    events, out = [], {}
    cpu0, wall0 = time.process_time(), time.perf_counter()

    def target():
        try:
            out['dialogue'] = module.run_episode(world.episode(), telemetry=events)
        except BaseException as exc:  # record escapes
            out['error'] = repr(exc)[:300]
    th = threading.Thread(target=target, daemon=True)
    th.start()
    th.join(watchdog)
    for key in (env or {}):
        os.environ.pop(key, None)
    return SimpleNamespace(agent=Path(agent), module=module, proxy=proxy, events=events, error=out.get('error'),
                           world=world, hung=th.is_alive(), cpu=time.process_time() - cpu0, wall=time.perf_counter() - wall0,
                           simulated=(clock['t'] - 1000.0) if fake_clock else None)


def stops(r):
    return [e.get('reason') or e.get('outcome') for e in r.events if e.get('event') in ('blocked', 'episode', 'question_blocked')]


def tag(r_or_agent):
    p = r_or_agent.agent if hasattr(r_or_agent, 'agent') else Path(r_or_agent)
    return f'[{p.name}]'


def line(title, r, extra=''):
    w = r.world
    s = stops(r)
    print(f"{tag(r)} {title} | fin={w.finished} buys={json.dumps(w.purchases)} steps={len(w.calls)} msgs={len(w.messages)} "
          f"calls={len(r.proxy.requests)} stop={s[-2:]} esc={r.error} hung={r.hung} cpu={r.cpu:.2f}s {extra}", flush=True)


def acts(r, n=80):
    return [c['name'] + json.dumps(c['args'], sort_keys=True)[:n] for c in r.world.calls]


def show_msgs(r, n=170):
    for m, rep in zip(r.world.messages, r.world.replies + [None] * len(r.world.messages)):
        print(f'      msg: {m[:n]!r}  -> reply: {rep!r}')
