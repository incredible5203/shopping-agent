"""p08 (X1): store changes Kevin did not test, matched to p07. Webcams A 1500 < B 1900 < C 2400 (budget 3000; x2 6000).
E1 price FALLS on A's add (oro_event_v3-shaped event + added/cart current price, or silent); E2 price RISES within
budget right after the approval reply (seen by the post-approval exact read); E3 stockout right after approval;
E4 quantity shortage on a quantity-2 request (int stock 5 -> 1 on A's add). Each row prints the step at which the
change was applied, the steps whose observation carried market_event, the order, and approval coverage."""
import os, sys, re, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from x1common import run, summary, agent_identity
from x1worlds import FlexWorld
from x1model import ScriptedModel, base_goals
import hcat
print(agent_identity())
def prods(stock=True):
    out = []
    for p in hcat.catalogue('facts', id_key='id'):
        p = copy.deepcopy(p)
        for v in p['variants']: v.pop('in_stock'); v['stock'] = stock
        out.append(p)
    return out
def on_add(sku, price=None, stock=None, event=True, kind=None):
    st = {'done': None}
    def hook(w, op, args, obs):
        if st['done'] or op != 'add_to_cart' or args.get(w.sku_name) != sku: return obs
        p, v = w.variant(args.get(w.id_name), sku); before = dict(v)
        if price is not None: v['price'] = price
        if stock is not None: v['stock'] = stock
        st['done'] = len(w.calls); obs = copy.deepcopy(obs)
        sf = w.stock_field()
        obs['added']['price'] = v['price']; obs['added'][sf] = w.stock_value(v)
        for r in obs.get('cart', []):
            if r[w.sku_name] == sku: r['current_price'] = v['price']; r[sf] = w.stock_value(v)
        if event:
            obs['market_event'] = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': w.stock_value(v), 'in_stock_before': w.stock_value(before),
                                   'kind': kind or ('stockout' if not w.stock_value(v) else 'price_change'), 'new_price': v['price'] if v['price'] != before['price'] else None,
                                   'old_price': before['price'], 'target': {w.id_name: p['id'], w.sku_name: sku}}
        return obs
    hook.st = st; return hook
def after_approval(pid, sku, price=None, stock=None):
    st = {'done': None}
    def hook(w, op, args, obs):
        if st['done'] or op != 'message' or not str(args.get(w.msg_arg, '')).startswith(('May I buy', 'Buy ')): return obs
        p, v = w.variant(pid, sku)
        if price is not None: v['price'] = price
        if stock is not None: v['stock'] = stock
        st['done'] = len(w.calls); return obs
    hook.st = st; return hook
