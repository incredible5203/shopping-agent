"""My own offline builder: v12's Loom (model client stubbed), the episode's real observations passed through
v12's own unspelled()+absorb(), items = one per category label of the final cart, musts = given needs.
Then v12's own ruled_out / line_proven / ruled_lines-logic are called. No network, no model."""
import sys, os, re, json, collections
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import v12mod
from carts import unwrap, final_cart, TOOLS

WORLD_ROLES = {
    51: [
        dict(search='SearchListings', browse='ExploreShelf', open='TechnicalData', offer='DescribeItem', compare=None, cart='HoldSelection', cart_view='MyItemsSummary', buy='OrderItem', refuse='RefuseNow', ask='MessageBuyer'),
        dict(search='queryItems', open='read', offer=None, compare=None, cart='setToCart', cart_view='bagList', buy='buyItem', refuse='passOrder', ask='sayBuyer'),
        dict(search='hunt', open='itemInspect', offer=None, compare='listingsLineUp', cart='selectionAdd', cart_view='itemsBag', buy='buy', refuse='refuseNow', ask='buyerMessage'),
    ],
    50: [
        dict(search='hunt', open='inspectOffer', offer=None, compare=None, cart='addToCart', cart_view='bagItems', buy='finalizeOrder', refuse='abstainOrder', ask='say'),
        dict(search='itemsSeek', open='offerRead', offer=None, compare='optionsLineUp', cart='stashToCart', cart_view='listBag', buy='finalizeNow', refuse='orderStandDown', ask='userSay'),
        dict(search='hunt_items', open='examine_offer', offer=None, compare='match_up_items', cart='set_selection', cart_view='my_items_summary', buy='finalize_order', refuse='refuse', ask='message'),
    ],
    49: [
        dict(search='ItemsHunt', browse='RangeScreen', open='DataProperties', offer='ItemInspect', compare=None, cart='AddToCart', cart_view='ItemsBag', buy='CheckoutNow', refuse='Refuse', ask='UserAsk'),
        dict(search='SearchListings', open='ExaminePage', offer=None, compare='WeighItems', cart='StashItem', cart_view='BagList', buy='BuySelection', refuse='PassOrder', ask='MessageUser'),
        dict(search='itemsQuery', open='itemRead', offer=None, compare=None, cart='stashToBasket', cart_view='summaryBag', buy='orderNow', refuse='standDownNow', ask='shopperSay'),
    ],
}
PRICE = ('price_cents', 'list_price', 'charge_amount', 'fee', 'price', 'unit_charge', 'cost_amount', 'charge_cents', 'unit_price', 'amount', 'cost', 'price_usd', 'sale_price')
STOCK = ('in_stock', 'orderable', 'available', 'is_available')

def roles_for(race, names):
    for r in WORLD_ROLES[race]:
        if set(v for v in r.values() if v) & names:
            return r
    raise KeyError(names)

class Builder:
    def __init__(self, ver='v12'):
        self.m = v12mod.load(ver)
    def build(self, race, calls, k, items):
        m = self.m
        names = {c['tool_name'] for c in calls}
        roles = roles_for(race, names)
        tools = [{'type': 'function', 'function': {'name': n, 'description': n, 'parameters': {'type': 'object', 'properties': {}, 'required': []}}} for n in roles.values() if n]
        ep = m.Loom({'environment': {'policy_view': {'query': 'offline replay', 'tools': tools, 'max_steps': 60}, 'binding': {}}})
        ep.no_credit = True
        ep.roles = {r: n for r, n in roles.items()}
        ep.items = [m.Item(name, name, qty, list(musts)) for name, qty, musts in items]
        # price/stock keys: first key seen in records
        for c in calls[:k]:
            obs = unwrap(c['observation'])
            try:
                seen = ep.unspelled(c['tool_name'], obs)
            except Exception as ex:
                seen = obs
            ep.absorb(seen)
        keys = collections.Counter(k2 for r in ep.rows.values() for k2 in r)
        ep.price_key = next((p for p in PRICE if keys.get(p)), None)
        ep.stock_key = next((s for s in STOCK if keys.get(s)), None)
        return ep

def gate(ep, line):
    """Mirror of Ending.ruled_lines for one line (read=True): returns (held, reasons, owners, settled)."""
    cat_key = ep.category_key()
    label = str((ep.rows.get(line) or ep.full.get(line) or {}).get(cat_key) or '') if cat_key else ''
    owners = [n for n, item in enumerate(ep.items, 1) if label and ep.owns(item, label)] or [ep.item_number(line)]
    owners = [n for n in owners if n]
    if line not in ep.full or ep.price_of(line) is None:
        return ('skip', [], owners, [])
    reasons = [ep.ruled_out(line, n, True, False) for n in owners]
    if owners and all(reasons):
        settled = [n for n in owners if ep.buyable(line) and not ep.sold_out(line) and ep.line_proven(line, n)]
        return (not settled, reasons, owners, settled)
    return (False, reasons, owners, [])
