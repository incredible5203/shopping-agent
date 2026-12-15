"""How often F changed the guard's decision in its trial runs (reported after the judge; not a bar).

A `loop_guess` entry holds v19's estimate, F's and the spend at that moment. F let a call through that v19 would
have refused when spend + v19's estimate passes the light line and spend + F's estimate does not. The script counts
those per run, and how many episodes reached that point.

Usage:  python3 -I -B f_mechanism.py RUN_DIR [RUN_DIR ...]
"""
import glob
import json
import os
import sys

sys.dont_write_bytecode = True
LINE = 0.04886
total = eps = 0
for run in sys.argv[1:]:
    n = e_n = 0
    for path in glob.glob(os.path.join(run, 'events', '*.json')):
        raw = json.load(open(path))
        evs = [x for x in (raw if isinstance(raw, list) else raw.get('events', [])) if isinstance(x, dict)]
        let = sum(1 for x in evs if x.get('kind') == 'loop_guess' and x['cost'] + x.get('full', x.get('v19', 0)) > LINE >= x['cost'] + x['f'])
        n += let
        e_n += let > 0
    print(f'{os.path.basename(run)}: loop calls F let through that v19 would have refused: {n}, in {e_n} episodes')
    total += n
    eps += e_n
print(f'all: {total} loop calls in {eps} episodes')
