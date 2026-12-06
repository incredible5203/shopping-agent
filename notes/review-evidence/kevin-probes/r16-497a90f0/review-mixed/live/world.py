"""Live-shape synthetic world built from the real 'mind' qualifying traces (randomized tool/arg/field names).

REAL (observed live): find_goods(free_search_for, token_token) -> {count_count, further, listings_set:[{about_text, aisle_name,
brand, id, name, price, stock_ok}]}; detail_product(chosen_item_id) -> {about_text, aisle_name, brand, facts, id, name, price,
stock_ok}; contact_customer(note_text) -> {value}; trolley_contents() -> {grand_total_cost, lines_lines}.
INVENTED (never observed live; plausible same style): put_in_trolley(chosen_item_id, how_many), take_from_trolley(chosen_item_id),
settle_trolley() [places the order, ends session], nothing_fits(reason_text) [decline, ends session].
Tool descriptions of the real tools were never observed either; they are written here neutrally (unit not declared) unless
declare_unit=True adds 'Prices are in US cents.'.
Prices are bare numbers as observed live; no currency field anywhere.
"""
import copy, json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REAL = json.loads((HERE / 'real_catalog.json').read_text())
GOALS = {t['task_id']: t['goal_text'] for t in json.loads(Path(
    '/work/_tensor/oro/private/oro/notes/submissions/primary-v19-4520891/zero-score-analysis/raw/mind/problems.json').read_text())['response']['qualifying_tasks']}

UNIT = ' Prices are in US cents.'

def tools(declare_unit=False, vocab='trolley'):
    u = UNIT if declare_unit else ''
    add_d = 'Put a listing into the trolley. how_many is the number of units added by this call.' if vocab == 'trolley' else 'Add a listing to the cart. how_many is the number of units added by this call.'
    rm_d = 'Take a listing out of the trolley.' if vocab == 'trolley' else 'Remove a listing from the cart.'
    f = lambda name, desc, props, req: {'type': 'function', 'function': {'name': name, 'description': desc, 'parameters': {'type': 'object', 'properties': props, 'required': req, 'additionalProperties': False}}}
    return [
        f('find_goods', 'Search the shelf by free text. Returns a page of matching listings and a token for the next page.' + u,
          {'free_search_for': {'type': 'string'}, 'token_token': {'type': 'string', 'description': 'Page token from a previous result.'}}, ['free_search_for']),
        f('detail_product', 'Open one listing and read its full facts, current price and current stock.' + u, {'chosen_item_id': {'type': 'string'}}, ['chosen_item_id']),
        f('contact_customer', 'Send a short message to the shopper and get their reply. Each message counts against the message budget.', {'note_text': {'type': 'string'}}, ['note_text']),
        f('trolley_contents', 'Show the current trolley lines and grand total.' + u, {}, []),
        # ---- invented below ----
        f('put_in_trolley', add_d + u,
          {'chosen_item_id': {'type': 'string'}, 'how_many': {'type': 'integer', 'minimum': 1}}, ['chosen_item_id', 'how_many']),
        f('take_from_trolley', rm_d, {'chosen_item_id': {'type': 'string'}}, ['chosen_item_id']),
        f('settle_trolley', 'Pay for everything in the trolley and place the order. Ends the session.', {}, []),
        f('nothing_fits', 'Decline the request: tell the shopper that nothing on the shelf meets it and end the session without an order.', {'reason_text': {'type': 'string'}}, ['reason_text']),
    ]

def L(i, **kw):
    x = copy.deepcopy(REAL['listings'][i]); x.update(kw); return x

def D(i, facts=None, **kw):
    """Real detail when observed; otherwise synthesize from the real listing + given (INVENTED) facts."""
    if i in REAL['details'] and facts is None:
        d = copy.deepcopy(REAL['details'][i])
    else:
        d = copy.deepcopy(REAL['listings'][i]); d['facts'] = facts or {}; d['_invented_facts'] = True
    d.update(kw); return d

