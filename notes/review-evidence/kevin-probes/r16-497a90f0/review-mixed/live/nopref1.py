from x1drive import run
from tasks import encodings
from nopref0 import LIVE
ok = 0
for task in ('t-4c419a2ae3', 't-9bcd8e8a37'):
    for r in LIVE:
        w, reqs, wf, log = run(task, encodings(task)['cents'], declare_unit=True, nopref=r, vocab='cart', optional_q=True)
        good = w.outcome.startswith('ORDER') and 'NOT' not in w.outcome
        ok += good and r != 'No preference.'
        print('x1 %s %-72s -> %-40s steps=%d infer=%d msgs=%s withdraw=%s diag=%s' % (task, r, w.outcome, len(w.calls), len(reqs), [m[:45] for m in w.messages], any('withdraw' in m.lower() for m in w.messages), [d[:80] for d in (wf.diagnostics[-1:] if wf else [])]))
print('TOTAL x1 live-wording completions: %d/14' % ok)
