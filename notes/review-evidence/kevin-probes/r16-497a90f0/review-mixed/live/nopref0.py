import sys
from x0drive import run
from tasks import encodings
LIVE = ["Pick whichever you like, I won't be fussed.", "No opinion from me on that one, shame; I'm happy with whatever turns up.",
        "I'm open on that, so pick from whatever's on the shelf.", "Nothing in particular comes to mind, so surprise me.",
        "Ja, anything works on that front; I'm not casting a lead.", "I'll leave that open, because honestly any option suits me.",
        "Any of them will do for me, since I'm just here to tick the box.", "No preference."]
if __name__ == '__main__':
    which = sys.argv[1]
    ok = 0
    for r in LIVE:
        w, reqs, fb, tele = run('t-4c419a2ae3', which, encodings('t-4c419a2ae3')['cents'], declare_unit=True, nopref=r, optional_q=True)
        good = w.outcome.startswith('ORDER') and 'eligible' in w.outcome and 'NOT' not in w.outcome
        ok += good and r != 'No preference.'
        wq = any('withdraw' in m for m in w.messages)
        print('%-5s %-75s -> %-40s steps=%d infer=%d msgs=%d withdrawal_q=%s' % (which, r, w.outcome, len(w.calls), len(reqs), len(w.messages), wq))
    print('TOTAL live-wording completions %s: %d/7' % (which, ok))
