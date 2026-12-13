"""Part 3: which recorded swaps a narrower pick_swap guard would keep.
Steps left when pick_swap ran = steps left after the swap (local: parsed from the next model request; race: limit
minus the swap's last write, the limit taken as the task's longest run in the race) + the swap's cart writes (local
per-line tools: 2; race: as observed). Thresholds at tail() = 1 (no order-stage message due):
  v15: left >= tail + 2 = 3;  g3: >= tail + gate_steps + hold_keep = 6;  g2: >= tail + 6 = 7;  g1: >= tail + value_room = 13.
Local classes (out/swap_events.json, classified as in the report): rescue, probable rescue (t-a9bf915ffc: unvalidated
rule), neutral kept, reverted (no verdict change), harm (run69 basket 2 declined).
Race: train checkout-time cheaper swaps in races 51 and 52 by outcome class; signature only.
Usage: python3 -I -B guard_eval.py"""
import sys; sys.dont_write_bytecode = True
import collections, json
OUT = '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade/out/'
TH = {'v15': 3, 'g3': 6, 'g2': 7, 'g1': 13}
ev = json.load(open(OUT + 'swap_events.json'))
def cls(r):
    if r['run'].startswith('run69') and r['part'] == 't-32cbbe307e':
        return 'harm (basket declined)'
    if r['final'] == 'kept swap':
        if r['lab_old'].startswith('correct') and r['lab_new'].startswith('correct'):
            return 'neutral kept'
        if r['lab_new'].startswith('correct') and r['lab_old'].startswith('unjudged'):
            return 'probable rescue'
        if r['lab_new'].startswith('correct'):
            return 'rescue'
        return 'kept other'
    return 'reverted'
tab = collections.defaultdict(collections.Counter)
print('local events: run | part | class | left after | left at fire | kept by guard (v15 g3 g2 g1)')
for r in ev:
    c = cls(r)
    fire = (r['left_after'] + 2) if r['left_after'] is not None else None
    keep = {k: (fire is not None and fire >= v) for k, v in TH.items()}
    for k in TH:
        tab[c][k] += keep[k]
    tab[c]['n'] += 1
    print(f"  {r['run'][:5]} {r['part']} {c:24s} after {r['left_after']} fire {fire} | " + ' '.join(k + ('+' if keep[k] else '-') for k in TH))
print('\nlocal summary (events that fire under each guard):')
for c, t in sorted(tab.items()):
    print(f'  {c:24s} n={t["n"]:2d} ' + ' '.join(f'{k}={t[k]}' for k in TH))
for race in (51, 52):
    res = json.load(open(OUT + f'race_swaps_{race}.json'))
    print(f'\nrace {race} train checkout-time cheaper swaps (signature only; code or model unknown):')
    t2 = collections.defaultdict(collections.Counter)
    for a in res:
        if a['who'] != 'train':
            continue
        for s in a['swaps']:
            if not (s['cheaper'] and s['to_next_end'] is not None and s['to_next_end'] <= 8) or s['left'] is None:
                continue
            fire = s['left'] + s['writes']
            c = 'reverted' + (' & no order' if a['order'] is None and a['term'] != 'declined' else '') if s['reverted'] else ('kept & passed' if s['kept'] and a['verdict'] == 'passed' else 'kept & failed' if s['kept'] else 'superseded')
            possible = fire >= 3   # pick_swap could have fired at all (v15 guard)
            t2[c]['n'] += 1
            t2[c]['v15-possible'] += possible
            for k, v in TH.items():
                if k != 'v15':
                    t2[c][k] += fire >= v
            if race == 52 and a['task'] in ('t-2a1f5b1683', 't-268da0f9b4', 't-d2d6d53579'):
                print(f"   {a['task']} {a['val']} {c} left after {s['left']} writes {s['writes']} fire {fire} | " + ' '.join(f'{k}{"+" if fire >= v else "-"}' for k, v in TH.items()))
    for c, t in sorted(t2.items()):
        print(f'  {c:26s} n={t["n"]:2d} v15-possible={t["v15-possible"]} ' + ' '.join(f'{k}={t[k]}' for k in ('g3', 'g2', 'g1')))
