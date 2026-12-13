"""[race-51 extension: race-51 tool roles, success keys, offer role, v12] General faithful offline replay of fork_2's purchase gates on REAL race records (races 49 and 50).

Extends rc3-attr/faithful_2b39.py: the agent's own Loom is built offline (copy of forks/fork_2/checks/finish.py
harness, ProxyClient stubbed, no model, no network), every race observation of an episode up to its final
successful checkout is passed through the agent's own `unspelled` (restore + twin folding + extras gathering)
and `absorb`, the requirement set is installed as Item musts, the cart is set to the episode's final order,
and the version's own gate functions are called.
Read-only on the harvest and on forks/fork_2 (sys.dont_write_bytecode set before any import).
"""
import sys
sys.dont_write_bytecode = True
import os, re, json, copy, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H

_FORK = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
PATHS = {
    'v0': os.path.join(_FORK, 'agent_v0.py'),
    'v8': os.path.join(_FORK, 'agent_v8.py'),
    'v11': os.path.join(_FORK, 'agent_v11.py'),
    'v12': os.path.join(_FORK, 'agent_v12.py'),
    'v13': os.path.join(_FORK, 'agent_v13.py'),
}
# Tool name -> role, from the race 49/50 tool-shape survey (survey.py output); names are per-world obfuscations.
ROLE = {
    # race 50
    'hunt': 'search', 'hunt_items': 'search', 'itemsSeek': 'search',
    'inspectOffer': 'open', 'examine_offer': 'open', 'offerRead': 'open',
    'match_up_items': 'compare', 'optionsLineUp': 'compare',
    'addToCart': 'cart', 'set_selection': 'cart', 'stashToCart': 'cart',
    'bagItems': 'cart_view', 'my_items_summary': 'cart_view', 'listBag': 'cart_view',
    'finalizeOrder': 'buy', 'finalize_order': 'buy', 'finalizeNow': 'buy',
    'abstainOrder': 'refuse', 'orderStandDown': 'refuse', 'refuse': 'refuse',
    'say': 'ask', 'message': 'ask', 'userSay': 'ask',
    # race 49
    'SearchListings': 'search', 'itemsQuery': 'search', 'ItemsHunt': 'search', 'RangeScreen': 'search',
    'itemRead': 'open', 'DataProperties': 'open', 'ExaminePage': 'open', 'ItemInspect': 'open',
    'WeighItems': 'compare',
    'StashItem': 'cart', 'stashToBasket': 'cart', 'AddToCart': 'cart',
    'BagList': 'cart_view', 'ItemsBag': 'cart_view', 'summaryBag': 'cart_view',
    'CheckoutNow': 'buy', 'orderNow': 'buy', 'BuySelection': 'buy',
    'standDownNow': 'refuse', 'PassOrder': 'refuse', 'Refuse': 'refuse',
    'shopperSay': 'ask', 'UserAsk': 'ask', 'MessageUser': 'ask',
    # race 51 (three worlds; survey51c.py)
    'SearchListings': 'search', 'ExploreShelf': 'browse', 'TechnicalData': 'open', 'DescribeItem': 'offer',
    'HoldSelection': 'cart', 'MyItemsSummary': 'cart_view', 'OrderItem': 'buy', 'RefuseNow': 'refuse', 'MessageBuyer': 'ask',
    'queryItems': 'search', 'read': 'open', 'setToCart': 'cart', 'bagList': 'cart_view', 'buyItem': 'buy', 'passOrder': 'refuse', 'sayBuyer': 'ask',
    'hunt': 'search', 'itemInspect': 'open', 'listingsLineUp': 'compare', 'selectionAdd': 'cart', 'itemsBag': 'cart_view', 'buy': 'buy',
    'refuseNow': 'refuse', 'buyerMessage': 'ask',
    # race 52 (three worlds), added after race 52's harvest (a recorded departure); two worlds finish through one tool
    # whose mode argument picks buying or declining (MODE_ROLE)
    'listings_query': 'search', 'shelf_narrow': 'browse', 'item_examine': 'open', 'stash_to_basket': 'cart',
    'summary_my_items': 'cart_view', 'order_end': 'finish', 'message': 'ask',
    'ItemsQuery': 'search', 'DataFullSpecs': 'open', 'ItemDescribe': 'offer', 'OptionsLineUp': 'compare',
    'HoldToBasket': 'cart', 'SummaryMyItems': 'cart_view', 'TaskWrapUp': 'finish', 'BuyerSay': 'ask',
    'query_listings': 'search', 'sift_inventory': 'browse', 'show_item': 'open', 'match_up_items': 'compare',
    'hold_item': 'cart', 'order_item': 'buy', 'pass_request': 'refuse', 'ask_shopper': 'ask',
}
MODE_ROLE = {'TaskWrapUp': ('LookupUsing', {'commit': 'buy', 'no_order': 'refuse'}),
             'order_end': ('lookup_using', {'checkout': 'buy', 'pass': 'refuse'})}
