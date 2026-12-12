"""Shared helpers: load the compact pickle, tool roles, cart line parsing."""
import collections, json, pickle, re

ROLE = {}
for n in 'SearchListings itemsQuery ItemsHunt RangeScreen hunt_items itemsSeek hunt queryItems ExploreShelf'.split():
    ROLE[n] = 'search'
for n in 'itemRead DataProperties WeighItems ExaminePage ItemInspect inspectOffer match_up_items offerRead optionsLineUp examine_offer read TechnicalData listingsLineUp itemInspect DescribeItem'.split():
    ROLE[n] = 'view'
for n in 'shopperSay UserAsk MessageUser say userSay message sayBuyer MessageBuyer buyerMessage'.split():
    ROLE[n] = 'message'
for n in 'StashItem stashToBasket AddToCart stashToCart addToCart set_selection selectionAdd setToCart HoldSelection'.split():
    ROLE[n] = 'cart'
for n in 'BagList ItemsBag summaryBag listBag bagItems my_items_summary bagList itemsBag MyItemsSummary'.split():
    ROLE[n] = 'cartview'
for n in 'CheckoutNow BuySelection orderNow finalizeOrder finalize_order finalizeNow buy buyItem OrderItem'.split():
    ROLE[n] = 'buy'
for n in 'standDownNow Refuse PassOrder abstainOrder orderStandDown refuse RefuseNow refuseNow passOrder'.split():
    ROLE[n] = 'decline'

TRAIN = {'50': '06b1a93e-1129-7e5d-8000-8f587de472cd', '51': '06b1c18e-4993-77b8-8000-9f3b3fb20d6a'}
SASU = '06b18422-cab0-7988-8000-c61201e76116'


def load(path='/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/out/eps.pkl'):
    return pickle.load(open(path, 'rb'))


def who(e):
    if e['version'] == SASU:
        return 'sasu_v8'
    if e['agent'] == 'train':
        return 'train_v1' if e['race'] == '50' else 'train_v2'
    return 'field'


NUM = re.compile(r'-?\d+(?:\.\d+)?')


def as_num(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        m = NUM.search(v.replace(',', ''))
        return float(m.group()) if m else None
    return None


ID = re.compile(r'p-[0-9a-f]{12}')
QTY_KEYS = ('pieces', 'item_count', 'qty', 'quantity', 'count', 'units', 'item_amount', 'how_many', 'amount', 'num', 'number')
PRICE_KEYS = ('charge_amount', 'price', 'price_cents', 'unit_price', 'charge_cents', 'cost', 'list_price', 'fee', 'each')


def line_fields(d):
    """(id, qty, price, other keys) from a cart line dict, by key-name heuristics."""
    if not isinstance(d, dict):
        return None
    lid = None
    for k, v in d.items():
        if isinstance(v, str) and ID.fullmatch(v):
            lid = v
            break
    qty = price = None
    for k, v in d.items():
        kl = k.lower()
        if v is None or isinstance(v, (dict, list)) or (isinstance(v, str) and ID.fullmatch(v)):
            continue
        if qty is None and any(q in kl for q in ('piece', 'count', 'qty', 'quant', 'units', 'amount', 'how_many', 'number', 'volume', 'needed')) and not any(p in kl for p in ('price', 'charge', 'cost', 'cent', 'fee', 'due')):
            qty = as_num(v)
        elif price is None and any(p in kl for p in ('price', 'charge', 'cost', 'cent', 'fee', 'each')) and 'total' not in kl:
            price = as_num(v)
    return lid, qty, price


def cart_lines(obs):
    """From a cart view or cart-set observation: (lines [(id, qty, price)], total, total_key)."""
    if not isinstance(obs, dict):
        return None
    lines, total, tkey = None, None, None
    for k, v in obs.items():
        if isinstance(v, list) and (not v or isinstance(v[0], dict)):
            lines = [line_fields(x) for x in v]
        elif isinstance(v, (int, float, str)) and not isinstance(v, bool) and any(t in k.lower() for t in ('total', 'due', 'payable', 'subtotal', 'sum')):
            total, tkey = as_num(v), k
    if lines is None:
        return None
    return lines, total, tkey


def add_args(tool, args):
    """Requested (id, qty, mode) tuples from a cart-mutation call's arguments; mode 'set' or 'add' or 'remove'."""
    out = []
    a = args or {}
    def walk(v):
        if isinstance(v, list):
            for x in v:
                if isinstance(x, dict):
                    lid = next((y for y in x.values() if isinstance(y, str) and ID.fullmatch(y)), None)
                    q = next((as_num(y) for k, y in x.items() if not (isinstance(y, str) and ID.fullmatch(str(y))) and as_num(y) is not None), None)
                    out.append((lid, q))
    for k, v in a.items():
        walk(v)
    if not out:
        lid = next((y for y in a.values() if isinstance(y, str) and ID.fullmatch(y)), None)
        q = next((as_num(y) for k, y in a.items() if not (isinstance(y, str) and ID.fullmatch(str(y))) and as_num(y) is not None), None)
        if lid:
            out.append((lid, q))
    mode = 'set'
    op = ' '.join(str(v).lower() for v in a.values() if isinstance(v, str) and not ID.fullmatch(v))
    if re.search(r'remove|minus|delete|take|drop|subtract|decrease', op):
        mode = 'remove'
    elif re.search(r'insert|plus|add|increase|append', op):
        mode = 'add'
    return out, mode
