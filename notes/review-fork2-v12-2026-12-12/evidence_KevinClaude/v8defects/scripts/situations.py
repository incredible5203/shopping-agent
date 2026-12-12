"""M1: the race world's checkout/decline notes (situations) and how each group's runs ended.

Groups: train_v1 (race 50, fork_2 v0), train_v2 (race 51, fork_2 v8), sasu_v8, field.
Also: after a budget note, the final placed cart's total against the newest limit (over-limit orders; ratio > 10).
"""
import collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from common import *  # noqa
from notes_classify import classify  # noqa

LIMIT = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(?:usd[- ]?cents|cents|usd)", re.I)


def track(e):
    """Walk an episode: notes by class, budget limits, cart state, final placed cart and total."""
    cart = {}          # id -> qty
    prices = {}        # id -> latest price seen
    viewed_total = None
    mutated_after_view = False
    notes = []         # (step, class, text)
    limits = []        # (step, value)
    final = None
    reprice_blind = None
    last_note_step = None
    looked_after_note = False
    for k, s in enumerate(e['steps']):
        role = ROLE.get(s['tool'])
        obs = s['obs']
        if role in ('view', 'search') and isinstance(obs, (dict, list, str)):
            txt = str(obs)
            for m in re.finditer(r"id: (p-[0-9a-f]{12}) \|[^\n]*?(?:charge_amount|price_cents|charge_cents|price|list_price|fee|cost_amount|unit_charge): (\d+)", txt):
                prices[m.group(1)] = float(m.group(2))
            if isinstance(obs, dict):
                pid = next((v for v in obs.values() if isinstance(v, str) and ID.fullmatch(v)), None)
                pr = next((as_num(v) for kk, v in obs.items() if re.search(r'price|charge|fee|cost', kk, re.I) and as_num(v) is not None), None)
                if pid and pr is not None:
                    prices[pid] = pr
            if last_note_step is not None:
                looked_after_note = True
        if role == 'cart':
            req, mode = add_args(s['tool'], s['args'])
            parsed = cart_lines(obs) if isinstance(obs, dict) else None
            if parsed and parsed[0] and all(l and l[0] for l in parsed[0]):
                cart = {l[0]: (l[1] if l[1] is not None else 1.0) for l in parsed[0]}
                for l in parsed[0]:
                    if l[2] is not None:
                        prices[l[0]] = l[2]
            elif s['tool'] in ('AddToCart',):
                for lid, q in req:
                    if lid:
                        cur = cart.get(lid, 0.0)
                        cart[lid] = max(0.0, cur + (q or 1) * (-1 if mode == 'remove' else 1))
                        if isinstance(obs, dict):
                            ct = next((as_num(v) for kk, v in obs.items() if 'count' in kk.lower()), None)
                            if ct is not None:
                                cart[lid] = ct
            elif s['tool'] in ('addToCart',):
                for lid, q in req:
                    if lid and isinstance(obs, dict):
                        ct = as_num(obs.get('count'))
                        cart[lid] = ct if ct is not None else cart.get(lid, 0.0) + (q or 1)
            elif s['tool'] in ('stashToBasket',):
                for lid, q in req:
                    if lid:
                        ct = as_num(obs.get('item_amount')) if isinstance(obs, dict) else None
                        cart[lid] = ct if ct is not None else (q or 1)
            else:  # full-set tools without lines in the observation: StashItem, selectionAdd
                if req and isinstance(obs, dict) and not any(k2 for k2 in obs if 'error' in k2):
                    cart = {lid: (q if q is not None else 1.0) for lid, q in req if lid}
            cart = {i: q for i, q in cart.items() if q and q > 0}
            mutated_after_view = True
            if last_note_step is not None:
                looked_after_note = True
        if role == 'cartview':
            parsed = cart_lines(obs) if isinstance(obs, dict) else None
            if parsed:
                cart = {l[0]: (l[1] if l[1] is not None else 1.0) for l in parsed[0] if l and l[0]}
                for l in parsed[0]:
                    if l and l[0] and l[2] is not None:
                        prices[l[0]] = l[2]
                viewed_total = parsed[1]
                mutated_after_view = False
            if last_note_step is not None:
                looked_after_note = True
        if role in ('buy', 'decline') and s['notes']:
            for n in s['notes']:
                for c in classify(n):
                    notes.append((k, c, n))
                    if c == 'budget':
                        m = LIMIT.search(n)
                        if m:
                            limits.append((k, float(m.group(1).replace(',', ''))))
            last_note_step = k
            looked_after_note = False
        if role == 'buy' and not s['notes'] and not s['refusal']:
            if last_note_step is not None and any(c == 'reprice' for _, c, _ in notes):
                reprice_blind = not looked_after_note
            total = None
            if cart and all(i in prices for i in cart):
                total = sum(prices[i] * q for i, q in cart.items())
            final = {'cart': dict(cart), 'total': total, 'viewed_total': None if mutated_after_view else viewed_total, 'step': k}
    return notes, limits, final, reprice_blind