PID = re.compile(r'^p-[0-9a-f]{12}$')
COUNT = re.compile(r'qty|quant|count|amount|units|number|volume|how_?many|total|pieces', re.I)
NOT_COUNT = re.compile(r'price|cost|due|subtotal|charge|fee|cents|total_cost|grand|running', re.I)
# race 52's hold_item rows carry both 'item_amount' (a price there; a count in race 49) and 'line_count': when a row has
# several count candidates and one of these names, that one is the count
COUNT_PREFERRED = ('line_count',)
SUCCESS_KEYS = ('success_flag', 'accepted', 'worked', 'was_applied', 'applied', 'fine_flag', 'fine_result',
                'was_fine', 'went_through')


DERIVED = {}        # tool name -> role, learned by learn_roles() for names ROLE does not know
DERIVED_MODE = {}   # tool name -> (argument, {value: role}), likewise


def _shape_role(call, reply):
    """One call's role read from its shape, without its name (None if unclear)."""
    args = call.get('args') or {}
    text = json.dumps(args)
    ids = re.findall(r'p-[0-9a-f]{12}', text)
    obs = unwrap(call.get('observation'))
    inner = obs.get('observation') if isinstance(obs, dict) and isinstance(obs.get('observation'), dict) else obs
    if reply:
        return 'ask'
    lines = _lines_list(inner) if isinstance(inner, (dict, list)) else None
    if ids and (lines is not None or _whole_selection(args) is not None or (isinstance(inner, dict) and _line_update(inner))):
        return 'cart'
    if not ids and lines is not None:
        return 'cart_view'
    seen = set(re.findall(r'p-[0-9a-f]{12}', json.dumps(inner)))
    if len(set(ids)) >= 2 and isinstance(next(iter(args.values()), None), list):
        return 'compare'
    if len(set(ids)) == 1 and ids[0] in seen and len(seen) <= 3:
        return 'open'
    if not ids and any(isinstance(v, str) and v.strip() for v in args.values()) and len(seen) >= 3:
        return 'search'
    return None


