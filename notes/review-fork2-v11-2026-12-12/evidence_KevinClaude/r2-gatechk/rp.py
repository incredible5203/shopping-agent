"""Independent offline replay of fork_2 gates on real race records (own code; does not import r2-replay).
Agent module loaded read-only with a stubbed ProxyClient that refuses every model call; no network.
Per episode: race observations up to the final successful buy are fed as the agent does in act()/carry_out():
unspelled (non-ask) -> note_seen -> absorb.  Price/stock/category keys set per world from a manual survey."""
import sys
sys.dont_write_bytecode = True
import importlib.util, types, re, json, collections
FORK = '/work/_tensor/oro/private/oro/forks/fork_2/'
WORLDS = {  # search-tool -> (roles, price key, stock key, category key)
    'ItemsHunt': ({'search': 'ItemsHunt', 'open': 'DataProperties', 'offer': 'ItemInspect', 'compare': None, 'cart': 'AddToCart',
                   'cart_view': 'ItemsBag', 'buy': 'CheckoutNow', 'refuse': 'Refuse', 'ask': 'UserAsk'}, 'cost_amount', 'in_stock', 'kind'),
    'itemsQuery': ({'search': 'itemsQuery', 'open': 'itemRead', 'offer': None, 'compare': None, 'cart': 'stashToBasket',
                    'cart_view': 'summaryBag', 'buy': 'orderNow', 'refuse': 'standDownNow', 'ask': 'shopperSay'}, 'charge_cents', 'on_hand', 'category'),
    'SearchListings': ({'search': 'SearchListings', 'open': 'ExaminePage', 'offer': None, 'compare': 'WeighItems', 'cart': 'StashItem',
                        'cart_view': 'BagList', 'buy': 'BuySelection', 'refuse': 'PassOrder', 'ask': 'MessageUser'}, 'price', 'can_buy', 'area'),
    'hunt': ({'search': 'hunt', 'open': 'inspectOffer', 'offer': None, 'compare': None, 'cart': 'addToCart',
              'cart_view': 'bagItems', 'buy': 'finalizeOrder', 'refuse': 'abstainOrder', 'ask': 'say'}, 'fee', 'orderable', 'item_section'),
    'hunt_items': ({'search': 'hunt_items', 'open': 'examine_offer', 'offer': None, 'compare': 'match_up_items', 'cart': 'set_selection',
                    'cart_view': 'my_items_summary', 'buy': 'finalize_order', 'refuse': 'refuse', 'ask': 'message'}, 'price', 'has_stock', 'category'),
    'itemsSeek': ({'search': 'itemsSeek', 'open': 'offerRead', 'offer': None, 'compare': 'optionsLineUp', 'cart': 'stashToCart',
                   'cart_view': 'listBag', 'buy': 'finalizeNow', 'refuse': 'orderStandDown', 'ask': 'userSay'}, 'unit_charge', 'on_hand', 'category'),
}
ALIAS = {'RangeScreen': 'ItemsHunt'}
TOOL2WORLD = {}
for w, (roles, *_r) in WORLDS.items():
    for t in roles.values():
        if t: TOOL2WORLD[t] = w
TOOL2WORLD['RangeScreen'] = 'ItemsHunt'
_MODS = {}
def load(ver):
    if ver in _MODS: return _MODS[ver]
    stub = types.ModuleType('src.agent.proxy_client')
    class _R:
        def __init__(s, data=None, error=None): s.data, s.error = data, error
    class ProxyClient:
        def __init__(self, **kw): pass
        def post_verbose(self, route, body):
            if route == '/environment/call' and ProxyClient.env is not None:
                return _R(ProxyClient.env(body))
            return _R(None, {'status': 503, 'body': 'offline'})
    ProxyClient.env = None
    stub.ProxyClient = ProxyClient
    for n in ('src', 'src.agent'): sys.modules.setdefault(n, types.ModuleType(n))
    sys.modules['src.agent.proxy_client'] = stub
    spec = importlib.util.spec_from_file_location('chk_agent_' + ver, FORK + 'agent_%s.py' % ver)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.time.sleep = lambda s: None
    _MODS[ver] = (m, ProxyClient)
    return _MODS[ver]
def ep_calls(body):
    return [(s['step_index'], c['tool_name'], c.get('args') or {}, c.get('observation')) for s in body['interaction'] for c in (s.get('calls') or [])]
def world_of(calls):
    ws = collections.Counter(TOOL2WORLD.get(t) for _, t, _, _ in calls if TOOL2WORLD.get(t))
    assert len(ws) == 1, ws
    return next(iter(ws))
def schemas(calls, roles):
    props = collections.defaultdict(dict)
    for t in roles.values():
        if t: props[t]
    for _, t, a, _ in calls:
        for k, v in (a or {}).items():
            props[t][k] = {'type': 'integer' if isinstance(v, int) and not isinstance(v, bool) else 'array' if isinstance(v, list) else 'string'}
    return [{'type': 'function', 'function': {'name': t, 'description': t, 'parameters': {'type': 'object', 'properties': p}}} for t, p in props.items()]
def make(ver, calls, upto, items, max_steps=60):
    """Loom with race state from calls[:upto]; items: list of (name, shelf, qty, musts)."""
    m, PC = load(ver)
    w = world_of(calls); roles, pk, sk, ck = WORLDS[w]
    ep = m.Loom({'environment': {'policy_view': {'query': '', 'tools': schemas(calls, roles), 'max_steps': max_steps}, 'binding': {}}})
    ep.no_credit = True
    ep.roles = {k: v for k, v in roles.items() if v}
    ep.brief = {'roles': dict(ep.roles), 'buy_args': {}, 'refuse_args': {'reason': 'none fits'}, 'pick': 'any', 'budget_scope': None, 'process': []}
    ep.budget = None
    ep.price_key, ep.stock_key = pk, sk
    ep.items = [m.Item(n, s, q, list(mu)) for n, s, q, mu in items]
    for st, t, a, o in calls[:upto]:
        if o is None: continue
        if t == roles['ask']:
            seen = o
        else:
            seen = ep.unspelled(t, o)
        ep.note_seen({'observation': seen}, t, a)
        ep.absorb(seen)
    return ep, ck
def put_cart(ep, cart, step):
    ep.cart_lines = dict(cart); ep.cart_view = None; ep.env.step = step
def safe(f, *a):
    try: return f(*a)
    except Exception as ex: return 'ERR %s %s' % (type(ex).__name__, str(ex)[:100])
