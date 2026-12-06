"""P02 (area 1, continued): several differing properties, label dependence, refusal-with-need, TF5-style not-dominated.

All worlds TF6/TF5 shapes; the hidden property lives in product facts (the location both engines handle, P01).
Shopper: discloses only when asked about the hidden property; 'No preference.' to other property questions;
'Yes.' to purchase proposals (S7: refuses a proposal for a product that violates the need and states it).
S1 two_props_hidden_2nd : A{colour red, material plastic} B{colour blue, material steel}; hidden material (ranked 2nd)
S2 two_props_hidden_1st : A{colour red, weight light} B{colour blue, weight heavy}; hidden colour=blue (ranked 1st)
S3 three_props          : A{colour red, finish matte, material plastic} B{blue, gloss, steel}; hidden material (3rd)
S4 three_props label=no : S3 with reply.answer='no' (instead of 'unknown') for 'No preference.' to a preference question
S5 three_cands          : A{plastic, red} B{steel, red} C{plastic, blue}; hidden material
S6 waste_after_answer   : A{material plastic, options red} B{steel, blue}; hidden material; is a non-distinguishing
                          property asked after the answer leaves one feasible candidate?
S7 refusal_with_need    : approval duty; shopper answers 'No, it has to be steel.' to a proposal for the plastic one
                          (team-suite format: refuse clause + represented need + predicate add); facts and title-only.
S8 tf5_pareto_hidden    : not-dominated on refresh rate/size/price; three non-dominated monitors + one dominated IPS
                          monitor; hidden hard need panel=IPS, met by exactly one non-dominated monitor (B).
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ah import *  # noqa


def two(fa, fb, titles=('Acme Widget A', 'Acme Widget B'), cat='widget', opts=(None, None)):
    return [prod('pa', titles[0], [variant('sa', 300, options=opts[0])], facts={'condition': 'new', **fa}, category=cat),
            prod('pb', titles[1], [variant('sb', 400, options=opts[1])], facts={'condition': 'new', **fb}, category=cat)]


SC = {
    'S1': dict(cat=two({'colour': 'red', 'material': 'plastic'}, {'colour': 'blue', 'material': 'steel'}), hidden=('material', 'steel', 'plastic')),
    'S2': dict(cat=two({'colour': 'red', 'weight': 'light'}, {'colour': 'blue', 'weight': 'heavy'}), hidden=('colour', 'blue', 'red')),
    'S3': dict(cat=two({'colour': 'red', 'finish': 'matte', 'material': 'plastic'}, {'colour': 'blue', 'finish': 'gloss', 'material': 'steel'}), hidden=('material', 'steel', 'plastic')),
    'S4': dict(cat=two({'colour': 'red', 'finish': 'matte', 'material': 'plastic'}, {'colour': 'blue', 'finish': 'gloss', 'material': 'steel'}), hidden=('material', 'steel', 'plastic'), label='no'),
    'S5': dict(cat=two({'material': 'plastic', 'colour': 'red'}, {'material': 'steel', 'colour': 'red'}) +
               [prod('pc', 'Acme Widget C', [variant('sc', 350)], facts={'condition': 'new', 'material': 'plastic', 'colour': 'blue'})], hidden=('material', 'steel', 'plastic')),
    'S6': dict(cat=two({'material': 'plastic'}, {'material': 'steel'}, opts=('red', 'blue')), hidden=('material', 'steel', 'plastic')),
}


def shopper_for(field, need, bad, refuse_need=False, title_mode=False):
    def shopper(text, w):
        t = text.casefold()
        if 'may i buy' in t or 'final payable' in t:
            if refuse_need and (bad in t or ('(id pa' in t)):
                return f'No, it has to be {need}.', {'kind': 'no', 'need': {'field': '@title' if title_mode else field, 'value': need, 'quote': f'it has to be {need}', 'part': 'No'}}
            return 'Yes.', {'kind': 'yes'}
        if field in t or (bad in t and need in t):
            return f'It has to be {need}, actually.', {'kind': 'need', 'op': 'eq', 'value': need}
        return 'No preference.', {'kind': 'no_pref'}
    return shopper


def interp_with_need(eng, w, label):
    base = make_interpret(eng, w, ('1',), label)

    def interpret(question, kind, reply):
        out = base(question, kind, reply)
        text = h.reply_text(reply)
        m = w.meaning_for(text)
        if m.get('need') and kind in ('approval', 'combined'):
            nd = m['need']
            out['clauses'] = [response_clause(eng, question, nd['part'], 'no', ('1',)),
                              {'kind': 'represented', 'quote': nd['quote'], 'targets': ['predicate:hidden']}]
            out['revisions'] = [{'op': 'add', 'target': 'predicate:hidden', 'quote': nd['quote'], 'explicit': True,
                                 'new_value': {'item': '1', 'field': nd['field'], 'op': 'eq', 'value': nd['value'], 'unit': '', 'hard': True}}]
        return out
    return interpret


def q_text(base, qlimit, approval):
    q = base + (' Ask for my approval before buying.' if approval else '')
    return q + (f' Total of {qlimit} messages from your side.' if qlimit is not None else '')


def kinds(w):
    out = []
    for m in w.messages:
        mm = re.search(r'any preference for (?:observed property )?(\w+)', m)
        out.append(('pref:' + mm.group(1)) if mm else 'approval' if 'May I buy' in m else 'other:' + m[:50])
    return out


def go(label, eng, w, c, right, interpret=None, pref_label='unknown'):
    kw = {'interpret': interpret} if interpret else {}
    r = run(eng, w, c, pref_label=pref_label, **kw)
    got = [l['sku'] for l in w.orders[-1]] if w.orders else None
    v = 'RIGHT' if got == right else 'WRONG' if got else ('DECLINE' if w.declined is not None else 'NOFINISH')
    line(f'{label} {v:8s} asked={kinds(w)}', r)
    return v, w


if __name__ == '__main__':
    print(banner())
    BUD = {'value': 500, 'unit': 'PHP', 'quote': 'within 500 PHP'}
    res = {}
    for name, eng in ENGINES:
        for sc, spec in SC.items():
            field, need, bad = spec['hidden']
            budgets = (None, 3, 4) if sc in ('S3', 'S4') else (None, 1, 2)
            for shape in (('cart', 'direct') if sc in ('S1', 'S3', 'S4', 'S5') else ('cart',)):
                for approval in (False, True):
                    for ql in budgets:
                        w = World(q_text('Buy one widget within 500 PHP.', ql, approval), spec['cat'], shopper=shopper_for(field, need, bad), qbudget=ql,
                                  direct=(shape == 'direct'))
                        c = contract(w, [item('1', 'widget')], budget=BUD, duties=[approval_duty(w)] if approval else [],
                                     qlimit={'value': ql, 'quote': f'Total of {ql} messages'} if ql is not None else None)
                        v, w = go(f'{name} {sc}/{shape} appr={int(approval)} q={ql!s:4s}', eng, w, c, ['sb'], pref_label=spec.get('label', 'unknown'))
                        res[(name, sc + '/' + shape, approval, ql)] = (v, len(w.messages))
        # S7 refusal with a stated need, facts vs title-only
        for loc in ('facts', 'title'):
            cat = two({'material': 'plastic'}, {'material': 'steel'}) if loc == 'facts' else \
                [prod('pa', 'Acme Plastic Widget', [variant('sa', 300)]), prod('pb', 'Acme Steel Widget', [variant('sb', 400)])]
            for ql in (None, 1, 2):
                w = World(q_text('Buy one widget within 500 PHP.', ql, True), cat, qbudget=ql,
                          shopper=shopper_for('material', 'steel', 'plastic', refuse_need=True, title_mode=(loc == 'title')))
                c = contract(w, [item('1', 'widget')], budget=BUD, duties=[approval_duty(w)],
                             qlimit={'value': ql, 'quote': f'Total of {ql} messages'} if ql is not None else None)
                v, w = go(f'{name} S7 refusal_with_need loc={loc} q={ql!s:4s}', eng, w, c, ['sb'], interpret=interp_with_need(eng, w, 'unknown'))
                res[(name, 'S7' + loc, True, ql)] = (v, len(w.messages))
                if ql in (1, 2):
                    show_msgs(w)
        # S8 TF5-style not-dominated with hidden panel=IPS
        mons = [prod('ma', 'Koorui 27 inch Gaming Monitor', [variant('va', 9000)], category='monitor', facts={'condition': 'new', 'refresh_rate': 165, 'size': 27, 'panel': 'VA'}),
                prod('mb', 'Xiaomi 32 inch Gaming Monitor', [variant('vb', 9500)], category='monitor', facts={'condition': 'new', 'refresh_rate': 144, 'size': 32, 'panel': 'IPS'}),
                prod('mc', 'Titan Army 24 inch Gaming Monitor', [variant('vc', 12000)], category='monitor', facts={'condition': 'new', 'refresh_rate': 200, 'size': 24, 'panel': 'VA'}),
                prod('md', 'Expose 24 inch Gaming Monitor', [variant('vd', 13000)], category='monitor', facts={'condition': 'new', 'refresh_rate': 144, 'size': 24, 'panel': 'IPS'})]
        base = ('I want a gaming monitor within 15000 PHP, in stock. Do not choose an option that is strictly worse than another '
                'available monitor on refresh rate, screen size, and price.')
        obj = {'mode': 'pareto', 'scope': 'item', 'criteria': [{'field': 'refresh_rate', 'direction': 'max'}, {'field': 'size', 'direction': 'max'}, {'field': '@price', 'direction': 'min'}],
               'quote': 'Do not choose an option that is strictly worse than another available monitor on refresh rate, screen size, and price'}
        for exh in (False, True):
            for stated in (False, True):
                for ql in ((None, 1, 2) if not stated else (0,)):
                    q = q_text(base if not stated else base.replace('a gaming monitor', 'an IPS gaming monitor'), ql, False)
                    w = World(q, mons, shopper=shopper_for('panel', 'IPS', 'VA'), qbudget=ql, exhaustive=exh)
                    preds = [{'key': 'ips', 'item': '1', 'field': 'panel', 'op': 'eq', 'value': 'IPS', 'unit': '', 'hard': True, 'quote': 'IPS gaming monitor'}] if stated else []
                    c = contract(w, [item('1', 'monitor', 'gaming monitor')], predicates=preds, budget={'value': 15000, 'unit': 'PHP', 'quote': 'within 15000 PHP'}, objective=obj,
                                 qlimit={'value': ql, 'quote': f'Total of {ql} messages'} if ql is not None else None)
                    tag = ('CONTROL stated' if stated else 'hidden') + ('/exhaustive' if exh else '/recorded')
                    v, w = go(f'{name} S8 tf5_pareto {tag} q={ql!s:4s}', eng, w, c, ['vb'])
                    print('      calls:', short(w))
                    res[(name, 'S8' + tag, False, ql)] = (v, len(w.messages))
        # S10: five differing properties, hidden one ranked 5th (alphabetical tie-break), cart vs direct, no approval
        fa = {'colour': 'red', 'finish': 'matte', 'grip': 'soft', 'length': 'short', 'material': 'plastic'}
        fb = {'colour': 'blue', 'finish': 'gloss', 'grip': 'hard', 'length': 'long', 'material': 'steel'}
        for shape in ('cart', 'direct'):
            for ql in (None, 5):
                w = World(q_text('Buy one widget within 500 PHP.', ql, False), two(fa, fb), shopper=shopper_for('material', 'steel', 'plastic'), qbudget=ql, direct=(shape == 'direct'))
                c = contract(w, [item('1', 'widget')], budget=BUD, qlimit={'value': ql, 'quote': f'Total of {ql} messages'} if ql is not None else None)
                v, w = go(f'{name} S10 five_props/{shape} q={ql!s:4s}', eng, w, c, ['sb'])
                res[(name, 'S10/' + shape, False, ql)] = (v, len(w.messages))
        # matched control for the direct-buy shape: need stated in the request (S3 catalog)
        w = World('Buy one steel widget within 500 PHP.', SC['S3']['cat'], shopper=shopper_for('material', 'steel', 'plastic'), direct=True)
        c = contract(w, [item('1', 'widget')], budget=BUD, predicates=[{'key': 'need', 'item': '1', 'field': 'material', 'op': 'eq', 'value': 'steel', 'unit': '', 'hard': True, 'quote': 'steel widget'}])
        v, w = go(f'{name} S3/direct CONTROL stated need q=None', eng, w, c, ['sb'])
        res[(name, 'S3/direct CONTROL', False, None)] = (v, len(w.messages))
        # S9 note: request lead verb in front of the money clause (same class as Kevin r14 M-N1; recorded, not a new finding)
        for lead in ('Want a', 'Need a', 'Looking for a', "I'm looking for a", "I'd like a", 'I want a', 'Buy one'):
            q = f'{lead} widget within 500 PHP.'
            w = World(q, SC['S1']['cat'], shopper=shopper_for('material', 'steel', 'plastic'))
            c = contract(w, [item('1', 'widget')], budget=BUD)
            r = run(eng, w, c)
            line(f'{name} S9 lead={lead!r:22s}', r)
    print('\nSUMMARY  (verdict, messages) per cell')
    keys = sorted({k[1:] for k in res}, key=str)
    for k in keys:
        print(f'  {k[0]:12s} appr={int(k[1])} q={k[2]!s:4s} ' + '  '.join(f'{n}={res.get((n,) + k)}' for n, _ in ENGINES))
