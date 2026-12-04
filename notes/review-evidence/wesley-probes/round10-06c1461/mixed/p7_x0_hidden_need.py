"""R7-X0-1: hidden-need answers containing need/must/not/but/as long as now open a reply-condition ledger entry
that blocks buy/decline until a withdrawal question gets a Yes. Compares X0 v4 (current) with reviewed v3.
Ideal scripted planner; the model records the requirement correctly from the full reply."""
import json
from common7 import X0, old_path
from x0world import SuiteWorld, Shopper, run, summary

HIDDEN = ['LED, please.', 'It must be LED.', 'I need an LED bulb.', 'LED, not halogen.', 'LED only, I do not want halogen.',
          'LED, but nothing too bright.', 'Any bulb is fine, as long as it stays within my budget.', 'No preference, I just need it to work.']
WITHDRAW = ['No, I still want that.', 'Yes.']


def one(path, label, hidden, withdraw, approve='Yes, go ahead.'):
    w = SuiteWorld(shopper=Shopper(revise_budget=False, hidden=hidden, withdraw=withdraw, approve=approve))
    B, d, t = run(w, path=path)
    s = summary(w, t)
    msgs = [r for _, r in w.shopper.log]
    qs = [m[:70] for m, _ in w.shopper.log]
    print('%-3s hidden=%-58r withdraw=%-24r -> steps=%-2d msgs=%d planner=%-2d actor=%-2d bought=%s outcome=%s' % (
        label, hidden, withdraw, s['steps'], s['messages'], s['planner_calls'], s['actor_calls'], s['bought'] or '-', s['outcome']))
    if not s['bought']:
        print('      questions:', qs)
        print('      replies  :', msgs)
    return s


if __name__ == '__main__':
    v3 = old_path('x0')
    for hidden in HIDDEN:
        one(v3, 'v3', hidden, WITHDRAW[0])
        for wd in WITHDRAW:
            one(X0, 'v4', hidden, wd)
    print('--- approval-context replies (unclassified, non-neutral) then a fresh Yes')
    for approve in (['Sounds good, go ahead.', 'Yes.'], ['I am uncertain.', 'Yes.'], ['Yes, I confirm.', 'Yes.']):
        one(v3, 'v3', 'LED, please.', WITHDRAW[0], approve=approve)
        one(X0, 'v4', 'LED, please.', WITHDRAW[0], approve=approve)
