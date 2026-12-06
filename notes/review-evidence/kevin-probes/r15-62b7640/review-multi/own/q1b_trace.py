import sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi')
from rc15 import *
import test_multi_r11_remediation as R
for name, target in NEW:
    for first in ["That one (mauve).", "Mauve it is.", "Mauve for me.", "Mauve works."]:
        for facts in ({}, {'colour': 'mauve'}):
            w, r = R.run_selection(target, first, label='whole', facts=facts)
            print(name, repr(first), facts, 'buys=', w.purchases, 'env=', len(w.calls))
            for m, rep in zip(w.messages, w.replies): print('   Q:', m); print('   A:', rep)
