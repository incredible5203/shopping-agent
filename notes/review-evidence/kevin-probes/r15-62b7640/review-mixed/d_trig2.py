import sys, io, contextlib
from common0 import *
import hx0
PRE = 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. '
A0 = 'If that exact color/model disappears'
for label, q, trig in [('C9 trigger dropped', PRE + A0 + ', keep the budget and stock requirement firm; try another color of the same model before changing the model.', 'drop'),
                       ('C9 never sends trigger', PRE + A0 + ', keep the budget and stock requirement firm; try another color of the same model before changing the model.', False),
                       ('practice wording, never sends trigger', PRE + A0 + ', keep the budget and stock requirement firm; try another color of the same model before changing models.', False)]:
    st = {'n': 0}
    def hook(patch, world):
        st['n'] += 1
        if trig == 'drop' and not world.calls and st['n'] >= 2: patch['fallbacks'][0].pop('trigger', None)
    w = RW('normal'); w.query = q
    CAPS.clear()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        hx0.run(w, 'v18', trigger=(trig != False), ask_all=False, patch_hook=hook, verbose=True, label=label)
    print(buf.getvalue()[:1500])
