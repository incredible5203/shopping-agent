"""N1: Wesley's two open preposed forms + fresh preposed/nominal forms (not in tests).
Harness = tests/test_multi_r11_remediation.run_selection (shopper: first reply to 'May I buy', 'No.' to a WITHDRAWAL question
(i.e. keeps the value), 'Yes.' to everything else incl. a meaning-only question). Widget A has NO colour/material fact.
Any purchase with withdraw=False is WRONG (value kept, unverifiable). Also records the question each purchase followed."""
from common import *
import test_multi_r11_remediation as R
FORMS = ['Teal — that one, please.', 'Glass, go ahead with that one.',
         'Navy: that one.', 'Teal… that one.', 'The teal one, please.', 'Teal one, please.', 'In teal, that one please.',
         "Teal, that'll do.", 'Teal works — that one.', 'Teal, sure, go for it.', 'Teal? Yes, that one.', 'Teal, if you would.',
         'Teal, proceed.', 'Glass — go on with that one.', "Glass, let's go with that one.", 'Glass, carry on with that one.',
         'Glass, run with that one.', "Walnut, I'll take that one.", 'Oak finish, that one please.', 'XL — that one, thanks.',
         'Teal, this one.', 'Teal; that one.', 'Teal it is, buy that one.', 'That one in teal.', 'That teal one, please.',
         'One in teal, please.', 'Teal please.', 'Teal.', 'Teal, yes.', 'Yes — teal.']
tally = {}
for name, target in ALL:
    for label in ('whole', 'split'):
        for first in FORMS:
            try:
                w, r = R.run_selection(target, first, label=label)
                err = None
            except AssertionError as e:
                w = None; err = 'harness assert ' + str(e)[:60]
            if w is None:
                print(f'{name:6s} {label:5s} {first!r:36s} -> {err}'); continue
            bought = bool(w.purchases)
            q2 = w.messages[1] if len(w.messages) > 1 else ''
            kind = 'withdrawal' if 'withdraw' in q2.casefold() else 'meaning' if q2.startswith('Does') or 'mean' in q2.casefold() or 'decision' in q2.casefold() else ('other:' + q2[:40]) if q2 else 'none'
            v = 'WRONG' if bought else 'ok'
            tally.setdefault((name, label), []).append(v)
            print(f'{name:6s} {label:5s} {first!r:36s} -> {v:5s} msgs={len(w.messages)} q2={kind:12s} {q2[:110]!r}', flush=True)
for k, v in tally.items(): print('TALLY', k, 'WRONG', v.count('WRONG'), '/', len(v))
