"""List each race's generic replies (text in >= 5 tasks) with the regex class, task-shape split and counts."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C
for race in (49, 50, 51):
    runs = C.load(race)
    by = C.by_task(runs)
    shp = C.shapes(by)
    spread = C.S.reply_spread(runs)
    cnt = collections.Counter(); sh = collections.defaultdict(collections.Counter)
    raw = {}
    for r in runs:
        for _, rep in r['pairs']:
            if rep:
                k = C.key(rep); cnt[k] += 1; sh[k][shp[r['task']]] += 1; raw[k] = rep
    gen = [k for k in cnt if spread.get(k, 0) >= 5]
    print(f'== race {race}: generic texts {len(gen)}; replies covered {sum(cnt[k] for k in gen)} of {sum(cnt.values())}')
    for k in sorted(gen, key=lambda k: (C.S.generic_class(raw[k]) or 'zz', -cnt[k])):
        print(f"  [{C.S.generic_class(raw[k]) or 'OTHER':13s}] n={cnt[k]:4d} tasks={spread[k]:3d} one={sh[k]['one']:4d} sev={sh[k]['several']:4d} | {raw[k][:150]}")
