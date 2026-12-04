"""Task C (TF6): recorded TF6 tool shapes with the recorded stockout-on-insertion of the red BL22B; both X0 and X1.
Expected: remove the stale red line, switch to another BL22B colour (beige), confirm membership, order beige."""
from tf6world import TF6Env, run, COLORS

def show(tag, w, tel, esc):
    steps = len(w.calls)
    msgs = sum(c['name'] == 'message' for c in w.calls)
    ep = [e for e in tel if e.get('event') == 'episode']
    print('%-34s bought=%-40s steps=%-2d msgs=%d model_calls=%-2d (planner=%d actor=%d) calls/step=%.2f outcome=%s escape=%s' % (
        tag, w.bought or '-', steps, msgs, w.model_calls, w.planner_calls, w.actor_calls, w.model_calls / max(1, steps), ep[-1].get('outcome') if ep else None, esc))
    print('     actions:', [(c['name'], c['args'].get('sku') or c['args'].get('product_id') or c['args'].get('query') or c['args'].get('content', '')[:70]) for c in w.calls])
    if w.replies:
        print('     first question (%d chars): %s' % (len(w.replies[0][0]), w.replies[0][0][:230]))

for which in ('x0', 'x1'):
    for membership in ('Yes.', "Yeah, that's the one."):
        w = TF6Env(membership=membership)
        tel, esc = run(w, which)
        show('%s membership=%r' % (which, membership), w, tel, esc)
w = TF6Env()
tel, esc = run(w, 'x1', batch=True)
show('x1 batch membership', w, tel, esc)
