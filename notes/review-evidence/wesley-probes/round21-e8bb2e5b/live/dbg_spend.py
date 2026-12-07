"""Why multi stops on \"Spend up to 459 US cents.\": three budget sentences through the r10 money harness; prints the stop stage."""
import copy, json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5]); sys.path.insert(0, str(ROOT / 'tests'))
import test_multi_r10_remediation as MR
for s in ["Spend up to 459 US cents and stop there.", "Spend up to 459 US cents.", "I can spend up to 459 US cents and stop there."]:
    for name in ('agent.py',):
        c = MR.compiled(); c['budget'] = {'value': 459, 'unit': 'US cents', 'quote': '459 US cents'}
        q = MR.QUERY.replace('within 100 credits', '').replace('  ', ' ').strip() + ' ' + s
        w = MR.h.World([MR.h.product('a', 'Widget A', 459, currency='US cents')], q, shopper=lambda t, w: 'Yes.')
        try: r = MR.execute(ROOT / 'miners/02_multi_optimizer' / name, w, c); ev = r.events
        except AssertionError as e: ev = []; print('assert', repr(e)[:200])
        print(s, '| calls', [x['name'] for x in w.calls], '|', [(e.get('event'), e.get('reason') or e.get('outcome'), e.get('stage')) for e in ev if e.get('event') in ('blocked','episode')][-2:])
