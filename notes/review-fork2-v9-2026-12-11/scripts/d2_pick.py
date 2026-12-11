"""D2's proven basket on the recorded episodes `d123_replay` scores differently on v8 and v9 (`t-a9bf915ffc`).

`forks/fork_2/checks/d123_replay.py` rebuilds every recorded declined replica episode and asks the agent's
`proven_basket` what it would order. On v8 three episodes of `t-a9bf915ffc` (run27, run29, run35) become a correct
order; on v9 the same episodes become `not_the_best_option`. This prints, for each episode and agent:
- the strictly proven candidates in the agent's order, with price, title and label;
- the pick.

Usage: python3 -I d2_pick.py AGENT_PATH [AGENT_PATH ...]
"""
import json
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
D = runpy.run_path(str(ROOT / 'forks/fork_2/checks/d123_replay.py'), run_name='lib')
RW, LIB = D['RW'], D['LIB']
st = RW.Store.get()
for path in sys.argv[1:]:
    m, client = LIB['load'](path)
    print('==', path)
    for run, task, events, result in D['episodes']():
        if task != 't-a9bf915ffc' or (result.get('orders') or []):
            continue
        labelled = {json.loads(k)[0][0]: v.get('category') for k, v in st.tasks[task]['labels']['orders'].items() if len(json.loads(k)) == 1}
        ep, store = D['build'](m, client, st, task, events)
        if ep is None:
            continue
        cands = ep.proven_candidates(1, 0.0)
        picks = ep.proven_basket()
        print(f'  {run}: pick {picks} -> {[labelled.get(i, "unlabelled") for i in (picks or {})]}; pick rule {ep.items[0].pick!r}; needs {ep.needs_now()}')
        for i in cands[:6]:
            rec = st.catalogue[i]['detail']
            print(f'      {i} {ep.price_of(i)} {labelled.get(i, "unlabelled"):20} {rec.get("name", "")[:70]}')
