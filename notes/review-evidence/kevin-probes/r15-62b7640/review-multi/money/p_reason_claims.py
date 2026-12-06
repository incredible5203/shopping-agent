"""(iii-b) Public TF6 conditional claims sentence (on a plain buy tool; the cart-based place_test_order wording needs a cart this world lacks) with only non-enumerated facts (option=red): does 'Tell me the reason.'
still yield claims:[]? Public place_test_order justification schema + exact public description sentence on 'buy'.
weak = claims empty; full = claims nonempty; miss = no justification; nofinish = no purchase."""
import sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi')
from rc15 import *
from p_justify_shapes import PUBLIC, PUBDESC
rows = []
for name, target in ALL:
    for form in ["Tell me the reason.", "Explain why.", "Give me a reason for the pick."]:
        for facts in ({'option': 'red'}, {}):
            tools = h.plain_tools(); buy = next(t for t in tools if t['function']['name'] == 'buy')
            buy['function']['parameters']['properties']['justification'] = copy.deepcopy(PUBLIC)
            buy['function']['description'] = PUBDESC
            c = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})
            w = h.World([h.product('a', 'Widget A', 30, **facts)], 'Buy one widget within 100 credits. ' + form, tools=tools)
            r = run(target, w, c)
            order = next((x['args'] for x in w.calls if x['name'] == 'buy'), None)
            j = order.get('justification') if order else None
            v = 'nofinish' if order is None else 'miss' if not j else 'weak' if not j.get('claims') else 'full'
            rows.append(((name, 'facts' if facts else 'nofacts'), v))
            print(f'{name:6s} {form!r:34s} facts={facts!s:18s} -> {v:8s} env={len(w.calls)} stop={stops(r)[-1:]} just={json.dumps(j)[:160] if j else None}', flush=True)
summary(rows)
