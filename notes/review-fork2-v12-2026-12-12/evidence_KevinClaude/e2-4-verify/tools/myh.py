"""Independent offline graft harness (written for the E2-4 check; not a copy of e2-veto/engine51.py).

Loads a fork_2 agent file with the proxy client stubbed (no model, no network), builds its own Loom for a race
episode with the race world's REAL tool names and argument shapes (whole-selection cart tools included), feeds the
episode's observations up to a chosen call through the agent's own `unspelled`, `note_seen` and `absorb`, installs
items with the given requirement lists, sets the cart and the step counter, and then sends one checkout call through
the agent's own dispatch (`call_reply`). The store stub answers later calls in the world's shapes.
"""
import sys
sys.dont_write_bytecode = True
import importlib.util, types, json, re, collections, copy

PID = re.compile(r'^p-[0-9a-f]{12}$')

ROLE = {
    # race 50 (three worlds)
    'hunt_items': 'search', 'match_up_items': 'compare', 'message': 'ask', 'set_selection': 'cart',
    'examine_offer': 'open', 'my_items_summary': 'cart_view', 'finalize_order': 'buy', 'refuse': 'refuse',
    'hunt': 'search', 'inspectOffer': 'open', 'say': 'ask', 'addToCart': 'cart', 'bagItems': 'cart_view',
    'finalizeOrder': 'buy', 'abstainOrder': 'refuse',
    'itemsSeek': 'search', 'optionsLineUp': 'compare', 'userSay': 'ask', 'stashToCart': 'cart', 'offerRead': 'open',
    'listBag': 'cart_view', 'finalizeNow': 'buy', 'orderStandDown': 'refuse',
    # race 49 (three worlds)
    'ItemsHunt': 'search', 'RangeScreen': 'search', 'DataProperties': 'open', 'UserAsk': 'ask', 'AddToCart': 'cart',
    'ItemInspect': 'open', 'ItemsBag': 'cart_view', 'CheckoutNow': 'buy', 'Refuse': 'refuse',
    'itemsQuery': 'search', 'itemRead': 'open', 'shopperSay': 'ask', 'stashToBasket': 'cart', 'summaryBag': 'cart_view',
    'orderNow': 'buy', 'standDownNow': 'refuse',
    'SearchListings': 'search', 'WeighItems': 'compare', 'MessageUser': 'ask', 'StashItem': 'cart', 'BagList': 'cart_view',
    'ExaminePage': 'open', 'BuySelection': 'buy', 'PassOrder': 'refuse',
    # race 51 (three worlds)
    'queryItems': 'search', 'read': 'open', 'sayBuyer': 'ask', 'setToCart': 'cart', 'bagList': 'cart_view',
    'buyItem': 'buy', 'passOrder': 'refuse',
    'listingsLineUp': 'compare', 'buyerMessage': 'ask', 'itemInspect': 'open', 'selectionAdd': 'cart',
    'itemsBag': 'cart_view', 'buy': 'buy', 'refuseNow': 'refuse',
    'TechnicalData': 'open', 'MessageBuyer': 'ask', 'DescribeItem': 'offer', 'HoldSelection': 'cart', 'OrderItem': 'buy',
    'MyItemsSummary': 'cart_view', 'RefuseNow': 'refuse',
}
PRICE_NAME = re.compile(r'price|fee|cost|charge|amount|cents|pay', re.I)
STOCK_NAME = re.compile(r'stock|hand|orderable|buy|avail|sold|purchas', re.I)


def infer_keys(ep):
    pc, sc = collections.Counter(), collections.Counter()
    for i, row in ep.rows.items():
        for k, v in row.items():
            if PRICE_NAME.search(k) and not isinstance(v, bool) and isinstance(v, (int, float)):
                pc[k] += 1
            if STOCK_NAME.search(k) and isinstance(v, bool) and not PRICE_NAME.search(k):
                sc[k] += 1
    return (pc.most_common(1)[0][0] if pc else None), (sc.most_common(1)[0][0] if sc else None)


class Reply:
    def __init__(self, data=None, error=None):
        self.data, self.error = data, error


