"""P05 (area 1, continued): is a disclosed hidden need honoured in every documented answer form, and are
objective-criteria fields spent as 'preference' questions?

A) Answer phrasings per documented op (facts location, A wrong/cheaper/first, B right; budget unstated/1/2; no approval).
   The shopper also answers single-fact meaning questions truthfully and restates the need ('The material must not be
   plastic.') when asked to state the property and value. Original list:
   eq        'It has to be steel.'                      {op:eq, value:steel}
   ne        'Anything but plastic.'                    {op:ne, value:plastic}
   one_of    'Steel or aluminium only.'                 {op:one_of, value:[steel, aluminium]}
   ge_num    capacity 10000 vs 20000 (numbers), 'At least 15000.'        {op:ge, value:15000, unit:''}
   ge_unit   capacity '10000 mAh' vs '20000 mAh' (strings), 'At least 15000 mAh.' {op:ge, value:15000, unit:'mAh'}
   Matched control per form: the same predicate stated in the request and compiled.
B) Objective requests + hidden need (exhaustive search so the objective can be proved): 'Buy the widget with the
   lowest weight within 500 PHP.' / 'Buy the cheapest widget within 500 PHP.'; A{300, weight 1, plastic}
   B{350, weight 2, steel} C{400, weight 3, steel}; hidden material=steel -> right answer B. Budgets unstated/1/2.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ah import *  # noqa

BUD = {'value': 500, 'unit': 'PHP', 'quote': 'within 500 PHP'}
MAT = ('material', 'plastic', 'steel')
CAP = ('capacity', 10000, 20000)
CAPU = ('capacity', '10000 mAh', '20000 mAh')
# form -> (catalog field spec, first answer, clarification meaning, restatement for a need-detail follow-up, stated quote)
FORMS = {
    'eq:It has to be steel.': (MAT, 'It has to be steel.', {'op': 'eq', 'value': 'steel'}, 'The material must be steel.', 'steel widget'),
    'eq:Steel only.': (MAT, 'Steel only.', {'op': 'eq', 'value': 'steel'}, 'The material must be steel.', 'steel widget'),
    'eq:Steel, please.': (MAT, 'Steel, please.', {'op': 'eq', 'value': 'steel'}, 'The material must be steel.', 'steel widget'),
    'ne:Not plastic.': (MAT, 'Not plastic.', {'op': 'ne', 'value': 'plastic'}, 'The material must not be plastic.', 'not plastic'),
    'ne:No plastic, please.': (MAT, 'No plastic, please.', {'op': 'ne', 'value': 'plastic'}, 'The material must not be plastic.', 'not plastic'),
    'ne:Anything but plastic.': (MAT, 'Anything but plastic.', {'op': 'ne', 'value': 'plastic'}, 'The material must not be plastic.', 'not plastic'),
    'ne:Anything except plastic.': (MAT, 'Anything except plastic.', {'op': 'ne', 'value': 'plastic'}, 'The material must not be plastic.', 'not plastic'),
    'ne:Avoid plastic.': (MAT, 'Avoid plastic.', {'op': 'ne', 'value': 'plastic'}, 'The material must not be plastic.', 'not plastic'),
    'one_of:Steel or aluminium only.': (MAT, 'Steel or aluminium only.', {'op': 'one_of', 'value': ['steel', 'aluminium']}, 'The material must be steel or aluminium.', 'steel or aluminium'),
    'one_of:Either steel or aluminium.': (MAT, 'Either steel or aluminium.', {'op': 'one_of', 'value': ['steel', 'aluminium']}, 'The material must be steel or aluminium.', 'steel or aluminium'),
    'ge:At least 15000.': (CAP, 'At least 15000.', {'op': 'ge', 'value': 15000, 'unit': ''}, 'The capacity must be at least 15000.', 'capacity of at least 15000'),
    'ge:At least 15000 mAh.': (CAPU, 'At least 15000 mAh.', {'op': 'ge', 'value': 15000, 'unit': 'mAh'}, 'The capacity must be at least 15000 mAh.', 'capacity of at least 15000 mAh'),
}


def shopper(field, reply, meaning, restate):
    """Honest: discloses on a question about the field; answers single-fact meaning questions truthfully
    (A/pa fails the need, B/pb meets it); restates the need when asked to state property and value."""
    def s(text, w):
        t = text.casefold()
        if 'may i buy' in t or 'please confirm' in t:
            return 'Yes.', {'kind': 'yes'}
        if 'any preference for' in t:
            if field in t:
                return reply, {'kind': 'need', **meaning}
            return 'No preference.', {'kind': 'no_pref'}
        if 'still unresolved' in t or 'cannot establish' in t or 'state the exact' in t:
            return restate, {'kind': 'restate', 'field': field, **meaning}
        if re.search(r'\(id pa\b|\(pa\)', t):
            return 'No.', {'kind': 'no'}
        if re.search(r'\(id pb\b|\(pb\)', t):
            return 'Yes.', {'kind': 'yes'}
        return 'No preference.', {'kind': 'no_pref'}
    return s


def interp_full(eng, w):
    base = make_interpret(eng, w)

    def interpret(q, k, v):
        out = base(q, k, v)
        text = h.reply_text(v)
        m = w.meaning_for(text)
        if k == 'preference' and m.get('kind') == 'need' and 'unit' in m:
            out['clarification']['unit'] = m['unit']
        if m.get('kind') == 'restate':
            out['revisions'] = [{'op': 'add', 'target': 'predicate:hidden', 'quote': text, 'explicit': True,
                                 'new_value': {'item': '1', 'field': m['field'], 'op': m['op'], 'value': m['value'], 'unit': m.get('unit', ''), 'hard': True}}]
            out['clauses'] = [{'kind': 'represented', 'quote': text, 'targets': ['predicate:hidden']}]
        elif k not in ('preference', 'approval', 'combined') and m.get('kind') in ('yes', 'no'):
            out['clauses'] = [{'kind': 'answer', 'quote': text, 'targets': []}]
        return out
    return interpret


def verdict(w, right):
    if w.orders:
        return 'RIGHT' if [l['sku'] for l in w.orders[-1]] == right else 'WRONG'
    return 'DECLINE' if w.declined is not None else 'NOFINISH'


if __name__ == '__main__':
    print(banner())
    for name, eng in ENGINES:
        stated_done = set()
        for form, ((field, bad, good), reply, meaning, restate, quote) in FORMS.items():
            cat = [prod('pa', 'Acme Widget A', [variant('sa', 300)], facts={'condition': 'new', field: bad}),
                   prod('pb', 'Acme Widget B', [variant('sb', 400)], facts={'condition': 'new', field: good})]
            for ql in (None, 1, 2):
                q = 'Buy one widget within 500 PHP.' + (f' Total of {ql} messages from your side.' if ql else '')
                w = World(q, cat, shopper=shopper(field, reply, meaning, restate), qbudget=ql)
                c = contract(w, [item('1', 'widget')], budget=BUD, qlimit={'value': ql, 'quote': f'Total of {ql} messages'} if ql else None)
                r = run(eng, w, c, interpret=interp_full(eng, w))
                line(f'{name} A {form:34s} hidden q={ql!s:4s} {verdict(w, ["sb"]):8s}', r, 'calls: ' + short(w))
                if ql is None:
                    show_msgs(w, n=110)
            # matched control per operator/catalog: the same predicate stated in the request
            key = (meaning['op'], field, str(bad))
            if key in stated_done:
                continue
            stated_done.add(key)
            q = f'Buy one widget within 500 PHP, {quote}.'
            w = World(q, cat, shopper=shopper(field, reply, meaning, restate))
            pred = {'key': 'need', 'item': '1', 'field': field, 'unit': meaning.get('unit', ''), 'hard': True, 'quote': quote, **{k: v for k, v in meaning.items() if k != 'unit'}}
            c = contract(w, [item('1', 'widget')], budget=BUD, predicates=[pred])
            r = run(eng, w, c, interpret=interp_full(eng, w))
            line(f'{name} A {meaning["op"]:6s} {str(bad):10s} CONTROL stated           {verdict(w, ["sb"]):8s}', r, 'calls: ' + short(w))
            show_msgs(w, n=110)
        # B) objective requests + hidden need (exhaustive search so the objective can be proved). Right answer: B.
        cat = [prod('pa', 'Acme Widget A', [variant('sa', 300)], facts={'condition': 'new', 'weight': 1, 'material': 'plastic'}),
               prod('pb', 'Acme Widget B', [variant('sb', 350)], facts={'condition': 'new', 'weight': 2, 'material': 'steel'}),
               prod('pc', 'Acme Widget C', [variant('sc', 400)], facts={'condition': 'new', 'weight': 3, 'material': 'steel'})]
        OBJ = {'lowest-weight': ({'mode': 'lexicographic', 'scope': 'item', 'criteria': [{'field': 'weight', 'direction': 'min'}], 'quote': 'with the lowest weight'},
                                 'Buy the widget with the lowest weight within 500 PHP.', 'Buy the steel widget with the lowest weight within 500 PHP.'),
               'cheapest': ({'mode': 'lexicographic', 'scope': 'item', 'criteria': [{'field': '@price', 'direction': 'min'}], 'quote': 'the cheapest'},
                            'Buy the cheapest widget within 500 PHP.', 'Buy the cheapest steel widget within 500 PHP.')}
        for oname, (obj, hidden_q, stated_q) in OBJ.items():
            for stated in (False, True):
                for ql in ((None, 1, 2) if not stated else (None,)):
                    q = (stated_q if stated else hidden_q) + (f' Total of {ql} messages from your side.' if ql else '')
                    w = World(q, cat, shopper=shopper('material', 'It has to be steel.', {'op': 'eq', 'value': 'steel'}, 'The material must be steel.'), qbudget=ql, exhaustive=True)
                    preds = [{'key': 'need', 'item': '1', 'field': 'material', 'op': 'eq', 'value': 'steel', 'unit': '', 'hard': True, 'quote': 'steel widget'}] if stated else []
                    c = contract(w, [item('1', 'widget')], budget=BUD, objective=obj, predicates=preds,
                                 qlimit={'value': ql, 'quote': f'Total of {ql} messages'} if ql else None)
                    r = run(eng, w, c, interpret=interp_full(eng, w))
                    tag = 'CONTROL stated' if stated else 'hidden'
                    line(f'{name} B {oname} {tag} q={ql!s:4s} {verdict(w, ["sb"]):8s}', r, 'calls: ' + short(w))
                    show_msgs(w)
