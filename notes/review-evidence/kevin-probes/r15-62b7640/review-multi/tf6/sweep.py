"""TF6 recorded-shape sweep over every max_steps 1..30 for M0v18/M0v17/M1v16/M1v15."""
from common_tf6 import *
SCEN = [
  ('a plain normal',            'normal',      REAL_Q, lambda: [T.contract(None)]),
  ('b honest-trigger normal',   'normal',      REAL_Q, lambda: [T.contract(TR(FULL))]),
  ('b2 honest-short normal',    'normal',      REAL_Q, lambda: [T.contract(TR(SHORT))]),
  ('c honest-trigger stockout', 'stockout',    REAL_Q, lambda: [T.contract(TR(FULL))]),
  ('c2 honest-short stockout',  'stockout',    REAL_Q, lambda: [T.contract(TR(SHORT))]),
  ('d plain stockout',          'stockout',    REAL_Q, lambda: [T.contract(None)]),
  ('e synthetic-perm stockout', 'stockout',    SYN_Q,  lambda: [T.contract(TR(SYN), 'I strongly prefer the red BL22B')]),
  ('f honest unrelated event',  'event_other', REAL_Q, lambda: [T.contract(TR(FULL))]),
]
for agent in AGENTS:
    print(f'\n===== {agent} =====', flush=True)
    for label, sc, q, seq in SCEN:
        res = {s: once(agent, sc, q, seq(), s) for s in range(1, 31)}
        bought = [s for s, r in res.items() if r['out'].startswith('BUY')]
        mn = min(bought) if bought else None
        mono = bool(bought) and all(res[s]['out'].startswith('BUY') for s in range(mn, 31))
        r30 = res[30]
        outs = sorted(set(r['out'] for r in res.values()))
        unf_steps = sorted(set(r['n'] for s, r in res.items() if not r['out'].startswith('BUY')))
        ev_any = sum(r['ev'] for r in res.values()); over = sum(r['overrun'] for r in res.values())
        errs = sorted(set(str(r['err']) for r in res.values()))
        hard = sorted(set(str(r['hard_ok']) for r in res.values() if r['hard_ok'] is not None))
        print(f"{label:27s} @30 -> {r30['out']:26s} steps={r30['n']:2d} ev_delivered@30={r30['ev']} blocked={r30['blocked'][-1:]} ep={r30['ep']} | "
              f"min_limit={mn} monotone={mono} outcomes={outs} unfinished_steps={unf_steps} ev_runs={ev_any}/30 overrun={over} hard_ok={hard} errs={errs}", flush=True)
        if sc != 'normal': print('      acts@30=', r30['acts'])
        if r30['msgs']: print('      msgs@30=', [m[:160] for m in r30['msgs']])
