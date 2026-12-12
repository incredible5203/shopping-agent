"""Reply mix that the hearing layer reads, per run, in several-item vs one-item tasks: train (P-D) vs sasu_v8 (stacking).
Counts per 100 runs: requirement replies, pacing, confused, no-preference replies to stacked questions (the settle-all trigger),
and replies matching v8's HOLD_REPLY (agent_v8.py:165)."""
import collections, re, runpy, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from common import *  # noqa
from exposure import text_args  # noqa
from hold_reply import HOLD_REPLY  # noqa
SR = runpy.run_path('/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools/shopper_replies.py', run_name='lib')
FM = SR['FM']
eps = load()
for r in ('50', '51'):
    R = [e for e in eps if e['race'] == r]
    spread = SR['reply_spread']([{'task': e['task'], 'pairs': [(s['msg'], s['reply']) for s in e['steps'] if s['reply']]} for e in R])
    # task shape from the whole field: several-item if any run's questions name 2+ items
    shape = collections.defaultdict(set)
    for e in R:
        for s in e['steps']:
            if ROLE.get(s['tool']) == 'message':
                for it, _ in FM['asked'](text_args(s) or str(s['msg'] or '')):
                    if it:
                        shape[e['task']].add(it)
    agg = collections.defaultdict(collections.Counter)
    for e in R:
        g = who(e)
        if g == 'field':
            continue
        sev = 'several' if len(shape[e['task']]) >= 3 else 'one'
        a = agg[(g, sev)]
        a['runs'] += 1
        for s in e['steps']:
            if ROLE.get(s['tool']) != 'message' or not s['reply']:
                continue
            q = text_args(s) or str(s['msg'] or '')
            props = [p for _, ps in FM['asked'](q) for p in ps]
            cls, _ = SR['reply_class'](str(s['reply']), spread, props)
            a['msgs'] += 1
            a['stacked'] += len(props) >= 2
            a[cls] += 1
            if cls == 'no preference' and len(props) >= 2:
                a['nopref_to_stacked'] += 1
            if re.search(HOLD_REPLY, str(s['reply']), re.I):
                a['hold_reply_match'] += 1
    print('== race', r)
    for k in sorted(agg):
        a = agg[k]
        n = a['runs']
        print(f'  {k[0]:9s} {k[1]:8s} runs {n:3d} | per run: msgs {a["msgs"]/n:.2f} stacked {a["stacked"]/n:.2f} requirement {a["requirement"]/n:.2f} '
              f'pacing {a["pacing"]/n:.2f} confused {a["confused"]/n:.2f} no-pref {a["no preference"]/n:.2f} no-pref-to-stacked {a["nopref_to_stacked"]/n:.2f} HOLD_REPLY {a["hold_reply_match"]/n:.2f}')
