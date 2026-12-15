"""The trace entries of v21's changes in paid run folders, counted per folder group, with each budget-limit ending read.

Kinds counted: checkout_refused (by ground), stated_limit_holds, end_cart_changed (broken or not), refusal_stands,
gate_reply_holds, gate_code_asks, code_gate (and how many with an undelivered message), count_fix_refused,
end_count_skipped, end_faults, end_counts_fixed, proven_order, proven_order_no_room, forced_buy, forced_refuse,
starved, history_cut. For each episode with a `stated_limit_holds` entry: the limit, the refused basket and its total
as the agent recorded it, and the agent's proven-basket attempts after it. For each episode with a `history_cut`
entry: the entries that follow it (the guard's skips with their estimates, the starved state, the end and its cost).

usage: python3 -I -B change_events.py LABEL=RUN_DIR[,RUN_DIR...] [LABEL=...]
"""
import collections
import glob
import json
import os
import sys

sys.dont_write_bytecode = True
KINDS = ('checkout_refused', 'stated_limit_holds', 'end_cart_changed', 'refusal_stands', 'gate_reply_holds', 'gate_code_asks', 'code_gate',
         'count_fix_refused', 'end_count_skipped', 'end_faults', 'end_counts_fixed', 'proven_order', 'proven_order_no_room',
         'proven_order_refused', 'proven_order_held', 'forced_buy', 'forced_refuse', 'starved', 'history_cut')
for spec in sys.argv[1:]:
    label, dirs = spec.split('=', 1)
    c = collections.Counter()
    episodes = 0
    limits = []
    cuts = []
    for d in dirs.split(','):
        for path in sorted(glob.glob(os.path.join(d, 'events', '*.json'))):
            trace = [e for e in json.load(open(path)) if isinstance(e, dict)]
            episodes += 1
            seen = set()
            for e in trace:
                k = e.get('kind')
                if k not in KINDS:
                    continue
                name = k
                if k == 'checkout_refused':
                    name = f"checkout_refused ({e.get('ground')})"
                elif k == 'end_cart_changed':
                    name = f"end_cart_changed (broken {e.get('broken')})"
                elif k == 'code_gate':
                    name = 'code_gate (message undelivered)' if e.get('unsent') else 'code_gate'
                c[name] += 1
                seen.add(name)
            for name in seen:
                c['episodes with ' + name] += 1
            if any(e.get('kind') == 'history_cut' for e in trace):
                i = next(k for k, e in enumerate(trace) if e.get('kind') == 'history_cut')
                keep = ('kind', 'guess', 'after', 'model', 'cost', 'left', 'at', 'finished', 'steps')
                cuts.append((os.path.basename(d), os.path.basename(path)[:60], [{k: e.get(k) for k in keep if k in e} for e in trace[i:i + 9]]))
            if any(e.get('kind') == 'stated_limit_holds' for e in trace):
                refused = [e for e in trace if e.get('kind') == 'checkout_refused']
                after = [e.get('kind') for e in trace[trace.index(refused[0]):] if e.get('kind') in KINDS] if refused else []
                limits.append((os.path.basename(d), os.path.basename(path)[:60], [(e.get('ground'), e.get('basket'), e.get('text', '')[:90]) for e in refused],
                               next(e.get('limit') for e in trace if e.get('kind') == 'stated_limit_holds'), after))
    print(f'{label}: episodes {episodes}')
    for name in sorted(n for n in c if not n.startswith('episodes with')):
        print(f'   {name:40s} entries {c[name]:4d}, episodes {c["episodes with " + name]:3d}')
    for row in limits:
        print(f'   limit kept: {row[0]} {row[1]}: limit {row[3]}; refusals {row[2]}; then {row[4]}')
    for run, episode, entries in cuts:
        print(f'   history cut: {run} {episode}:')
        for entry in entries:
            print(f'      {entry}')