if __name__ == '__main__':
    eps = load()
    G = ['train_v1', 'train_v2', 'sasu_v8', 'field']
    table = collections.defaultdict(collections.Counter)
    budget_rows = []
    tasks_with = collections.defaultdict(set)
    for e in eps:
        g = who(e)
        notes, limits, final, blind = track(e)
        classes = sorted({c for _, c, _ in notes})
        key = (e['race'], g)
        table[key]['runs'] += 1
        table[key]['passed'] += e['passed']
        if notes:
            table[key]['with_note'] += 1
            table[key]['with_note_passed'] += e['passed']
        for c in classes:
            tasks_with[(e['race'], c)].add(e['task'])
            table[key][c] += 1
            table[key][c + '_passed'] += e['passed']
            table[key][c + '_' + str(e['cat'])] += 1
        if blind is not None:
            table[key]['reprice_rebuy'] += 1
            table[key]['reprice_rebuy_blind'] += blind
            table[key]['reprice_rebuy_blind_passed'] += bool(blind and e['passed'])
        if limits:
            lim = limits[-1][1]
            if e['term'] == 'placed_order' and final:
                tot = final['viewed_total'] if final['viewed_total'] is not None else final['total']
                over = tot is not None and tot > lim + 1e-9
                ratio = (tot / lim) if (tot is not None and lim) else None
                budget_rows.append((e['race'], g, e['task'], lim, tot, over, ratio, e['passed'], e['cat']))
                table[key]['budget_placed'] += 1
                table[key]['budget_placed_total_known'] += tot is not None
                table[key]['budget_placed_over'] += bool(over)
                table[key]['budget_placed_over_x10'] += bool(ratio and ratio > 10)
                table[key]['budget_placed_over_passed'] += bool(over and e['passed'])
            elif e['term'] == 'declined':
                table[key]['budget_declined'] += 1
    for r in '49 50 51'.split():
        print(f'== race {r}: tasks with a note class:', {c: len(tasks_with[(r, c)]) for c in ('reprice', 'stockout', 'budget', 'relax')})
        for g in G:
            t = table[(r, g)]
            if not t['runs']:
                continue
            print(f"  {g:9s} runs {t['runs']:5d} passed {t['passed']:4d} | any note {t['with_note']:4d} passed {t['with_note_passed']:4d}")
            for c in ('reprice', 'stockout', 'budget', 'relax'):
                if t[c]:
                    cats = {k[len(c) + 1:]: v for k, v in t.items() if k.startswith(c + '_') and k != c + '_passed'}
                    print(f"     {c:8s} runs {t[c]:4d} passed {t[c + '_passed']:4d} ({t[c + '_passed'] / t[c]:.0%})  {dict(sorted(cats.items(), key=lambda x: -x[1]))}")
            if t['reprice_rebuy']:
                print(f"     reprice then a clean buy: {t['reprice_rebuy']}, with no view/cart call after the note: {t['reprice_rebuy_blind']} (passed {t['reprice_rebuy_blind_passed']})")
            if t['budget_placed'] or t['budget_declined']:
                print(f"     budget note then placed {t['budget_placed']} (total known {t['budget_placed_total_known']}), over the new limit {t['budget_placed_over']} (passed anyway {t['budget_placed_over_passed']}), over 10x {t['budget_placed_over_x10']}; declined {t['budget_declined']}")
    print('\n== budget-note orders over the new limit (race, group, task, limit, total, ratio, passed, category)')
    for row in budget_rows:
        if row[5]:
            print('  ', row[0], row[1], row[2], row[3], row[4], f'{row[6]:.2f}' if row[6] else None, row[7], row[8])
    rat = [row[6] for row in budget_rows if row[6]]
    print('ratio total/limit over all budget-note orders: n', len(rat), 'max', max(rat) if rat else None, 'count >10', sum(1 for x in rat if x > 10), 'count >2', sum(1 for x in rat if x > 2))
