"""Does X1's confirmation answer matter? DIS row 1 (value-bearing reply mislabelled optional), q=2; vary the shopper's
answer to X1's 'Did ... mean only no preference ...?' question. Prints the X1 identity."""
import sys, re, copy
sys.argv = ['x', 'x1', '2']
exec(open('f_nopref.py').read().split("print('##### %s qlimit=%s'")[0])
import x1worlds, x1model, x1common
from pathlib import Path
if '--old' in sys.orig_argv: x1common.AGENT = Path('/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/fresh/old/x1_v16.py')
print(x1common.agent_identity())
for ans in ['No, it needs a built-in microphone.', 'No.', 'Yes.', 'Not at all; the microphone must be built-in.']:
    class HW(x1worlds.FlexWorld):
        def __init__(self):
            prods = []
            for p in hcat.catalogue('facts', id_key='id'):
                p = copy.deepcopy(p)
                for v in p['variants']: v['stock'] = v.pop('in_stock')
                prods.append(p)
            super().__init__(query, prods, category='webcam', shopper=self.reply, questions_limit=q)
        def reply(self, text, world):
            if re.search(r'(?:require for|requirement for) (.+?)\?', text): return {'reply': VALUED[0]}
            if text.startswith('Did '): return {'reply': ans}
            return {'reply': 'Yes.'}
    w = HW()
    tests = {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'in stock'}}
    g = x1model.base_goals(w.query, kind='webcam', quote='webcam', budget=3000, budget_quote='at or below 3000 PHP', tests=tests, questions_limit=q)
    mdl = x1model.ScriptedModel(w, g, ask_fields=['microphone'], answer_rules={'microphone': lambda t: None}, membership='category')
    wf, px, exc = x1common.run(w, mdl)
    print('%-48s -> orders=%s calls=%s' % (ans, w.orders and w.orders[-1][0]['sku'], [c['name'] for c in w.calls][4:]))