def load(path):
    stub = types.ModuleType('src.agent.proxy_client')

    class ProxyClient:
        handler = None

        def __init__(self, **kwargs):
            pass

        def post_verbose(self, route, body):
            if route == '/environment/call' and ProxyClient.handler:
                return Reply(ProxyClient.handler(body))
            return Reply(None, {'status': 503, 'body': 'offline: no model'})
    stub.ProxyClient = ProxyClient
    for name in ('src', 'src.agent'):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules['src.agent.proxy_client'] = stub
    spec = importlib.util.spec_from_file_location('graft_agent_' + re.sub(r'\W', '_', path)[-20:], path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.time.sleep = lambda seconds: None
    return module, ProxyClient


def flat_calls(body):
    out = []
    for s in body.get('interaction') or []:
        for c in s.get('calls') or []:
            out.append({'step': s['step_index'], 'tool': c.get('tool_name'), 'role': ROLE.get(c.get('tool_name')),
                        'args': c.get('args') or {}, 'obs': c.get('observation'), 'msg': s.get('message'),
                        'reply': s.get('shopper_message')})
    return out


def _type(v):
    if isinstance(v, bool):
        return {'type': 'boolean'}
    if isinstance(v, int):
        return {'type': 'integer'}
    if isinstance(v, float):
        return {'type': 'number'}
    if isinstance(v, list):
        if v and all(isinstance(x, dict) for x in v):
            props = {}
            for x in v:
                for k, y in x.items():
                    props[k] = _type(y)
            return {'type': 'array', 'items': {'type': 'object', 'properties': props}}
        return {'type': 'array', 'items': {'type': 'string'}}
    return {'type': 'string'}


def world_schemas(all_bodies):
    """tool -> JSON schema, from the arguments every run of the world sent."""
    props = collections.defaultdict(dict)
    for b in all_bodies:
        for c in flat_calls(b):
            props[c['tool']]
            for k, v in (c['args'] or {}).items():
                props[c['tool']][k] = _type(v)
    tools = []
    for name, p in props.items():
        if ROLE.get(name) == 'refuse' and not p:
            p = {'reason': {'type': 'string'}}
        tools.append({'type': 'function', 'function': {'name': name, 'description': name,
                                                        'parameters': {'type': 'object', 'properties': p, 'required': []}}})
    return tools


class Store:
    """Answers calls in the race world's shapes. Records seen in the episode are served again on open/compare."""

    def __init__(self, calls, cart, prices):
        self.calls_seen = calls
        self.cart = dict(cart)
        self.prices = dict(prices)
        self.ended = None
        self.log = []
        self.step = 0
        self.records = {}
        for c in calls:
            if c['role'] in ('open',) and isinstance(c['obs'], dict):
                ident = c['args'].get(next(iter(c['args']), ''), None) if c['args'] else None
                self.records[str(ident)] = c['obs']
        self.cart_tool = next((c['tool'] for c in calls if c['role'] == 'cart'), None)
        self.view_tool = next((c['tool'] for c in calls if c['role'] == 'cart_view'), None)

    def cart_obs(self, tool):
        lines = [(i, n) for i, n in self.cart.items() if n > 0]
        if tool in ('set_selection',):
            return {'selection': [{'id': i, 'item_count': n} for i, n in lines]}
        if tool in ('my_items_summary',):
            return {'cart_subtotal': sum(self.prices.get(i, 0) * n for i, n in lines),
                    'selection': [{'id': i, 'item_count': n, 'price': self.prices.get(i, 0)} for i, n in lines]}
        if tool in ('stashToCart',):
            return {'basket_lines': [{'amount_total': n, 'catalog_product_id': i} for i, n in lines]}
        if tool in ('listBag',):
            return {'basket_lines': [{'amount_total': n, 'catalog_product_id': i, 'unit_charge': self.prices.get(i, 0)} for i, n in lines],
                    'order_amount_due': sum(self.prices.get(i, 0) * n for i, n in lines)}
        return {'lines': [{'item_id': i, 'quantity': n} for i, n in lines]}

    def respond(self, body):
        action = body.get('action') or {}
        actions = body.get('actions')
        if actions:
            obs = [self._one(a.get('name'), a.get('args') or {}) for a in actions]
            done = self.ended is not None
            return {'observations': [o for o, _ in obs], 'finished': done, 'step': body.get('step', 0) + len(actions) - 1}
        seen, done = self._one(action.get('name'), action.get('args') or {})
        return {'observation': seen, 'finished': done, 'step': body.get('step')}

    def _one(self, name, args):
        role = ROLE.get(name)
        self.log.append((name, json.dumps(args)[:200]))
        if role == 'cart':
            rows = next((v for v in args.values() if isinstance(v, list)), None)
            if rows is not None:
                new = {}
                for r in rows:
                    ident = next((v for v in r.values() if isinstance(v, str) and PID.match(v)), None)
                    count = next((v for v in r.values() if isinstance(v, int) and not isinstance(v, bool)), 1)
                    if ident:
                        new[ident] = count
                self.cart = new
            else:
                ident = next((v for v in args.values() if isinstance(v, str) and PID.match(v)), None)
                count = next((v for v in args.values() if isinstance(v, int) and not isinstance(v, bool)), 1)
                if ident:
                    self.cart[ident] = count
            return self.cart_obs(name), False
        if role == 'cart_view':
            return self.cart_obs(name), False
        if role == 'buy':
            self.ended = ('bought', dict(self.cart))
            return ({'success_flag': True} if name == 'finalizeNow' else {'accepted': True}), True
        if role == 'refuse':
            self.ended = ('declined', {})
            return {'done': True}, True
        if role == 'open':
            ident = str(next(iter(args.values()), ''))
            return self.records.get(ident, {'problem_text': 'not found'}), False
        if role == 'compare':
            return {'not_found': [], 'page_found_items': []}, False
        if role == 'search':
            return {'page_follow': None, 'page_found_items': []}, False
        return {}, False


KEYS = {  # price and stock keys per race-50 world, read off the records
    'w-9cae654f0769': ('price', 'has_stock'),
    'w-fd20e8e53ab7': ('price', 'in_stock'),
    'w-211220fc0605': ('unit_charge', 'on_hand'),
}


def build(m, client, body, calls, upto, items, cart, limit, tools, keys, msg_used=None, msg_limit=3):
    """Loom with the episode's state before call index `upto`. items: list of (name, shelf, qty, musts)."""
    roles = {r: None for r in ('search', 'open', 'offer', 'compare', 'cart', 'cart_view', 'buy', 'refuse', 'ask')}
    for t in tools:
        n = t['function']['name']
        if ROLE.get(n):
            roles[ROLE[n]] = n
    prices = {}
    store = Store(calls[:upto], cart, prices)
    client.handler = store.respond
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline graft', 'tools': tools, 'max_steps': limit}, 'binding': {}}})
    ep.no_credit = True
    ep.env.groups = False
    ep.roles = dict(roles)
    ep.brief = {'roles': dict(roles), 'buy_args': {}, 'refuse_args': {}, 'pick': 'any', 'budget_scope': None,
                'process': []}
    ep.budget = None
    ep.price_key, ep.stock_key = keys
    for c in calls[:upto]:
        if c['role'] == 'ask' or c['obs'] is None:
            continue
        try:
            seen = ep.unspelled(c['tool'], c['obs'])
        except Exception:
            seen = c['obs']
        try:
            ep.note_seen({'observation': seen}, c['tool'], c['args'])
        except Exception:
            pass
        ep.absorb(seen)
    ep.items = [m.Item(n, s, q, list(mu)) for n, s, q, mu in items]
    for i in ep.rows:
        p = ep.price_of(i)
        if p is not None:
            prices[i] = p
    store.prices = prices
    ep.cart_lines = dict(cart)
    ep.cart_view = None
    ep.env.step = calls[upto]['step'] - 1 if upto < len(calls) else calls[-1]['step']
    ep.msg_limit = msg_limit
    ep.msg_used = msg_limit if msg_used is None else msg_used
    return ep, store


def section(ep, ident):
    try:
        ck = ep.category_key()
    except Exception:
        ck = None
    rec = ep.rows.get(ident) or ep.full.get(ident) or {}
    v = rec.get(ck) if ck else None
    return v if isinstance(v, str) and v.strip() else ''


def checkout(ep, buy_tool, n=1):
    call = {'id': f'g{n}', 'type': 'function', 'function': {'name': buy_tool, 'arguments': '{}'}}
    try:
        return ep.call_reply([call], 0, call, {})
    except Exception as ex:
        return f'ERR {type(ex).__name__}: {ex}'


def _unwrap(o):
    if isinstance(o, dict) and len(o) == 2 and set(o) != {'observation', 'refusal'}:
        vals = list(o.values())
        for i in (0, 1):
            if isinstance(vals[i], list) and all(isinstance(x, str) for x in vals[i]) and isinstance(vals[1 - i], dict):
                return vals[1 - i]
    if isinstance(o, dict) and isinstance(o.get('observation'), dict):
        return o['observation']
    return o


def _rows(x):
    best = None
    stack = [x]
    while stack:
        n = stack.pop()
        if isinstance(n, dict):
            stack.extend(v for v in n.values() if isinstance(v, (dict, list)))
        elif isinstance(n, list):
            if n and all(isinstance(r, dict) for r in n):
                lines = {}
                for r in n:
                    ids = [v for v in r.values() if isinstance(v, str) and PID.match(v)]
                    qs = [v for k, v in r.items() if isinstance(v, int) and not isinstance(v, bool) and re.search('count|amount|qty|quant|volume|units|number', k, re.I) and not re.search('price|charge|subtotal|cost|fee|cents|due', k, re.I)]
                    if len(ids) != 1 or len(qs) != 1:
                        lines = None
                        break
                    lines[ids[0]] = qs[0]
                if lines is not None:
                    best = lines
            stack.extend(v for v in n if isinstance(v, (dict, list)))
    return best


def cart_before(calls, j):
    """Cart before call index j: whole-cart views, whole-selection writes, per-line updates."""
    cart = {}
    for c in calls[:j]:
        if c['role'] not in ('cart', 'cart_view'):
            continue
        o = _unwrap(c['obs'])
        lines = _rows(o)
        if lines is not None:
            cart = dict(lines)
            continue
        if c['role'] == 'cart':
            ok = isinstance(o, dict) and any(v is True for v in o.values()) and 'refusal' not in (c['obs'] or {})
            rows = _rows(c['args'])
            if rows is not None and ok:
                cart = dict(rows)
                continue
            if isinstance(o, dict):
                ids = [v for v in o.values() if isinstance(v, str) and PID.match(v)]
                qs = [v for k, v in o.items() if isinstance(v, int) and not isinstance(v, bool) and re.search('count|amount|qty|quant|volume|units|total', k, re.I) and not re.search('price|charge|subtotal|cost|fee|cents|due', k, re.I)]
                if len(ids) == 1 and len(qs) == 1:
                    cart[ids[0]] = qs[0]
    return {i: q for i, q in cart.items() if q and q > 0}
