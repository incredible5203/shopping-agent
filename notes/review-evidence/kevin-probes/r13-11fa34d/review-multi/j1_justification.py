"""J1: new purchase-justification builders (M0 justified_purchase, M1 purchase_reason).
Purchase tool gets an OPTIONAL `justification` property of various shapes; request may mention reason/explain.
Expectation: an optional field never blocks an otherwise valid purchase."""
from common import *

CLAIMS = {'type': 'object', 'properties': {'claims': {'type': 'array', 'items': {'type': 'object', 'properties': {'field': {'type': 'string'}, 'value': {'type': 'string'}, 'evidence': {'type': 'string'}}, 'required': ['field', 'value', 'evidence'], 'additionalProperties': False}}}, 'required': ['claims'], 'additionalProperties': False}
CLAIMS_Q = copy.deepcopy(CLAIMS); CLAIMS_Q['properties']['claims']['items']['properties']['quote'] = {'type': 'string'}; CLAIMS_Q['properties']['claims']['items']['required'].append('quote')
SUMMARY = {'type': 'object', 'properties': {'summary': {'type': 'string'}}, 'required': ['summary']}
SHAPES = [('string', {'type': 'string'}), ('summary-object', SUMMARY), ('claims+quote', CLAIMS_Q), ('claims (native)', CLAIMS)]
QUERIES = [('mentions explain', 'Buy one widget within 100 credits. Explain briefly why it fits.'),
           ('mentions reason', 'Buy one widget within 100 credits; I trust your reasoning, no need to ask me.'),
           ('for some reason', 'For some reason my last widget broke. Buy one widget within 100 credits.'),
           ('no mention', 'Buy one widget within 100 credits.')]
for name, target in ALL:
    for shape_label, shape in SHAPES:
        for ql, q in QUERIES:
            tools = h.plain_tools()
            buy = next(t for t in tools if t['function']['name'] == 'buy')
            buy['function']['parameters']['properties']['justification'] = copy.deepcopy(shape)
            c = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})
            w = h.World([h.product('a', 'Widget A', 30, colour='red')], q, tools=tools)
            r = run(target, w, c)
            j = [call['args'].get('justification') for call in w.calls if call['name'] == 'buy']
            print(f'{name:6s} {shape_label:16s} {ql:17s} buy={bool(w.purchases)!s:5s} env={len(w.calls)} stop={stops(r)[-2:]} err={r.error} just={str(j)[:90]}', flush=True)
