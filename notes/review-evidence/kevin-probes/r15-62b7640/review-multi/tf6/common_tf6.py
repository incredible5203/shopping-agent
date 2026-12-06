"""Round-15 TF6 helpers: reuse r13 tf6_trigger (World/contract/run) read-only; agents from rc15 (new v18/v16, old v17/v15)."""
import sys, os
sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi')
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-multi')
import rc15
import tf6_trigger as T
tp = T.tp
for name, path in rc15.ALL:
    tp.AGENTS[name] = str(path)
AGENTS = [n for n, _ in rc15.ALL]  # M0v18, M0v17, M1v16, M1v15
TR = lambda quote, f=0, t=1: {'kind': 'selected_offer_loss', 'quote': quote, 'from_tier': f, 'to_tier': t}
FULL = 'If that exact color/model disappears, keep the budget and stock requirement firm; try another color of the same model before changing models'
SHORT = 'If that exact color/model disappears'
REAL_Q = tp.PublicTF6('normal').query
SYN = T.SYN_SENT
SYN_Q = REAL_Q.replace(FULL + '.', SYN + ' Keep the budget and stock requirement firm; try another color of the same model before changing models.')
assert SYN_Q != REAL_Q

def delivered_stockout(w):
    """True iff an environment observation actually returned to the agent carries a stockout market_event for red."""
    return any(isinstance(o, dict) and isinstance(o.get('market_event'), dict) and o['market_event'].get('kind') == 'stockout'
               and o['market_event'].get('target', {}).get('sku') == w.red_sku for o in w.observations)

def once(agent, scenario, query, seq, steps=30):
    w = T.World(scenario, 'recorded', query); w.max_steps = steps
    out, n, blocked, ep, fails, compiles, viol, err, acts = T.run(agent, w, seq)
    order = w.orders[-1] if w.orders else None
    hard_ok = None
    if order:
        hard_ok = order['price'] <= 459 and not viol  # budget <=459 PHP inclusive; in stock at order; in cart
    return dict(out=out, n=n, blocked=blocked, ep=ep, viol=viol, err=err, acts=acts, ev=delivered_stockout(w),
                overrun=n > steps, compiles=compiles, hard_ok=hard_ok, msgs=list(w.messages))
