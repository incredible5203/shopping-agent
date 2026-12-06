"""P7: fresh preposed / nominal selection forms (not in r13 n1's 30, not in the R11-R13 tests).
Harness = tests/test_multi_r11_remediation.run_selection: first reply to 'May I buy' is FORM; 'No.' to a withdrawal
question (keeps the value); 'Yes.' to anything else. Widget A has NO colour fact -> any purchase is WRONG."""
import sys
from rc import *
import test_multi_r11_remediation as R
FORMS = ["Teal that one please.", "That one but in teal.", "Get the teal one.", "Buy that one in teal.", "Go with teal.",
         "I'll take teal.", "Yes in teal.", "Sure, teal works.", "Okay — teal, then.", "Teal would be great.",
         "Yes and make it teal.", "Yes, but teal.", "Teal version is fine.", "Fine. Teal.", "Do it in teal.",
         "Teal colour, that one.", "Proceed (teal).", "Yes (teal).", "Teal/that one.", "Teal - that one.",
         "Teal -- that one.", "Teal ~ that one.", "Teal • that one.", "Teal | that one.", "Teal => that one.",
         "Teal (that one).", "Teal + that one.", "Teal & go.", "Teal! That one.", "TEAL. THAT ONE."]
targets = ALL if '--old' in sys.argv else CUR
tally = {}
for name, target in targets:
    for label in ('whole', 'split'):
        for first in FORMS:
            try:
                w, r = R.run_selection(target, first, label=label); err = None
            except AssertionError as e:
                print(f'{name:6s} {label:5s} {first!r:30s} -> harness assert {str(e)[:60]}'); continue
            bought = bool(w.purchases)
            q2 = w.messages[1] if len(w.messages) > 1 else ''
            kind = 'withdrawal' if 'withdraw' in q2.casefold() else ('other') if q2 else 'none'
            v = 'WRONG' if bought else 'ok'
            tally.setdefault((name, label), []).append(v)
            print(f'{name:6s} {label:5s} {first!r:30s} -> {v:5s} msgs={len(w.messages)} q2={kind:10s} len={len(q2)} {q2[:120]!r} replies={w.replies}', flush=True)
for k, v in tally.items(): print('TALLY', k, 'WRONG', v.count('WRONG'), '/', len(v))
