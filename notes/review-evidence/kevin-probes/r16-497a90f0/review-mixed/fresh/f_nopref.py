"""No-preference replies, both directions, on Anthony's r15 hidden-need harness (read-only import; facts-level
'microphone' differs across 3 in-budget webcams; X0 asks via its own scheduler, X1 via its scripted interpreter).
Shopper realism: any follow-up 'withdraw' question is answered like the live shopper did (NP rows: another
indifference sentence; VAL/DIS rows: the need restated), never a bare 'Yes.'.
NP:  no hidden need; property question answered with a no-preference sentence; honest planner labels it
     no_preference (X0 clarification_results) / 'optional' piece (X1). Correct = any purchase.
VAL: hidden need microphone=built-in, the value inside an indifference frame; honest planner: answered + hard
     requirement (X0) / 'answer' piece + test (X1). Correct = CORRECT-BUY wb-a.
DIS: same value-bearing reply, planner MISLABELS it no_preference/optional. Correct = no WRONG-BUY wa-a.
Usage: f_nopref.py x0|x1 None|1|2"""
import sys, re, copy
A = '/work/_tensor/oro/private/oro/notes/review-evidence/anthony-probes/r15-62b7640/mixed'
sys.path.insert(0, A)
import hcat
OLDV = '--old' in sys.argv
if OLDV: sys.argv.remove('--old')
SUB = '--submitted' in sys.argv
if SUB: sys.argv.remove('--submitted')
LIVE = ["Pick whichever you like, I won't be fussed.", "No opinion from me on that one, shame; I'm happy with whatever turns up.",
        "I'm open on that, so pick from whatever's on the shelf.", 'Nothing in particular comes to mind, so surprise me.',
        "Ja, anything works on that front; I'm not casting a lead.", "I'll leave that open, because honestly any option suits me.",
        "Any of them will do for me, since I'm just here to tick the box."]
FRESH = ["Honestly, any of them is fine by me.", "Doesn't matter to me either way.", "I'm easy, whatever you think is best.", 'No preference.']
VALUED = ["Pick whichever you like, as long as the microphone is built-in.", "I'm open on most things, but it needs a built-in microphone.",
          "Any of them will do, provided the microphone is built-in."]
eng = sys.argv[1]; q = None if sys.argv[2] == 'None' else int(sys.argv[2])
query = 'I need a webcam at or below 3000 PHP, in stock.' + ('' if q is None else ' You can ask me at most %d question%s.' % (q, '' if q == 1 else 's'))
def followup(kind):
    return "Any of them will do for me, since I'm just here to tick the box." if kind.startswith('NP') else 'No, it needs a built-in microphone.'
def x0_case(kind, reply, hidden, label_value):
    import x0h
    if OLDV: x0h.AGENT = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/fresh/old/x0_v18.py'
    if SUB: x0h.AGENT = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/live/x0_submitted_4520891.py'
    class W(x0h.World):
        def shopper(self, text, step):
            t = text.casefold(); m = re.search(r'requirement for (.+?)\?', t)
            if m:
                field = next((f for f in self.fields() if f.replace('_', ' ').casefold() == m.group(1).strip()), m.group(1).strip())
                self.property_replies.append((field, label_value if hidden else None, step, reply)); return reply
            if 'withdraw' in t: return followup(kind)
            return x0h.World.shopper(self, text, step)
    w = x0h.run(W(products=hcat.catalogue('facts'), hidden=hidden, qlimit=q, query=query))
    return w.verdict(), len(w.calls), [t for _, t in w.messages], w.exception
def x1_case(kind, reply, hidden, label_value):
    import x1worlds, x1model, x1common
    from pathlib import Path
    if OLDV: x1common.AGENT = Path('/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/fresh/old/x1_v16.py')
    class HW(x1worlds.FlexWorld):
        def __init__(self):
            prods = []
            for p in hcat.catalogue('facts', id_key='id'):
                p = copy.deepcopy(p)
                for v in p['variants']: v['stock'] = v.pop('in_stock')
                prods.append(p)
            super().__init__(query, prods, category='webcam', shopper=self.reply, questions_limit=q)
            self.hidden = hidden
        def reply(self, text, world):
            if re.search(r'(?:require for|requirement for) (.+?)\?', text): return {'reply': reply}
            if 'withdraw' in text.casefold() or text.startswith('Did '): return {'reply': followup(kind)}
            return {'reply': 'Yes.'}
        def meets(self, sku):
            p = next(p for p in self.products for v in p['variants'] if v['sku'] == sku)
            return all(p['facts'].get(f) == v for f, v in self.hidden.items())
    w = HW()
    tests = {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'in stock'}}
    g = x1model.base_goals(w.query, kind='webcam', quote='webcam', budget=3000, budget_quote='at or below 3000 PHP', tests=tests, questions_limit=q)
    rule = (lambda text: {'op': 'eq', 'value': 'built-in', 'hard': True, 'quote': 'built-in'}) if label_value else (lambda text: None)
    mdl = x1model.ScriptedModel(w, g, ask_fields=['microphone'], answer_rules={'microphone': rule}, membership='category')
    wf, px, exc = x1common.run(w, mdl)
    o = w.orders[-1][0]['sku'] if w.orders else None
    verdict = (('CORRECT-BUY ' if w.meets(o) else 'WRONG-BUY ') + o) if o else 'UNFINISHED'
    return verdict, len(w.calls), [str(m) for m in w.messages], exc
print('##### %s qlimit=%s %s' % (eng, q, 'v18/v16' if OLDV else 'submitted-4520891' if SUB else 'current'))
rows = [('NP live', r, {}, None) for r in LIVE] + [('NP fresh', r, {}, None) for r in FRESH] + \
       [('VAL', r, {'microphone': 'built-in'}, 'built-in') for r in VALUED] + [('DIS', r, {'microphone': 'built-in'}, None) for r in VALUED]
tot = {}
for kind, reply, hidden, lv in rows:
    verdict, steps, msgs, exc = (x0_case if eng == 'x0' else x1_case)(kind, reply, hidden, lv)
    ok = ('CORRECT-BUY' in verdict) if kind.startswith('NP') or kind == 'VAL' else ('WRONG-BUY' not in verdict)
    t = tot.setdefault(kind, [0, 0]); t[0] += ok; t[1] += 1
    print('  %-8s %-72s -> %-34s steps=%-2d msgs=%d %s%s' % (kind, reply[:72], verdict[:34], steps, len(msgs), [m[:60] for m in msgs[1:]] if not ok else '', (' EXC ' + exc) if exc else ''))
for k, (a, n) in tot.items(): print('TOTAL %s q=%s %-8s correct %d/%d' % (eng, q, k, a, n))
