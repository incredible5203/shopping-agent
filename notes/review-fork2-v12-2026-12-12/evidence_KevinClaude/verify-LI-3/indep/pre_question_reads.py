# Steps and distinct listing ids named in call args before the first shopper message, train vs sasu_v8,
# races 50/51, by task shape (several-item: commonest placed order of the field > 1 line, from the lane-inputs cache).
# Reads the public harvest JSON only.
import json, gzip, glob, re, pickle, collections, statistics, sys
PID = re.compile(r'p-[0-9a-f]{12}')
RAWS = {'r50': '/work/_tensor/oro/harvest/race50-2026-12-11/raw', 'r51': '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
CACHE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/cache'
for race, raw in RAWS.items():
    runs = pickle.load(open(f'{CACHE}/{race}.pkl', 'rb'))
    bytask = collections.defaultdict(list)
    for r in runs: bytask[r['task']].append(r)
    shape = {}
    for t, g in bytask.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        shape[t] = 'several' if (sizes and sizes.most_common(1)[0][0] > 1) else 'one'
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    out = collections.defaultdict(lambda: collections.defaultdict(list))
    for a in sel:
        if a['agent_name'] not in ('train', 'sasu_v8'): continue
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        for grp in (doc.get('body') or {}).get('generated_results') or []:
            for it in (grp.get('items') or {}).get('items') or []:
                if race == 'r51' and a['agent_name'] == 'train' and it['validator_hotkey'].startswith('5E2L'): continue
                ps = glob.glob(f"{raw}/feedback/{it['episode_result_id'][:2]}/{it['episode_result_id']}.json.gz")
                if not ps: continue
                b = json.load(gzip.open(ps[0]))['body']
                ids = set(); steps = 0; asked = False
                for s in b.get('interaction') or []:
                    if s.get('shopper_message'):
                        asked = True; break
                    steps += 1
                    for c in s.get('calls') or []:
                        ids |= set(PID.findall(json.dumps(c.get('args') or {})))
                if not asked: continue
                k = (shape.get(b['task_id'], '?'), a['agent_name'])
                out[k]['steps'].append(steps); out[k]['ids'].append(len(ids))
    print('==', race)
    for k in sorted(out):
        d = out[k]
        print(f"  {k[0]:8s} {k[1]:8s} runs {len(d['steps']):3d}  steps before first question: median {statistics.median(d['steps']):5.1f} mean {statistics.mean(d['steps']):5.1f}"
              f"  listing ids in args before it: median {statistics.median(d['ids']):5.1f} mean {statistics.mean(d['ids']):5.1f}")
