"""Compare my generic reply classes with the review's curated pools; print disagreements for manual reading."""
import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-3/scripts')
import vlib as V
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import pools as PL
for race in (49, 50, 51):
    runs = V.load(race)
    sp = V.spread(runs)
    cm, _ = PL.classmap(race, runs)
    texts = {}
    cnt = collections.Counter()
    for r in runs:
        for _, rep in r['pairs']:
            if rep:
                texts[V.key(rep)] = rep
                cnt[V.key(rep)] += 1
    gen = [k for k in texts if sp.get(k, 0) >= 5]
    agree = collections.Counter()
    dis = []
    for k in gen:
        mine = V.generic_class(texts[k])
        theirs = cm.get(k, '?')
        agree[(mine == theirs)] += cnt[k]
        if mine != theirs:
            dis.append((cnt[k], mine, theirs, texts[k]))
    print(f'== race {race}: generic texts {len(gen)}, replies agree {agree[True]}, disagree {agree[False]}')
    for n, mine, theirs, t in sorted(dis, reverse=True):
        print(f'   n={n:4d} mine={mine:13s} review={theirs:13s} | {t[:150]}')