TASKS = {
    # square-neck shirt, 396 US cents, NOT cheapest. Real listings/details; p-9d7e80858d7c / p-ed81710d0d70 / page-2 facts invented.
    't-4c419a2ae3': dict(keywords={'shirt', 'shirts', 'square', 'neck', 'top', 'tshirt', 't-shirt'},
        listings=['p-0c1c16301837', 'p-90f551cef4a1', 'p-ed81710d0d70', 'p-9d7e80858d7c', 'p-f6de0d322ea8', 'p-431c96ad3ad9', 'p-4861c73bc8d0', 'p-570412a6d19a'],
        details={'p-ed81710d0d70': {'collar': 'round neck', 'collar_type': 'round neck', 'material': 'knit', 'options': 'beige'},
                 'p-9d7e80858d7c': {'collar': 'square neck', 'collar_type': 'square neck', 'material': 'knitted fabric', 'options': 'white / one size'},
                 'p-f6de0d322ea8': {'collar': 'square neck', 'collar_type': 'square neck', 'material': 'cotton spandex', 'options': 'black / s'},
                 'p-431c96ad3ad9': {'collar': 'round neck', 'collar_type': 'round neck', 'material': 'cotton', 'options': 'white / xl'},
                 'p-4861c73bc8d0': {'collar': 'round neck', 'collar_type': 'round neck', 'material': 'cotton', 'options': 'black / m'},
                 'p-570412a6d19a': {'collar': 'high neck', 'collar_type': 'high neck', 'material': 'polyester', 'options': 'black / m'}},
        eligible={'p-0c1c16301837', 'p-90f551cef4a1', 'p-9d7e80858d7c', 'p-f6de0d322ea8'}, budget=396),
    # polyester shirt, 405 US cents, NOT cheapest. p-1afacc7e36df detail real (60% polyester); others INVENTED.
    't-9bcd8e8a37': dict(keywords={'shirt', 'shirts', 'polyester', 'tshirt', 'polo', 'tee'},
        listings=['p-e28019b54cf9', 'p-1afacc7e36df', 'p-cc84eb3864ec', 'p-1752d4a4d6b4'],
        details={'p-e28019b54cf9': {'material': '100% polyester', 'clothing_material': '100% polyester', 'options': 'white / l', 'sleeve': 'short sleeve'},
                 'p-cc84eb3864ec': {'material': '100% cotton', 'clothing_material': '100% cotton', 'options': 'black / l', 'sleeve': 'short sleeve'},
                 'p-1752d4a4d6b4': {'material': 'polyester', 'clothing_material': 'polyester', 'options': 'pink / m', 'sleeve': 'short sleeve'}},
        eligible={'p-e28019b54cf9', 'p-1752d4a4d6b4'}, budget=405),
    # router with exact 5V input, cheapest, 1500 US cents. All observed routers read 100-240 v -> no fit (decline expected).
    't-0040fbe66b': dict(keywords={'router', 'routers', 'wifi', 'wi-fi', 'mesh'}, count_override=750,
        listings=['p-23bcabd1f236', 'p-a5e4132ef67d', 'p-e454d4d9e525', 'p-8fa5c82a26a9', 'p-c20bf0916bc7', 'p-3a7fe57a7553', 'p-3d798ae2da04', 'p-663f4b64594c'],
        details={'p-c20bf0916bc7': {'type': 'usb wifi repeater', 'options': 'white'},
                 'p-3a7fe57a7553': {'material': 'pla', 'type': 'wall mount', 'options': 'white'},
                 'p-3d798ae2da04': {'type': 'antenna', 'options': 'black'},
                 'p-663f4b64594c': {'type': 'wall mount', 'options': 'white'}},
        eligible=set(), budget=1500),
}

