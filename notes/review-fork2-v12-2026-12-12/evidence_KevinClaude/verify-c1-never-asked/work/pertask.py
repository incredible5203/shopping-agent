"""Per-task listing of first-stage dialogue failures (never / stack / alone) for train and sasu_v8, several-item tasks."""
import collections, pickle
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-never-asked/work'
st = pickle.load(open(f'{W}/stages.pkl', 'rb'))
for race in (50, 51):
    d = pickle.load(open(f'{W}/r{race}.pkl', 'rb'))
    for shp in ('several', 'one'):
        per = collections.defaultdict(collections.Counter)
        for (w, t, v, p), s in st[(race, 'all')].items():
            if s and s[0] == 'dialogue' and d['shape'][t] == shp:
                per[t][(w, s[1])] += 1
        print(f'== race {race} {shp}-item tasks with a dialogue-stage failure')
        for t, c in sorted(per.items()):
            tn, sn = c[('train', 'never')], c[('sasu_v8', 'never')]
            ta = sum(v for (w, k), v in c.items() if w == 'train'); sa = sum(v for (w, k), v in c.items() if w == 'sasu_v8')
            print(f'   {t}: never train {tn} sasu {sn} | all dialogue train {ta} sasu {sa} | {dict(c)}')
