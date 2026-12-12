"""Pacing replies by world (task family) and reply pools by task (confused against no-preference), from the public
race harvests, with shopper_replies.py's classes. Usage: python3 -I world_pools.py RAW_DIR [RAW_DIR ...]"""
import collections, glob, gzip, json, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[3] / 'forks' / 'fork_2' / 'analysis' / 'tools'))
import field_divergence as FD, race_process_probe as P, shopper_replies as S
for raw in sys.argv[1:]:
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    fam = {}
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        for g in (doc.get('body') or {}).get('generated_results') or []:
            for it in (g.get('items') or {}).get('items') or []:
                fam[it['item_id']] = it['family'][:8]
    runs = FD.load(raw)
    spread = S.reply_spread(runs)
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True) for t, g in by.items()}
    fstack = collections.defaultdict(lambda: [0, 0]); tpools = collections.defaultdict(collections.Counter)
    for r in runs:
        for m, rep in r['pairs']:
            k = S.reply_class(rep, spread, vocab[r['task']])[0]
            tpools[r['task']][k] += 1
            if len(P.asked_properties(m)) >= 2:
                c = fstack[fam[r['task']]]; c[0] += 1; c[1] += k == 'pacing'
    print('==', raw.split('/')[-2])
    for f, (n, p) in sorted(fstack.items()): print(f'   world {f}: stacked questions {n}, paced {p} ({p/max(n,1):.0%})')
    both = sum(1 for t, c in tpools.items() if c['confused'] and c['no preference'])
    conf_only = sum(1 for t, c in tpools.items() if c['confused'] and not c['no preference'])
    np_only = sum(1 for t, c in tpools.items() if c['no preference'] and not c['confused'])
    mixed = [(t, c['confused'], c['no preference']) for t, c in tpools.items() if c['confused'] and c['no preference']]
    print(f'   tasks with confused replies only {conf_only}, no-preference only {np_only}, both {both}; '
          f'"both" with the smaller class at most 2 replies: {sum(1 for _, a, b in mixed if min(a, b) <= 2)}')
