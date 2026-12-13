# Scan every recorded brief in eval/*/events for process steps ('when', 'messages'), normalised as v15's read_process
# does (agent_v15.py:2434-2438: unknown 'when' -> 'order'; messages = max(0, int)). Compute v14 reserve
# min(choose + max(order, end), limit) and v15 reserve min(order, limit) (agent_v14.py:2441-2447, agent_v15.py:2440-2446).
import json, os, glob, collections, re
EV = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
def cnt(v):
    try:
        return max(0, int(v))
    except Exception:
        m = re.search(r'\d+', str(v or ''))
        return int(m.group()) if m else 0
rows = []
for run in sorted(os.listdir(EV)):
    for f in sorted(glob.glob(EV + run + '/events/*.json')):
        try:
            ev = json.load(open(f))
        except Exception:
            continue
        if not isinstance(ev, list):
            continue
        for e in ev:
            if e.get('kind') != 'brief':
                continue
            b = e['brief']
            steps = []
            for p in b.get('process') or []:
                if not isinstance(p, dict) or not str(p.get('step') or '').strip():
                    continue
                w = str(p.get('when') or '').strip().lower()
                steps.append({'step': p['step'], 'when': w if w in ('choose', 'order', 'end') else 'order', 'raw_when': p.get('when'), 'messages': cnt(p.get('messages'))})
            lim = b.get('messages')
            lim = cnt(lim) if lim is not None else None
            most = {s: max([p['messages'] for p in steps if p['when'] == s and p['messages']] or [0]) for s in ('choose', 'order', 'end')}
            L = lim if lim is not None else 99
            r14 = min(most['choose'] + max(most['order'], most['end']), L)
            r15 = min(most['order'], L)
            r14_no_choose = min(max(most['order'], most['end']), L)
            # what was sent after the last cart write / at the end
            kinds = [x.get('kind') for x in ev]
            asks = [x for x in ev if x.get('kind') in ('ask', 'late_ask')]
            gates = [x for x in ev if x.get('kind') in ('gate', 'code_gate')]
            rows.append(dict(run=run, ep=os.path.basename(f)[3:-5], limit=lim, steps=steps, most=most, r14=r14, r15=r15,
                             end_part=r14_no_choose - r15, gates=[(g.get('kind'), g.get('stage'), (g.get('call') or {}).get('tool') if isinstance(g.get('call'), dict) else None) for g in gates]))
json.dump(rows, open('/tmp/claude-1001/s/316611170844/scratchpad/v15wf/smoke/out/brief_scan.json', 'w'), indent=1)
print('briefs scanned:', len(rows), 'in', len({r['run'] for r in rows}), 'runs')
c = collections.Counter()
for r in rows:
    for p in r['steps']:
        c[(p['when'], 'msgs>0' if p['messages'] else 'msgs=0')] += 1
print('process steps by stage:', dict(c))
raw = collections.Counter(str(p['raw_when']) for r in rows for p in r['steps'])
print('raw when values:', dict(raw))
end_msg = [r for r in rows if r['most']['end'] > 0]
print('briefs with an end-stage step needing messages:', len(end_msg))
for r in end_msg:
    print('   ', r['run'], r['ep'][:60], 'limit', r['limit'], 'most', r['most'], 'r14', r['r14'], 'r15', r['r15'])
    for p in r['steps']:
        print('        ', p)
end_exceeds = [r for r in rows if r['end_part'] > 0]
print('briefs where v14 reserve exceeds v15 because of the end stage (max(order,end) > order):', len(end_exceeds))
diff = [r for r in rows if r['r14'] != r['r15']]
print('briefs where v14 reserve != v15 reserve (any cause):', len(diff))
by = collections.Counter((r['run'][:5], 'choose' if r['most']['choose'] else '', 'end' if r['end_part'] > 0 else '') for r in diff)
for k, v in sorted(by.items()):
    print('   ', k, v)
# end-stage steps with zero messages, for completeness
end0 = [r for r in rows if any(p['when'] == 'end' for p in r['steps'])]
print('briefs with any end-stage step:', len(end0))
for r in end0:
    print('   ', r['run'], r['ep'][:50], [(p['step'][:60], p['messages']) for p in r['steps'] if p['when'] == 'end'])