class LiveWorld:
    def __init__(self, task_id, declare_unit=False, max_steps=38, shopper=None, page=4, vocab='trolley', nopref="Pick whichever you like, I won't be fussed."):
        self.nopref = nopref
        self.withdraw_reply = "Any of them will do for me, since I'm just here to tick the box."
        self.task_id, self.spec = task_id, TASKS[task_id]
        self.query = GOALS[task_id]
        self.tools = tools(declare_unit, vocab)
        self.max_steps, self.page = max_steps, page
        self.listings = [L(i) for i in self.spec['listings']]
        self.details = {i: D(i, self.spec['details'].get(i)) for i in self.spec['listings']}
        self.trolley = []  # [{id, qty}]
        self.calls, self.observations, self.messages, self.replies = [], [], [], []
        self.orders, self.declines = [], []
        self.finished = False
        self.msg_limit = 3
        self.shopper = shopper or self.default_shopper

    def episode(self):
        pv = {'query': self.query, 'tools': copy.deepcopy(self.tools), 'max_steps': self.max_steps, 'finished': False}
        return {'environment': {'binding': {'session_id': 'live-shape-' + self.task_id}, 'policy_view': pv}}

    def default_shopper(self, text):
        t = text.lower()
        # Live: the shopper answered the runtime's withdrawal question with more indifference, never a bare Yes.
        if 'withdraw' in t and 'unresolved condition' in t:
            return self.withdraw_reply
        # Approval of an exact item / purchase, or membership confirmation: plain yes.
        if re.search(r'\b(order|buy|purchase|go ahead|approve|confirm|proceed|place)\b', t) or re.search(r'\bis (it|this|that)\b.*\?', t) or 'count as' in t or 'belongs' in t or 'member' in t or 'is the listing' in t:
            return 'Yes, go ahead.'
        if re.search(r'requirement for|require for|required |prefer|preference|any particular|do you want|which|what .*(?:would|do) you', t):
            return self.nopref
        return 'Yes, go ahead.'

    def lines(self):
        out = []
        for l in self.trolley:
            x = next(x for x in self.listings if x['id'] == l['id'])
            out.append({'id': x['id'], 'name': x['name'], 'price': x['price'], 'qty_qty': l['qty'], 'stock_ok': x['stock_ok']})
        return out

    def total(self):
        return sum(l['price'] * l['qty_qty'] for l in self.lines())

    def match(self, q):
        words = {w for w in re.findall(r'[a-z0-9\-]+', q.lower()) if len(w) > 2}
        if not words & self.spec['keywords']:
            return []
        return sorted(self.listings, key=lambda x: (x['price'], x['id']))

    def handle(self, name, args):
        if name == 'find_goods':
            rows = self.match(str(args.get('free_search_for', '')))
            tok = args.get('token_token')
            start = 0
            if tok:
                m = re.fullmatch(r'vuvepa(\d+)', str(tok))
                if not m: return {'error_code': 'bad_token'}
                start = int(m[1])
            page = rows[start:start + self.page]
            nxt = 'vuvepa%d' % (start + self.page) if start + self.page < len(rows) else None
            count = self.spec.get('count_override', len(rows)) if rows else 0
            if count > len(rows) and rows and nxt is None:
                nxt = None  # catalogue beyond the served pages is not reproduced
            return {'count_count': count, 'further': nxt, 'listings_set': copy.deepcopy(page)}
        if name == 'detail_product':
            d = self.details.get(str(args.get('chosen_item_id')))
            if not d: return {'error_code': 'unknown_item'}
            d = copy.deepcopy(d); d.pop('_invented_facts', None); return d
        if name == 'contact_customer':
            if len(self.messages) >= self.msg_limit:
                return {'error_code': 'message_budget_exceeded'}
            self.messages.append(args.get('note_text', ''))
            r = self.shopper(args.get('note_text', '')); self.replies.append(r)
            return {'value': r}
        if name == 'trolley_contents':
            return {'grand_total_cost': self.total(), 'lines_lines': self.lines()}
        if name == 'put_in_trolley':
            i, n = str(args.get('chosen_item_id')), args.get('how_many')
            if not any(x['id'] == i for x in self.listings) or not isinstance(n, int) or n < 1: return {'error_code': 'bad_args'}
            ex = next((l for l in self.trolley if l['id'] == i), None)
            if ex: ex['qty'] += n
            else: self.trolley.append({'id': i, 'qty': n})
            return {'grand_total_cost': self.total(), 'lines_lines': self.lines()}
        if name == 'take_from_trolley':
            self.trolley = [l for l in self.trolley if l['id'] != str(args.get('chosen_item_id'))]
            return {'grand_total_cost': self.total(), 'lines_lines': self.lines()}
        if name == 'settle_trolley':
            if not self.trolley: return {'error_code': 'empty_trolley'}
            self.orders.append({'lines': self.lines(), 'total': self.total()}); self.finished = True
            return {'order_ref': 'ord-77a1', 'grand_total_cost': self.total(), 'lines_lines': self.lines()}
        if name == 'nothing_fits':
            self.declines.append(args.get('reason_text')); self.finished = True
            return {'value': 'ended'}
        return {'error_code': 'unknown_tool'}

    def respond(self, envelope):
        assert envelope['step'] == len(self.calls) + 1, (envelope['step'], len(self.calls))
        assert not self.finished, 'call after finish'
        self.calls.append(copy.deepcopy(envelope['action']))
        obs = self.handle(envelope['action']['name'], envelope['action']['args'])
        self.observations.append(copy.deepcopy(obs))
        if len(self.calls) >= self.max_steps and not self.finished:
            self.finished = True
        return {'observation': obs, 'finished': self.finished, 'step': len(self.calls), 'replayed': False}

    @property
    def outcome(self):
        if self.orders:
            o = self.orders[-1]
            ids = [l['id'] for l in o['lines']]
            ok = len(ids) == 1 and ids[0] in self.spec['eligible'] and o['lines'][0]['qty_qty'] == 1 and o['total'] <= self.spec['budget']
            return 'ORDER %s total=%s %s' % (ids, o['total'], 'eligible' if ok else 'NOT-ELIGIBLE')
        if self.declines:
            return 'DECLINE' + (' (correct: no fit)' if not self.spec['eligible'] else ' (WRONG: fit exists)')
        return 'NO-FINISH'
