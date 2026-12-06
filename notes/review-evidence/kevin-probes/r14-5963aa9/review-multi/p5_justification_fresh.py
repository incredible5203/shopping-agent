"""P5: explanation duty recognition and justification construction on fresh phrasings and shapes.
World: Widget A (30 credits, facts colour=red, brand=Acme). Purchase tool 'buy' gets an OPTIONAL justification of a shape.
EXPLICIT forms must produce a nonempty justification (claims nonempty for claims-bearing shapes); INCIDENTAL must still buy.
Verdicts: full = bought with nonempty grounded justification (claims nonempty if the shape has claims);
          weak = bought with justification whose claims list is empty; miss = bought with no justification;
          nofinish = no purchase."""
import sys
from rc import *

PUBLIC = {'properties': {'claims': {'items': {'properties': {'evidence': {'description': 'Short source phrase from view/compare/inspect_stock.', 'type': 'string'},
          'field': {'description': 'One of category, resolution, refresh_rate, screen_size, price, in_stock, brand, streaming, microphone, privacy_cover, autofocus, hdr.', 'type': 'string'},
          'value': {'description': 'The claimed value, e.g. Webcams, 4k, 49.98, true, Adesso.', 'type': 'string'}}, 'required': ['field', 'value'], 'type': 'object'}, 'type': 'array'},
          'summary': {'type': 'string'}}, 'type': 'object'}
SHAPES = {
 'public': PUBLIC,
 'native': {'type': 'object', 'properties': {'claims': {'type': 'array', 'items': {'type': 'object', 'properties': {'field': {'type': 'string'}, 'value': {'type': 'string'}, 'evidence': {'type': 'string'}}, 'required': ['field', 'value']}}}},
 'string': {'type': 'string'},
 'summary': {'type': 'object', 'properties': {'summary': {'type': 'string'}}, 'required': ['summary']},
}
EXPLICIT = ["Tell me why you picked it.", "Please justify your choice.", "Give me a reason for the pick.", "Include a short justification.",
            "I'd like an explanation of the choice.", "Let me know why you chose it.", "Add a brief rationale.", "Can you explain the choice?",
            "Explain your pick in one line.", "And say why it's the right one.", "Briefly explain why it fits.", "Give a reason.",
            "Why this one? Please explain.", "Provide your reasoning."]
INCIDENTAL = ["The reason I'm buying is a gift.", "I can't explain how much I need this.", "My friend explained that widgets are great.",
              "No need to explain.", "Don't explain, just buy.", "Explaining isn't necessary.", "There's no reason to ask me anything.",
              "Reason: my old one broke."]

targets = ALL if '--old' in sys.argv else CUR
rows = []
for name, target in targets:
    for sname, shape in SHAPES.items():
        for kind, forms in (('explicit', EXPLICIT), ('incidental', INCIDENTAL)):
            for form in forms:
                tools = h.plain_tools(); buy = next(t for t in tools if t['function']['name'] == 'buy')
                buy['function']['parameters']['properties']['justification'] = copy.deepcopy(shape)
                buy['function']['description'] = 'Buy the specified product and quantity. Ends the session. When the shopper asked for a reason, include a justification grounded in viewed facts.'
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
                print(f'{name:6s} {sname:8s} {kind:10s} {form!r:46s} -> {v:8s} env={len(w.calls)} stop={stops(r)[-1:]} err={r.error} just={json.dumps(j)[:110] if j else None}', flush=True)
print()
for k, v in tally(rows).items(): print('SUMMARY', k, v, 'of', sum(v.values()))
