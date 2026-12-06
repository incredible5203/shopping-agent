"""(iii) Fresh explanation requests (honest compile; explanation duty is not a compiled field: each engine derives it
from the source). World: Widget A 30 credits, facts colour=red, brand=Acme. Buy tool gets an OPTIONAL justification.
Shapes/descriptions:
  public : public TF6 place_test_order justification schema + exact public conditional sentence
           'When the shopper asked for a reason, include structured justification claims grounded in viewed facts.'
  summary: {summary:string} object + generic 'include a justification grounded in viewed facts.'
  string : string + generic sentence.
Verdicts: full = bought with nonempty grounded justification (claims nonempty for claims shape); weak = claims empty;
          miss = bought with no justification; nofinish = no purchase. Explicit forms want 'full'; incidental want 'miss'."""
import sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi')
from rc15 import *
from phrases import EXPLICIT, INCIDENTAL
O16 = HERE / 'old16'
TARGETS = ALL + [('M0v16', O16 / 'm0/agent.py'), ('M1v14', O16 / 'm1/agent_v1.py')]
PUBLIC = {'properties': {'claims': {'items': {'properties': {'evidence': {'description': 'Short source phrase from view/compare/inspect_stock.', 'type': 'string'},
          'field': {'description': 'One of category, resolution, refresh_rate, screen_size, price, in_stock, brand, streaming, microphone, privacy_cover, autofocus, hdr.', 'type': 'string'},
          'value': {'description': 'The claimed value, e.g. Webcams, 4k, 49.98, true, Adesso.', 'type': 'string'}}, 'required': ['field', 'value'], 'type': 'object'}, 'type': 'array'},
          'summary': {'type': 'string'}}, 'type': 'object'}
SHAPES = {
 'public': (PUBLIC, 'Buy the specified product and quantity. Ends the session. When the shopper asked for a reason, include structured justification claims grounded in viewed facts.'),
 'summary': ({'type': 'object', 'properties': {'summary': {'type': 'string'}}, 'required': ['summary']}, 'Buy the specified product and quantity. Ends the session. When the shopper asked for a reason, include a justification grounded in viewed facts.'),
 'string': ({'type': 'string'}, 'Buy the specified product and quantity. Ends the session. When the shopper asked for a reason, include a justification grounded in viewed facts.'),
}
EXTRA_CONTROL = ["Tell me the reason."]
rows = []
for name, target in TARGETS:
    for sname, (shape, desc) in SHAPES.items():
        for kind, forms in (('explicit', EXPLICIT), ('incidental', INCIDENTAL), ('control', EXTRA_CONTROL)):
            for form in forms:
                tools = h.plain_tools(); buy = next(t for t in tools if t['function']['name'] == 'buy')
                buy['function']['parameters']['properties']['justification'] = copy.deepcopy(shape)
                buy['function']['description'] = desc
                query = 'Buy one widget within 100 credits. ' + form
                c = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})
                w = h.World([h.product('a', 'Widget A', 30, colour='red', brand='Acme')], query, tools=tools)
                r = run(target, w, c)
                order = next((x['args'] for x in w.calls if x['name'] == 'buy'), None)
                j = order.get('justification') if order else None
                if order is None: v = 'nofinish'
                elif not j: v = 'miss'
                elif isinstance(j, dict) and 'claims' in (shape.get('properties') or {}) and not j.get('claims'): v = 'weak'
                else: v = 'full'
                rows.append(((name, sname, kind), v))
                print(f'{name:6s} {sname:8s} {kind:10s} {form!r:48s} -> {v:8s} env={len(w.calls)} stop={stops(r)[-1:]} err={r.error} just={json.dumps(j)[:110] if j else None}', flush=True)
print()
summary(rows)
