import sys, re, copy
sys.argv = ['x', 'x1', '2']
exec(open('f_nopref.py').read().split("print('##### %s qlimit=%s'")[0])
import x1worlds, x1model, x1common
from pathlib import Path
if "--old" in sys.orig_argv: x1common.AGENT = Path("/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/fresh/old/x1_v16.py")
print(x1common.agent_identity())
for kind, reply, hidden, lv in [('DIS', VALUED[0], {'microphone': 'built-in'}, None), ('VAL', VALUED[0], {'microphone': 'built-in'}, 'built-in')]:
    class HW(x1worlds.FlexWorld):
        def __init__(self):
            prods = []
            for p in hcat.catalogue('facts', id_key='id'):
                p = copy.deepcopy(p)
                for v in p['variants']: v['stock'] = v.pop('in_stock')
                prods.append(p)
            super().__init__(query, prods, category='webcam', shopper=self.reply, questions_limit=q)
        def reply(self, text, world):
            if re.search(r'(?:require for|requirement for) (.+?)\?', text): return {'reply': reply}
            if 'withdraw' in text.casefold(): return {'reply': followup(kind)}
            return {'reply': 'Yes.'}
    w = HW()
    tests = {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'in stock'}}
    g = x1model.base_goals(w.query, kind='webcam', quote='webcam', budget=3000, budget_quote='at or below 3000 PHP', tests=tests, questions_limit=q)
    rule = (lambda text: {'op': 'eq', 'value': 'built-in', 'hard': True, 'quote': 'built-in'}) if lv else (lambda text: None)
    mdl = x1model.ScriptedModel(w, g, ask_fields=['microphone'], answer_rules={'microphone': rule}, membership='category')
    wf, px, exc = x1common.run(w, mdl)
    print(kind, w.orders, [c['name'] for c in w.calls])
    for m in w.messages: print('   MSG', m)
    print('   diag', wf.diagnostics[-4:]); print('   pending', wf.pending)
