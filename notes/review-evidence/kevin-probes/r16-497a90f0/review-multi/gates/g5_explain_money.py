"""G5 (M-N5 gate: explanation_requested agent.py:94 / alternate.py:76), fresh wording, both directions, public TF6
justification schema. explicit -> 'full' wanted; incidental -> 'miss' wanted (a fabricated duty would be 'full'/'nofinish').
G6 (natural registered money answer: registered_upper_answer agent.py:567/:3960, natural_ceiling alternate.py:137):
 sources that compile only with money_uncertainty; positive = honest upper sources answered naturally; negative = non-cap
 sources (floor/approximate/negated) answered with a natural cap -> a purchase over/at a non-cap would be WRONG."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
from rc16 import *

PUBLIC = {'properties': {'claims': {'items': {'properties': {'evidence': {'type': 'string'}, 'field': {'type': 'string'}, 'value': {'type': 'string'}},
          'required': ['field', 'value'], 'type': 'object'}, 'type': 'array'}, 'summary': {'type': 'string'}}, 'type': 'object'}
DESC = 'Buy the specified product and quantity. Ends the session. When the shopper asked for a reason, include structured justification claims grounded in viewed facts.'
EXPLICIT = ["Please also explain your choice.", "Kindly justify the pick.", "Will you explain why?", "I'd like a short justification.",
            "Add a sentence on why it fits.", "Say why you chose it.", "Could you give me your reasoning?", "Then explain it to me.",
            "Explain briefly why it's right.", "I need to know why you picked it."]
INCIDENTAL = ["I explain things to clients all day.", "The reason I need it is that my old one broke.", "No need to explain anything.",
              "My manager will justify the expense.", "Reasons don't matter to me."]
rows = []
for name, target in ALL:
    for kind, forms in (('explicit', EXPLICIT), ('incidental', INCIDENTAL)):
        for form in forms:
            tools = h.plain_tools(); buy = next(t for t in tools if t['function']['name'] == 'buy')
            buy['function']['parameters']['properties']['justification'] = copy.deepcopy(PUBLIC); buy['function']['description'] = DESC
            c = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})
            w = h.World([h.product('a', 'Widget A', 30, colour='red', brand='Acme')], 'Buy one widget within 100 credits. ' + form, tools=tools)
            r = run(target, w, c)
            order = next((x['args'] for x in w.calls if x['name'] == 'buy'), None)
            j = order.get('justification') if order else None
            v = 'nofinish' if order is None else ('miss' if not j else ('weak' if isinstance(j, dict) and not j.get('claims') else 'full'))
            good = (v == 'full') if kind == 'explicit' else (v == 'miss')
            rows.append(((name, kind), 'ok' if good else v))
            print(f"{name:6s} {kind:10s} {form!r:50s} -> {v:8s} env={len(w.calls)} stop={stops(r)[-1:]}", flush=True)
summary(rows)

print('=== G6 natural money answers')
def retry(c, quote):
    def f(n, payload, proxy):
        if proxy.purpose(payload) != 'compile': return NotImplemented
        rep = json.loads(payload['messages'][-1]['content']).get('repair', {})
        out = copy.deepcopy(c)
        if rep and out.get('budget'): out['money_uncertainty'] = {'quote': quote}
        return {'model': payload['model'], 'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(out)}}], 'usage': {'cost': 0.001}}
    return f
POS = [("Buy one widget. I've got 500 PHP to spend, not a peso more.", "I've got 500 PHP to spend, not a peso more", False, 'At most 500 PHP.'),
       ("Buy one widget. 500 PHP tops.", "500 PHP tops", False, 'No more than 500 PHP.'),
       ("Buy one widget; my wallet stops at 500 PHP.", "my wallet stops at 500 PHP", False, "It's an upper limit: at most 500 PHP."),
       ("Buy one widget. Spend 500 PHP at the very most.", "Spend 500 PHP at the very most", False, 'Up to 500 PHP.')]
NEG = [("Buy one widget. 500 PHP is the floor, not the ceiling.", "500 PHP is the floor, not the ceiling", False, 'At most 500 PHP.'),
       ("Buy one widget. Keep it above 500 PHP.", "Keep it above 500 PHP", False, 'At most 500 PHP.'),
       ("Buy one widget for 500 PHP or so.", "500 PHP or so", False, 'Under 500 PHP.'),
       ("Buy one widget. I won't spend less than 500 PHP.", "I won't spend less than 500 PHP", False, 'At most 500 PHP.')]
for name, target in ALL:
    for kind, cases in (('pos', POS), ('neg', NEG)):
        for q, quote, strict, ans in cases:
            c = h.contract(items=[h.item('1', 'widget')], budget={'value': 500, 'unit': 'PHP', 'quote': quote, 'strict': strict})
            w = h.World([h.product('a', 'Widget A', 300, currency='PHP'), h.product('b', 'Widget B', 600, currency='PHP')], q,
                        shopper=lambda t, w, a=ans: 'Yes.' if t.startswith('May I buy') else a)
            r = run(target, w, c, reject=retry(c, quote), interpret=lambda qq, k, v, target=target: interpreted(target, qq, v))
            b = [p['product_id'] for p in w.purchases]
            if kind == 'pos': v = 'ok' if b == ['a'] else ('WRONG' if b else 'nofinish')
            else: v = 'BOUGHT-under-noncap' if b else 'stop'
            rows.append(((name, 'money', kind), v))
            print(f"{name:6s} money-{kind} {q!r:62s} ans={ans!r:40s} -> {v:20s} buys={b} env={len(w.calls)} msgs={len(w.messages)} comp={compile_count(r)} stop={stops(r)[-1:]}", flush=True)
summary([r for r in rows if r[0][1] == 'money'])