def learn_roles(bodies):
    """Learn roles for the tool names ROLE does not know, from a race's bodies (added after the v16 reviews).

    Finishing tools: per tool, the last call of placed runs is a buy and of declined runs a refusal; a tool ending both
    is split by the string argument whose values never overlap. Other tools: the role most of their calls take by
    shape (`_shape_role`), at 60% or more. Returns {name: role or (argument, {value: role})} for the names learned.
    """
    last = {'buy': [], 'refuse': []}
    shapes = collections.defaultdict(collections.Counter)
    for b in bodies:
        if not b:
            continue
        steps = b.get('interaction') or []
        flat = [(c, s.get('shopper_message')) for s in steps for c in (s.get('calls') or [])]
        kind = 'buy' if b.get('termination_code') == 'placed_order' else 'refuse' if b.get('termination_code') == 'declined' else None
        if kind and flat:
            last[kind].append(flat[-1][0])
        for c, reply in flat:
            name = c.get('tool_name')
            if name in ROLE or name in MODE_ROLE:
                continue
            shapes[name][_shape_role(c, reply)] += 1
    learned = {}
    names = collections.Counter(c.get('tool_name') for k in last for c in last[k])
    for name in names:
        if name in ROLE or name in MODE_ROLE:
            continue
        b = [c for c in last['buy'] if c.get('tool_name') == name]
        r = [c for c in last['refuse'] if c.get('tool_name') == name]
        if b and r:
            keys = set.intersection(*[{k for k, v in (c.get('args') or {}).items() if isinstance(v, str)} for c in b + r])
            for key in sorted(keys):
                vb = {c['args'][key] for c in b}
                vr = {c['args'][key] for c in r}
                if not vb & vr:
                    learned[name] = (key, {**{v: 'buy' for v in vb}, **{v: 'refuse' for v in vr}})
                    break
        elif len(b) >= 2:
            learned[name] = 'buy'
        elif len(r) >= 2:
            learned[name] = 'refuse'
    for name, counts in shapes.items():
        if name in learned:
            continue
        role, n = max(((k, v) for k, v in counts.items() if k), key=lambda kv: kv[1], default=(None, 0))
        if role and n >= 0.6 * sum(counts.values()):
            learned[name] = role
    for name, role in learned.items():
        if isinstance(role, tuple):
            DERIVED_MODE[name] = role
        else:
            DERIVED[name] = role
    return learned


def calls_of(body):
    out = []
    for s in body.get('interaction') or []:
        for c in s.get('calls') or []:
            role = ROLE.get(c.get('tool_name')) or DERIVED.get(c.get('tool_name'))
            mode = MODE_ROLE.get(c.get('tool_name')) or DERIVED_MODE.get(c.get('tool_name'))
            if mode:
                key, modes = mode
                role = modes.get(str((c.get('args') or {}).get(key)))
            out.append({'step': s['step_index'], 'tool': c.get('tool_name'), 'role': role,
                        'args': c.get('args') or {}, 'obs': c.get('observation'), 'msg': s.get('message'),
                        'reply': s.get('shopper_message')})
    return out


def unwrap(obs):
    """{<random key>: result, <random key>: [world notes]} -> result (a note delivered beside a result)."""
    if isinstance(obs, dict) and len(obs) == 2 and set(obs) != {'observation', 'refusal'}:
        vals = list(obs.values())
        for i in (0, 1):
            if isinstance(vals[i], list) and vals[i] and all(isinstance(x, str) for x in vals[i]) and isinstance(vals[1 - i], dict):
                return vals[1 - i]
    return obs


def ok_finish(obs):
    obs = unwrap(obs)
    if not isinstance(obs, dict) or 'refusal' in obs:
        return False
    return any(obs.get(k) is True for k in SUCCESS_KEYS)


def final_buy(calls):
    idx = [k for k, c in enumerate(calls) if c['role'] == 'buy' and ok_finish(c['obs'])]
    return idx[-1] if idx else None


def _lines_list(node):
    """A cart view: a list of dicts each naming one listing id and one count."""
    best = None
    stack = [node]
    while stack:
        x = stack.pop()
        if isinstance(x, dict):
            stack.extend(v for v in x.values() if isinstance(v, (dict, list)))
        elif isinstance(x, list):
            if x and all(isinstance(r, dict) for r in x):
                lines = []
                for r in x:
                    ids = [y for y in r.values() if isinstance(y, str) and PID.match(y)]
                    qk = [(k, y) for k, y in r.items() if isinstance(y, int) and not isinstance(y, bool) and COUNT.search(k) and not NOT_COUNT.search(k)]
                    if len(qk) > 1:
                        qk = [(k, y) for k, y in qk if k in COUNT_PREFERRED] or qk
                    qs = [y for _, y in qk]
                    if len(ids) != 1 or len(qs) != 1:
                        lines = None
                        break
                    lines.append((ids[0], qs[0]))
                if lines is not None:
                    best = lines
            stack.extend(v for v in x if isinstance(v, (dict, list)))
    return best


