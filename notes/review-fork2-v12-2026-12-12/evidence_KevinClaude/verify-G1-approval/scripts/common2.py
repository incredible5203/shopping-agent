"""My own roles and helpers (independent of the reviewer's common.py)."""
import pickle, re, collections
SEARCH = set('SearchListings itemsQuery ItemsHunt RangeScreen hunt_items itemsSeek hunt queryItems ExploreShelf'.split())
VIEW = set('itemRead DataProperties WeighItems ExaminePage ItemInspect inspectOffer match_up_items offerRead optionsLineUp examine_offer read TechnicalData listingsLineUp itemInspect DescribeItem'.split())
MSG = set('shopperSay UserAsk MessageUser say userSay message sayBuyer MessageBuyer buyerMessage'.split())
CART = set('StashItem stashToBasket AddToCart stashToCart addToCart set_selection selectionAdd setToCart HoldSelection'.split())
CARTVIEW = set('BagList ItemsBag summaryBag listBag bagItems my_items_summary bagList itemsBag MyItemsSummary'.split())
BUY = set('CheckoutNow BuySelection orderNow finalizeOrder finalize_order finalizeNow buy buyItem OrderItem'.split())
DECLINE = set('standDownNow Refuse PassOrder abstainOrder orderStandDown refuse RefuseNow refuseNow passOrder'.split())
TRAIN = {'50': '06b1a93e-1129-7e5d-8000-8f587de472cd', '51': '06b1c18e-4993-77b8-8000-9f3b3fb20d6a'}
SASU = '06b18422-cab0-7988-8000-c61201e76116'


def role(t):
    for n, s in (('search', SEARCH), ('view', VIEW), ('msg', MSG), ('cart', CART), ('cartview', CARTVIEW), ('buy', BUY), ('decline', DECLINE)):
        if t in s:
            return n
    return None


def group(e):
    if e['av'] == SASU:
        return 'sasu'
    if e['race'] in TRAIN and e['av'] == TRAIN[e['race']]:
        return 'train_v1' if e['race'] == '50' else 'train_v2'
    return 'field'


def load(p='/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G1-approval/out/eps.pkl'):
    return pickle.load(open(p, 'rb'))


def msg_text(s):
    """The agent's message: the step's 'message' field; fall back to the string args."""
    if s['msg']:
        return str(s['msg'])
    return ' '.join(str(v) for v in (s['args'] or {}).values() if isinstance(v, str))
