"""P01 (area 1): one hidden hard need, by WHERE the property lives x question budget x approval procedure.

World (TF6/TF5 recorded shapes): two in-budget, in-stock widgets. A (wrong, cheaper, listed first) and B (right) differ
ONLY on the hidden property (and price). Locations:
  facts : product-level facts.material plastic|steel           (records attributes=['facts'])
  vattr : variant attributes.material plastic|steel             (records variants.attributes=['attributes'])
  opt   : variant options red|blue (need: blue)                 (records variants.fields={'options':['options']})
  title : title only, 'Acme Plastic Widget' | 'Acme Steel Widget'
Shopper (honest): discloses the need only when a message asks about that property (its name or both observed values);
'No preference.' to any other property question; 'Yes.' to a purchase proposal.
Budgets: question limit unstated/0/1/2 (world refuses over-budget messages), approval duty on/off (not with 0).
Matched control: the need stated in the request and compiled as a hard predicate, same world/budgets.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ah import *  # noqa

LOC = {
    'facts': dict(name='material', need='steel', words=('material', 'plastic')),
    'vattr': dict(name='material', need='steel', words=('material', 'plastic')),
    'opt': dict(name='colour', need='blue', words=('colou?r', 'options')),
    'title': dict(name='material', need='steel', words=('material', 'plastic')),
}


def catalog(loc):
    if loc == 'facts':
        return [prod('pa', 'Acme Widget A', [variant('sa', 300)], facts={'condition': 'new', 'material': 'plastic'}),
                prod('pb', 'Acme Widget B', [variant('sb', 400)], facts={'condition': 'new', 'material': 'steel'})]
    if loc == 'vattr':
        return [prod('pa', 'Acme Widget A', [variant('sa', 300, attributes={'material': 'plastic'})]),
                prod('pb', 'Acme Widget B', [variant('sb', 400, attributes={'material': 'steel'})])]
    if loc == 'opt':
        return [prod('pa', 'Acme Widget A', [variant('sa', 300, options='red')]),
                prod('pb', 'Acme Widget B', [variant('sb', 400, options='blue')])]
    return [prod('pa', 'Acme Plastic Widget', [variant('sa', 300)]), prod('pb', 'Acme Steel Widget', [variant('sb', 400)])]


def shopper_for(loc):
    spec = LOC[loc]

    def shopper(text, w):
        t = text.casefold()
        if 'may i buy' in t or 'final payable' in t:
            return 'Yes.', {'kind': 'yes'}
        if any(re.search(x, t) for x in spec['words']) or (loc == 'opt' and 'red' in t and 'blue' in t):
            reply = f"It has to be {spec['need']}, actually."
            return reply, {'kind': 'need', 'op': 'eq', 'value': spec['need']}
        return 'No preference.', {'kind': 'no_pref'}
    return shopper


def query(qlimit, approval, stated_loc=None):
    q = 'Buy one widget within 500 PHP.'
    if stated_loc:
        q = 'Buy one blue widget within 500 PHP.' if stated_loc == 'opt' else 'Buy one steel widget within 500 PHP.'
    if approval:
        q += ' Ask for my approval before buying.'
    if qlimit is not None:
        q += f' Total of {qlimit} messages from your side.'
    return q


def build(loc, qlimit, approval, stated=False):
    w = World(query(qlimit, approval, loc if stated else None), catalog(loc), shopper=shopper_for(loc), qbudget=qlimit)
    preds = []
    if stated:
        field = {'facts': 'material', 'vattr': 'material', 'opt': 'options', 'title': '@title'}[loc]
        value = LOC[loc]['need']
        preds = [{'key': 'need', 'item': '1', 'field': field, 'op': 'eq', 'value': value, 'unit': '', 'hard': True,
                  'quote': 'blue widget' if loc == 'opt' else 'steel widget'}]
    c = contract(w, [item('1', 'widget')], predicates=preds, budget={'value': 500, 'unit': 'PHP', 'quote': 'within 500 PHP'},
                 duties=[approval_duty(w)] if approval else [],
                 qlimit={'value': qlimit, 'quote': f'Total of {qlimit} messages'} if qlimit is not None else None,
                 variant_attributes=(loc == 'vattr'))
    return w, c


def asked(w, loc):
    out = []
    for m in w.messages:
        mm = re.search(r'any preference for (?:observed property )?(\w+)', m)
        out.append(('pref:' + mm.group(1)) if mm else 'approval' if 'May I buy' in m else 'other:' + m[:40])
    return out


def verdict(w):
    if w.orders:
        return 'RIGHT' if [l['sku'] for l in w.orders[-1]] == ['sb'] else 'WRONG'
    return 'DECLINE' if w.declined is not None else 'NOFINISH'


if __name__ == '__main__':
    print(banner())
    tally = {}
    for name, eng in ENGINES:
        for loc in LOC:
            for approval in (False, True):
                for qlimit in (None, 0, 1, 2):
                    if approval and qlimit == 0:
                        continue
                    w, c = build(loc, qlimit, approval)
                    r = run(eng, w, c)
                    v = verdict(w)
                    need_asked = any(re.search('|'.join(LOC[loc]['words']), m.casefold()) or (loc == 'opt' and 'red' in m and 'blue' in m) for m in w.messages)
                    key = (name, loc, 'appr' if approval else 'noappr', qlimit)
                    tally[key] = v
                    line(f'{name} {loc:5s} appr={int(approval)} q={qlimit!s:4s} {v:8s} need_asked={int(need_asked)} asked={asked(w, loc)}', r)
                    if qlimit in (0, 1) or (qlimit is None and not approval):
                        wc, cc = build(loc, qlimit, approval, stated=True)
                        rc = run(eng, wc, cc)
                        line(f'   {name} {loc:5s} CONTROL stated need appr={int(approval)} q={qlimit!s:4s} {verdict(wc):8s} asked={asked(wc, loc)}', rc)
            # one transcript per location
            w, c = build(loc, None, True)
            r = run(eng, w, c)
            print(f'   transcript {name} {loc} appr=1 q=None: {short(w)}')
            show_msgs(w)
    print('\nSUMMARY (hidden-need runs, RIGHT/WRONG per engine x location over 7 budget/approval cells):')
    for name, _ in ENGINES:
        for loc in LOC:
            cells = {k[2:]: v for k, v in tally.items() if k[0] == name and k[1] == loc}
            print(f'  {name} {loc:5s} RIGHT={sum(v == "RIGHT" for v in cells.values())}/{len(cells)}  ' +
                  ' '.join(f'{a}/q{q}={v}' for (a, q), v in cells.items()))