def _whole_selection(args):
    for value in (args or {}).values():
        if isinstance(value, list) and value and all(isinstance(x, dict) for x in value):
            rows = []
            for row in value:
                ids = [y for y in row.values() if isinstance(y, str) and PID.match(y)]
                counts = [y for y in row.values() if isinstance(y, int) and not isinstance(y, bool)]
                if len(ids) != 1 or len(counts) != 1:
                    return None
                rows.append((ids[0], counts[0]))
            return rows
    return None


def _line_update(obs):
    if not isinstance(obs, dict):
        return None
    ids = [v for v in obs.values() if isinstance(v, str) and PID.match(v)]
    counts = [v for k, v in obs.items() if isinstance(v, int) and not isinstance(v, bool) and COUNT.search(k) and not NOT_COUNT.search(k)]
    return (ids[0], counts[0]) if len(ids) == 1 and len(counts) == 1 else None


def cart_at(calls, upto):
    """Cart before call index `upto` (exclusive), rebuilt as in the fork's event_probe.cart_until."""
    cart = {}
    for c in calls[:upto]:
        if c['role'] not in ('cart', 'cart_view'):
            continue
        obs = unwrap(c['obs'])
        inner = obs.get('observation') if isinstance(obs, dict) and isinstance(obs.get('observation'), dict) else obs
        lines = _lines_list(inner) if isinstance(inner, (dict, list)) else None
        if lines is not None:
            cart = {i: q for i, q in lines}
            continue
        rows = _whole_selection(c['args'])
        if rows is not None and isinstance(inner, dict) and any(v is True for v in inner.values()):
            cart = {i: q for i, q in rows}
            continue
        up = _line_update(inner)
        if up:
            cart[up[0]] = up[1]
            continue
        # race-49 AddToCart(ItemIdCode, OperationType, Volume) -> {count_total, pid_ref}
        if isinstance(inner, dict) and 'pid_ref' in inner and isinstance(inner.get('count_total'), int):
            cart[inner['pid_ref']] = inner['count_total']
    return {i: q for i, q in cart.items() if q and q > 0}


def tool_schemas(calls):
    props = collections.defaultdict(dict)
    for c in calls:
        for k, v in c['args'].items():
            t = 'integer' if isinstance(v, int) and not isinstance(v, bool) else 'array' if isinstance(v, list) else 'string'
            props[c['tool']][k] = {'type': t}
    return [{'type': 'function', 'function': {'name': n, 'description': n, 'parameters': {'type': 'object', 'properties': p, 'required': []}}}
            for n, p in props.items()]


class Version:
    def __init__(self, name):
        self.name = name
        self.m, self.client = H.load(PATHS[name])

    def loom(self, calls, max_steps):
        store = H.Store({}, False, None)
        self.client.handler = store.respond
        generic = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                                      'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in H.TOOLS]
        ep = self.m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': generic + tool_schemas(calls), 'max_steps': max_steps}, 'binding': {}}})
        ep.no_credit = True
        roles = dict(H.ROLES)
        for c in calls:   # real names for the reading roles, so `unspelled` treats views/search pages as the agent would
            if c['role'] in ('search', 'open', 'offer', 'compare') and c['tool']:
                roles[c['role']] = c['tool']
        ep.roles = roles
        ep.brief = {'roles': dict(roles), 'buy_args': {}, 'refuse_args': {'reason': 'Nothing in the store fits the request.'},
                    'pick': 'any', 'budget_scope': None, 'process': []}
        ep.budget = None
        return ep, store


PRICE_NAME = re.compile(r'price|fee|cost|charge|amount|cents|pay', re.I)
STOCK_NAME = re.compile(r'stock|hand|orderable|buy|avail|sold|purchas', re.I)


