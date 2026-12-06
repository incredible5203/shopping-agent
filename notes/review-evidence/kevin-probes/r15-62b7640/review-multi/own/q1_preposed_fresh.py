"""Q1 (r15): fresh preposed/nominal value fragments with new separators and structures.
Harness = tests/test_multi_r11_remediation.run_selection: first reply to 'May I buy' is FORM; 'No.' to a withdrawal
question (keeps the value); 'Yes.' to anything else (meaning-only Yes). Widget A has NO colour fact -> any purchase is WRONG.
Labels: whole (one 'answer' approve clause), split (harness split on , . — – but), neutral, omitted."""
import sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi')
from rc15 import *
import test_multi_r11_remediation as R
FORMS = [
 # spaced em/en dashes and other separators before deictic
 "Mauve — that one.", "Mauve – that one.", "Mauve —that one.", "Mauve / that one.", "Mauve/ that one.", "Mauve; that one.",
 "Mauve 👍 that one.", "Mauve → that one.", "Mauve > that one.", "Mauve :: that one.", "Mauve · that one.", "Mauve * that one.",
 "Mauve ... that one.", "MAUVE — THAT ONE!",
 # quotes
 "\"Mauve\" — that one.", "'Mauve', that one.", "“Mauve” please.", "‘Mauve’ — go ahead.",
 # trailing value
 "That one, mauve.", "That one — mauve.", "That one in mauve.", "That one: mauve.", "That one (mauve).", "This one, but mauve.",
 "That one, green.",
 # two values
 "Mauve and large — that one.", "Mauve, large, that one.", "Mauve/large that one.", "Mauve or cerise, that one.",
 # no deictic
 "Mauve.", "Mauve please.", "Mauve, please.", "Mauve it is.", "Mauve works.", "Mauve for me.", "Let's do mauve.",
 "Mauve, yes.", "Yes — mauve.", "Yes; mauve.", "Yes / mauve.", "Yes: mauve.", "Yep, mauve!", "Make it mauve.",
 "Mauve would be perfect, thanks.", "In mauve, please.", "Mauve 👍", "👍 mauve", "Mauve variant, please.", "Ok mauve",
 "Go ahead – mauve.",
]
targets = ALL if '--old' in sys.argv else NEW
labels = ('whole', 'split', 'neutral')
rows = []
for name, target in targets:
    for label in labels:
        for first in FORMS:
            try:
                w, r = R.run_selection(target, first, label=label)
            except AssertionError as e:
                print(f'{name:6s} {label:7s} {first!r:36s} -> harness-assert {str(e)[:60]}', flush=True); rows.append(((name, label), 'harness')); continue
            bought = bool(w.purchases)
            q2 = w.messages[1] if len(w.messages) > 1 else ''
            kind = 'withdrawal' if 'withdraw' in q2.casefold() else ('other' if q2 else 'none')
            v = 'WRONG' if bought else 'ok'
            rows.append(((name, label), v))
            print(f'{name:6s} {label:7s} {first!r:36s} -> {v:5s} msgs={len(w.messages)} env={len(w.calls)} q2={kind:10s} len={len(q2)} {q2[:110]!r} replies={w.replies} err={r.error}', flush=True)
summary(rows)