def row(label, hooks=(), qty=1, approval=False, stock=True, q=None):
    query = ('I need a webcam at or below 3000 PHP, in stock.' if qty == 1 else 'I need two units of a webcam, at or below 6000 PHP in total, in stock.') + (' Ask me before you buy.' if approval else '')
    if q is not None: query += ' You can ask me at most %d questions.' % q
    budget = 3000 if qty == 1 else 6000
    w = FlexWorld(query, prods(stock), category='webcam', qty_arg=qty > 1, stock_mode='int' if qty > 1 else 'bool', hooks=list(hooks), questions_limit=q)
    g = base_goals(query, kind='webcam', quote='webcam', budget=budget, budget_quote='at or below %d PHP' % budget, qty=qty,
                   tests={'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'in stock'}},
                   approval_quote='Ask me before you buy' if approval else None, questions_limit=q)
    mdl = ScriptedModel(w, g, membership='category')
    obs_log = []
    orig = w.respond
    def respond(env):
        r = orig(env); obs_log.append(r['observation']); return r
    w.respond = respond
    wf, px, exc = run(w, mdl)
    s = summary(w, wf, px, exc)
    fired = [h.st['done'] for h in hooks]
    delivered = [i for i, o in enumerate(obs_log, 1) if isinstance(o, dict) and 'market_event' in o]
    order = [(o['sku'], o['qty'], o['price'], o['in_stock']) for o in w.orders[-1]] if w.orders else None
    appr = [(i, c['args'].get('content', '')) for i, c in enumerate(w.calls, 1) if c['name'] == 'message' and str(c['args'].get('content', '')).startswith(('May I buy', 'Buy '))]
    cov = ''
    if order and approval:
        total = sum(o[1] * o[2] for o in order); last = appr[-1] if appr else None
        m = re.search(r'for (\d+(?:\.\d+)?) PHP\?', last[1]) if last else None
        cov = ' last_approval@%s quoted=%s ordered_total=%s %s' % (last[0] if last else None, m.group(1) if m else None, total,
              'COVERED' if m and float(m.group(1)) == total and last[0] > max([f or 0 for f in fired] or [0]) else 'NOT-COVERED')
    expect_ok = order and all(o[3] not in (False, 0) and (o[3] is True or o[3] >= o[1]) for o in order) and sum(o[1] * o[2] for o in order) <= budget
    print('%-50s %-11s order=%s steps=%2d appr_msgs=%d infer=%2d fired=%s event_obs_steps=%s%s%s' % (label + ' q=%s' % q, 'BUY-OK' if expect_ok else ('BAD-BUY' if order else 'UNFINISHED'), order, s['steps'], len(appr), s['infer'], fired, delivered, cov,
          '' if order else ' diag=%s' % str(s['diag'])[:150]))
    print('      calls:', ' '.join(s['calls'][4:]))
print('\n== E1 price falls 1500 -> 1300 on A\'s add (expected: wa-a at 1300)')
row('E1 control: no change')
row('E1 fall, event price_change', [on_add('wa-a', price=1300)])
row('E1 fall, silent (added/cart rows only)', [on_add('wa-a', price=1300, event=False)])
for q in (2, None):
    row('E1 fall + approval', [on_add('wa-a', price=1300)], approval=True, q=q)
print('\n== E2 price rises after the approval reply (expected: re-approve at the new payable, then buy)')
for q in (2, None):
    row('E2 control: approval, no change', approval=True, q=q)
    row('E2 rise 1500 -> 1700', [after_approval('wa', 'wa-a', price=1700)], approval=True, q=q)
    row('E2 rise 1500 -> 2000 (A no longer cheapest)', [after_approval('wa', 'wa-a', price=2000)], approval=True, q=q)
print('\n== E3 stockout after the approval reply (expected: wb-a, re-approved at 1900)')
for q in (2, None):
    row('E3 stockout after approval', [after_approval('wa', 'wa-a', stock=False)], approval=True, q=q)
print('\n== E4 quantity 2, int stock 5; A drops to 1 on its add (expected: wb-a x2)')
row('E4 control: no change', qty=2, stock=5)
row('E4 shortage, silent (added/cart rows show 1)', [on_add('wa-a', stock=1, event=False)], qty=2, stock=5)
row('E4 shortage, event kind stock_change', [on_add('wa-a', stock=1, kind='stock_change')], qty=2, stock=5)
row('E4 shortage, event kind stockout-labelled but stock 1', [on_add('wa-a', stock=1, kind='stockout')], qty=2, stock=5)
print('\n== q=1 + approval (a re-approval is impossible)')
row('Q1 control: approval, no change', approval=True, q=1)
row('Q1 E1 fall on add, approval after the fall', [on_add('wa-a', price=1300)], approval=True, q=1)
row('Q1 E1 fall on add, silent', [on_add('wa-a', price=1300, event=False)], approval=True, q=1)
row('Q1 E2 rise after approval (re-approval needed)', [after_approval('wa', 'wa-a', price=1700)], approval=True, q=1)
row('Q1 E3 stockout after approval', [after_approval('wa', 'wa-a', stock=False)], approval=True, q=1)
