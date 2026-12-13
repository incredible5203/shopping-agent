"""Field-wide: messages per run (max, histogram), messages without shopper reply, and step counts; by agent. Read-only."""
import json, gzip, glob, sys, collections
raw = sys.argv[1]
sel = json.load(open(raw + '/race-selection.json'))['agents']
msgtools = {'ask_shopper', 'BuyerSay', 'message'}
out = collections.defaultdict(collections.Counter); noreply = collections.Counter(); ex = []
for a in sel:
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            eid = it['episode_result_id']
            ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
            if not ps: continue
            b = json.load(gzip.open(ps[0]))['body']
            n = 0
            for s in b['interaction']:
                for c in s.get('calls') or []:
                    if c['tool_name'] in msgtools:
                        n += 1
                        if not s.get('shopper_message'):
                            noreply[a['agent_name']] += 1
                            if len(ex) < 6: ex.append((a['agent_name'], c['tool_name'], json.dumps(c.get('observation'))[:200]))
            out[a['agent_name']][n] += 1
for k, v in sorted(out.items()):
    print(f'{k[:22]:22s} max {max(v):2d}  ' + ' '.join(f'{m}:{c}' for m, c in sorted(v.items())) + f'   message calls without reply {noreply[k]}')
for e in ex: print(e)
