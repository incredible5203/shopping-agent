"""Planner-dependence of fresh consequence rejections: an ADAPTIVE scripted planner drops the trigger after its first
plan is rejected at step 0 (X0: second compile with no env call; X1: goals re-requested). Subset of p_trig cases.
Usage: p_trig2.py x0:v18 | x1:v16"""
import sys
PRE = 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. '
A0 = 'If that exact color/model disappears'
K = ', keep the budget and stock requirement firm; '
CASES = [('C9 before changing the model', PRE + A0 + K + 'try another color of the same model before changing the model.', A0),
         ('C13 please try another', PRE + A0 + K + 'please try another color of the same model before changing models.', A0),
         ('C18 comma not semicolon', PRE + A0 + ', keep the budget and stock requirement firm, try another color of the same model before changing models.', A0),
         ('B1 + If possible, fast shipping', PRE + A0 + K + 'try another color of the same model before changing models. If possible, I would like fast shipping.', A0),
         ('A is out of stock', PRE + 'If that exact color/model is out of stock' + K + 'try another color of the same model before changing models.', 'If that exact color/model is out of stock')]
eng, ver = sys.argv[1].split(':')
if eng == 'x0':
    from common0 import RW, run0
    def run(q, quote, mode):
        st = {'n': 0}
        def hook(patch, world):
            st['n'] += 1
            if not world.calls and st['n'] >= 2: st['drop'] = True
            if st.get('drop'): patch['fallbacks'][0].pop('trigger', None)
        w = RW(mode); w.query = q
        w, s = run0(w, ver, quote=quote, ask_all=False, patch_hook=hook)
        return w.outcome, len(w.calls)
else:
    from common1 import RW1, go
    from hx1 import trigger_goals
    def run(q, quote, mode):
        st = {'n': 0}
        w = RW1(mode, query=q)
        import hx1
        from hx1 import TModel
        def goals_fn(query):
            st['n'] += 1
            return trigger_goals(query, quote=quote, trigger=st['n'] == 1)
        w, wf = go(w, ver, model=TModel(w, goals_fn))
        return w.outcome, len(w.calls)
for label, q, quote in CASES:
    print('%s:%s %-34s %s' % (eng, ver, label, ' | '.join('%s: %s/%d' % ((m,) + run(q, quote, m)) for m in ('normal', 'stockout'))))
