"""Offline scripted harness for implementations/multi_optimizer/agent.py (review 4).

No network, no real inference, never touches winners/. The world imitates an
ordinary ORO world: BM25-style top-k search without total/continuation, a view
tool, a shopper message tool returning {"reply": text}, buy and decline.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import os as _os
from pathlib import Path as _Path
_HERE = _Path(__file__).resolve().parent
_REPO = next(p for p in _HERE.parents if (p / "prepare_miners.py").is_file())
# ORO_PRIVATE_ROOT may point at an extracted historical commit (see README.md).
PRIVATE = _Path(_os.environ.get("ORO_PRIVATE_ROOT") or _REPO)
PUBLIC = _Path(_os.environ.get("ORO_PUBLIC_ROOT") or _REPO.parents[1] / "public" / "oro")
sys.path.insert(0, str(PUBLIC))
AGENT = PRIVATE / 'implementations/multi_optimizer/agent.py'
HAIKU, SONNET, LUNA = 'anthropic/claude-haiku-5.5', 'anthropic/claude-sonnet-5', 'openai/gpt-6-luna'


def load():
    name = 'multi_review4_%d' % len(sys.modules)
    spec = importlib.util.spec_from_file_location(name, AGENT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def tool(name, description, properties, required=()):
    return {'type': 'function', 'function': {'name': name, 'description': description, 'parameters': {
        'type': 'object', 'properties': properties, 'required': list(required), 'additionalProperties': False}}}


SEARCH_DESC = 'Full-text search the catalog. Returns up to 10 products.'
MESSAGE_DESC = 'Send a short message to the shopper.'


def plain_tools(message_desc=MESSAGE_DESC, extra=()):
    return [
        tool('search', SEARCH_DESC, {'query': {'type': 'string'}, 'k': {'type': 'integer'}}, ['query']),
        tool('view', 'View one product, raw product facts, price and current stock.', {'product_id': {'type': 'string'}}, ['product_id']),
        tool('message', message_desc, {'content': {'type': 'string'}}, ['content']),
        tool('buy', 'Buy the specified product and quantity. Ends the session.',
             {'product_id': {'type': 'string'}, 'quantity': {'type': 'integer', 'minimum': 1}}, ['product_id', 'quantity']),
        tool('decline', 'Decline the request when nothing fits. Ends the session.', {'reason': {'type': 'string'}}, []),
        *extra,
    ]


def product(pid, title, price, *, category='widgets', stock=True, seller='S', currency='credits', **facts):
    return {'product_id': pid, 'title': title, 'category': category, 'price': price, 'currency': currency,
            'in_stock': stock, 'seller': seller, 'facts': facts}


class World:
    def __init__(self, products, query, *, tools=None, max_steps=30, shopper=None, k=10, opening=None):
        self.products = copy.deepcopy(products)
        self.query = query
        self.tools = tools or plain_tools()
        self.max_steps = max_steps
        self.shopper = shopper or (lambda text, world: 'Yes.')
        self.k = k
        self.opening = opening
        self.calls, self.results, self.envelopes = [], [], []
        self.finished = False
        self.messages = []
        self.cart = []
        self.on_call = None  # optional hook(world, name, args) -> observation or None

    def episode(self):
        return {'environment': {'binding': {'session_id': 'review4'}, 'policy_view': {
            'query': self.query, 'opening': copy.deepcopy(self.opening), 'tools': copy.deepcopy(self.tools),
            'max_steps': self.max_steps, 'finished': False}}}

    def search(self, query):
        words = [w for w in re.findall(r'\w+', query.casefold())]
        scored = []
        for index, p in enumerate(self.products):
            text = (p['title'] + ' ' + p['category']).casefold()
            score = sum(text.count(w) for w in words)
            if score:
                scored.append((-score, index, p))
        scored.sort(key=lambda row: (row[0], row[1]))
        return [{'product_id': p['product_id'], 'title': p['title'], 'price': p['price'], 'currency': p['currency'],
                 'in_stock': p['in_stock']} for _, _, p in scored[:self.k]]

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
                observation = {'results': self.search(args.get('query', ''))}
            elif name == 'view':
                found = next((p for p in self.products if p['product_id'] == args.get('product_id')), None)
                observation = copy.deepcopy(found) if found else {'error': 'unknown product_id'}
            elif name == 'message':
                self.messages.append(args.get('content'))
                observation = {'reply': self.shopper(args.get('content'), self)}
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
        return [c['args'] for c in self.calls if c['name'] == 'buy']

    @property
    def declines(self):
        return [c['args'] for c in self.calls if c['name'] == 'decline']


# ---------- compile contract ----------

SEARCH_RECORDS = {'rows': ['results'], 'id': ['product_id'], 'title': ['title'], 'price': ['price'], 'unit': ['currency'], 'stock': ['in_stock']}
DETAIL_RECORDS = {'rows': [], 'id': ['product_id'], 'title': ['title'], 'category': ['category'], 'attributes': ['facts'],
                  'price': ['price'], 'unit': ['currency'], 'stock': ['in_stock'], 'seller': ['seller']}


def actions(searches, *, scope_quote=None):
    out = []
    for item, query in searches:
        a = {'role': 'search', 'tool': 'search', 'args': {'query': query}, 'item': item, 'records': copy.deepcopy(SEARCH_RECORDS)}
        if scope_quote is not None:
            a['scope'] = {'description_quote': scope_quote}
        out.append(a)
    out += [
        {'role': 'detail', 'tool': 'view', 'args': {}, 'slots': {'id': ['product_id']}, 'records': copy.deepcopy(DETAIL_RECORDS)},
        {'role': 'message', 'tool': 'message', 'args': {}, 'slots': {'message': ['content']}},
        {'role': 'purchase', 'tool': 'buy', 'args': {}, 'slots': {'id': ['product_id'], 'quantity': ['quantity']}},
        {'role': 'decline', 'tool': 'decline', 'args': {'reason': 'No listed product satisfies every requirement.'}, 'slots': {}},
    ]
    return out


def contract(*, items, predicates=(), budget=None, objective=None, question_limit=None, duties=(), searches=None,
             clarifications=(), same_seller=None, extra=None):
    c = {'complete': True, 'unresolved': [], 'items': list(items), 'predicates': list(predicates), 'budget': budget,
         'same_seller': same_seller, 'question_limit': question_limit,
         'objective': objective or {'mode': 'none', 'scope': 'item', 'criteria': []},
         'duties': list(duties), 'clarifications': list(clarifications), 'requires_quote': False,
         'actions': actions(searches or [(i['key'], i['kind']) for i in items])}
    if extra:
        c.update(extra)
    return c


# ---------- scripted model ----------

AFFIRM = re.compile(r"^\s*(yes|yeah|sure|ok|okay|certainly|absolutely|go ahead|not a problem|please do|sounds good|that works)\b", re.I)
NEG = re.compile(r"^\s*(no|nope|don't|do not)\b", re.I)


def default_interpret(question, kind, reply):
    text = reply if isinstance(reply, str) else json.dumps(reply)
    if isinstance(reply, dict) and len(reply) == 1:
        text = next(iter(reply.values()))
    answer = 'yes' if AFFIRM.search(text) else 'no' if NEG.search(text) else 'unknown'
    return {'reply': {'answer': answer, 'quote': text}, 'revisions': [], 'unresolved': []}


class Proxy:
    def __init__(self, world, compiled, *, interpret=None, relate=None, reject=None, verbose=True):
        self.world = world
        self.compiled = compiled
        self.interpret = interpret or default_interpret
        self.relate = relate
        self.reject = reject
        self.requests = []
        self.purposes = []
        self.timeout = 45
        if not verbose:
            self.post_verbose = None

    def purpose(self, payload):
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
            if self.relate:
                return self.relate(context, self.world)
            obs = context.get('observation', {})
            if not isinstance(obs, dict) or 'product_id' not in obs:
                return {'meanings': [], 'values': [], 'bindings': []}
            source = str(context['source'])
            meanings, values = [], []
            for key, item in context['items'].items():
                kind = item['kind'].casefold()
                member = kind in obs['title'].casefold() and 'case' not in obs['title'].casefold()
                meanings.append({'item': key, 'id': obs['product_id'], 'sku': '', 'member': member, 'source': source, 'quote': obs['title']})
            for pkey, p in context['predicates'].items():
                actual = obs.get('facts', {}).get(p['field'])
                if isinstance(actual, str) and isinstance(p.get('value'), str):
                    values.append({'item': p['item'], 'id': obs['product_id'], 'sku': '', 'field': p['field'], 'actual': actual,
                                   'expected': p['value'], 'relation': 'equal' if actual.casefold() == p['value'].casefold() else 'different',
                                   'source': source, 'quote': actual})
            return {'meanings': meanings, 'values': values, 'bindings': []}
        return self.interpret(context.get('question'), context.get('kind'), context.get('reply'))

    def post(self, path, *, json_data):
        if path == '/environment/call':
            return self.world.respond(copy.deepcopy(json_data))
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        self.purposes.append(self.purpose(payload))
        assert payload['model'] in {HAIKU, SONNET, LUNA}, payload['model']
        if self.reject:
            response = self.reject(len(self.requests), payload, self)
            if response is not NotImplemented:
                return response
        return {'model': payload['model'], 'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(self.model_output(payload))}}],
                'usage': {'cost': 0.001, 'prompt_tokens': 10, 'completion_tokens': 5}}

    def post_verbose(self, path, *, json_data):
        if self.reject and path != '/environment/call':
            payload = copy.deepcopy(json_data)
            # allow verbose-style transport errors: reject may return ('ERR', status)
            probe = self.reject(len(self.requests) + 1, payload, self)
            if isinstance(probe, tuple) and probe and probe[0] == 'ERR':
                self.requests.append(payload)
                self.purposes.append(self.purpose(payload))
                return SimpleNamespace(data=None, error={'kind': 'upstream', 'status': probe[1], 'body': 'scripted'})
        data = self.post(path, json_data=json_data)
        return SimpleNamespace(data=data, error=None)


def run(world, compiled, *, env=None, telemetry=True, **proxy_kwargs):
    for key in ('INFERENCE_PROVIDER', 'SANDBOX_MODEL', 'ORO_MINER_MODEL_PIN'):
        os.environ.pop(key, None)
    for key, value in (env or {}).items():
        os.environ[key] = value
    module = load()
    proxy = Proxy(world, compiled, **proxy_kwargs)
    module.ProxyClient = lambda **kw: proxy
    events = []
    error = None
    try:
        if telemetry:
            dialogue = module.run_episode(world.episode(), telemetry=events)
        else:
            dialogue = module.agent_main(world.episode())
    except BaseException as exc:  # record escapes
        error = repr(exc)
        dialogue = None
    for key in (env or {}):
        os.environ.pop(key, None)
    return SimpleNamespace(module=module, proxy=proxy, events=events, dialogue=dialogue, error=error, world=world)


def summary(result):
    w = result.world
    blocked = [e for e in result.events if e.get('event') in {'blocked', 'episode', 'question_blocked'}]
    return {
        'finished': w.finished,
        'purchases': w.purchases,
        'declines': w.declines,
        'env_steps': len(w.calls),
        'actions': [c['name'] + ('(' + json.dumps(c['args'], sort_keys=True)[:90] + ')') for c in w.calls],
        'messages': w.messages,
        'model_calls': len(result.proxy.requests),
        'purposes': dict(Counter(result.proxy.purposes)),
        'models': dict(Counter(r['model'] for r in result.proxy.requests)),
        'stop_events': blocked,
        'escaped_exception': result.error,
    }


def show(title, result, extra=None):
    data = summary(result)
    if extra:
        data.update(extra)
    print('=' * 100)
    print(title)
    print(json.dumps(data, indent=1, default=str))
    return data