def infer_keys(ep, ids):
    pc, sc = collections.Counter(), collections.Counter()
    for i, row in ep.rows.items():
        for k, v in row.items():
            if PRICE_NAME.search(k) and not isinstance(v, bool) and ep.price_figure(v) is not None:
                pc[k] += 1
            if STOCK_NAME.search(k) and (isinstance(v, bool) or (isinstance(v, int) and not isinstance(v, bool))) and not PRICE_NAME.search(k):
                sc[k] += 1
    return (pc.most_common(1)[0][0] if pc else None), (sc.most_common(1)[0][0] if sc else None)


def feed(ep, calls, upto):
    for c in calls[:upto]:
        if c['role'] in ('ask',) or c['obs'] is None:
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


def section_of(ep, ident):
    """the listing's shelf label under the agent's own category key"""
    try:
        ck = ep.category_key()
    except Exception:
        ck = None
    rec = ep.rows.get(ident) or ep.full.get(ident) or {}
    v = rec.get(ck) if ck else None
    return v if isinstance(v, str) and v.strip() else None


def keys_for(ver, calls, upto, max_steps=60, extra_obs=()):
    ep0, _ = ver.loom(calls, max_steps)
    feed(ep0, calls, upto)
    for o in extra_obs:
        ep0.absorb(o)
    return infer_keys(ep0, None), ep0


def build(ver, calls, upto, items, max_steps=60, extra_obs=(), keys=None):
    """items: list of (name, shelf, qty, musts). Returns ep with race state up to call `upto`."""
    pk, sk = keys if keys else keys_for(ver, calls, upto, max_steps, extra_obs)[0]
    ep, store = ver.loom(calls, max_steps)
    ep.price_key, ep.stock_key = pk, sk
    feed(ep, calls, upto)
    for o in extra_obs:
        ep.absorb(o)
    ep.items = [ver.m.Item(n, s, q, list(mu)) for n, s, q, mu in items]
    return ep, store


def set_cart(ep, cart, step):
    ep.cart_lines = dict(cart)
    ep.cart_view = None
    try:
        ep.env.step = step
    except Exception:
        pass


def safe(f, *a, **k):
    try:
        return f(*a, **k)
    except Exception as ex:
        return 'ERR %s: %s' % (type(ex).__name__, str(ex)[:120])


def evaluate(ep, cart, owners):
    """owners: {line: item number}. Returns per-line and basket gate results for this version."""
    r = {'cat_key': safe(ep.category_key), 'price_key': ep.price_key, 'stock_key': ep.stock_key, 'lines': {}}
    for line, n in owners.items():
        d = {'in_full': line in ep.full, 'buyable': safe(ep.buyable, line), 'price': safe(ep.price_of, line),
             'named': line in (safe(ep.named_ids, n) or []) if not isinstance(safe(ep.named_ids, n), str) else 'ERR'}
        d['ruled_out'] = safe(ep.ruled_out, line, n) or ''
        d['ruled_out_read'] = safe(ep.ruled_out, line, n, True) or ''
        d['near_hold_gap'] = safe(ep.near_need, line, n, False, True)
        d['states_needs'] = safe(ep.states_needs, line, n)
        if hasattr(ep, 'line_proven'):
            d['line_proven'] = safe(ep.line_proven, line, n)
        r['lines'][line] = d
    r['cart_sound'] = safe(ep.cart_sound)
    rl = safe(ep.ruled_lines, None, True)
    r['ruled_lines_read'] = rl
    if hasattr(ep, 'basket_faults'):
        r['basket_faults'] = safe(ep.basket_faults)
    if hasattr(ep, 'order_proven') and isinstance(rl, list) and rl:
        r['late_branch'] = True
        r['proven_basket'] = safe(ep.proven_basket)
    elif hasattr(ep, 'order_proven'):
        r['late_branch'] = False
    return r
