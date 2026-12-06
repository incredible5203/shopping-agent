"""X0: trigger-phrase generality, and the cost of an unsupported (but honest) trigger in an episode that would otherwise buy."""
from hx0 import *
base = 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. {c}, keep the budget and stock requirement firm; try another color of the same model before changing models.'
for c in ['If that exact color/model disappears', 'If that exact model/color disappears', 'If that exact color/model sells out', 'If the red BL22B disappears', 'Should that exact color/model disappear']:
    for mode in ('stockout', 'normal'):
        w = RecordedTF6World(mode); w.query = base.format(c=c)
        run(w, quote=c, ask_all=False, label='%-8s "%s" +trigger' % (mode, c), verbose=False)
w = RecordedTF6World('normal'); w.query = base.format(c='If that exact model/color disappears')
run(w, trigger=False, ask_all=False, label='normal   "model/color" NO trigger (control)', verbose=False)
