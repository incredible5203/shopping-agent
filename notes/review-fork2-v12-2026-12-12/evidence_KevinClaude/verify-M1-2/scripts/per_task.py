import sys, collections, statistics
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-2/scripts')
import lib
for race in (49, 50, 51):
    runs = lib.load(race)
    gen, fam, cnt, tasks = lib.pools(runs)
    shape, nitems, by = lib.shapes(runs)
    famof = {t: g[0]['family'] for t, g in by.items()}
    pacing_fams = {fam[k] for k, v in gen.items() if v == 'pacing'}
    per = collections.defaultdict(collections.Counter)
    for r in runs:
        for _, m, rep in r['pairs']:
            per[r['task']][lib.rclass(rep, gen)] += 1
    print(f'===== race {race}: shapes', collections.Counter(shape.values()), 'items', dict(sorted(collections.Counter(nitems[t] for t in shape if shape[t]=="several").items())))
    print('   pacing worlds', sorted(pacing_fams))
    for f in sorted({famof[t] for t in by}):
        ts = [t for t in by if famof[t] == f]
        for sh in ('one', 'several'):
            tt = [t for t in ts if shape[t] == sh]
            p1 = sum(1 for t in tt if per[t]['pacing'] >= 1); p3 = sum(1 for t in tt if per[t]['pacing'] >= 3)
            conf3 = sum(1 for t in tt if per[t]['confused'] >= 3 and per[t]['confused'] >= per[t]['nopref'])
            both1 = sum(1 for t in tt if per[t]['confused'] >= 1 and per[t]['nopref'] >= 1)
            both3 = sum(1 for t in tt if per[t]['confused'] >= 3 and per[t]['nopref'] >= 3)
            print(f'   {f} {"P" if f in pacing_fams else "-"} {sh:8s} tasks {len(tt):2d}  pacing>=1 {p1:2d} >=3 {p3:2d} | confused-major {conf3:2d} | both conf&nopref >=1 {both1:2d}, >=3 {both3:2d}')
    for sh in ('one', 'several'):
        tt = [t for t in by if shape[t] == sh]
        print(f'   TOTAL {sh:8s} tasks {len(tt)} pacing>=3 {sum(1 for t in tt if per[t]["pacing"] >= 3)} pacing>=1 {sum(1 for t in tt if per[t]["pacing"] >= 1)} '
              f'confused-major {sum(1 for t in tt if per[t]["confused"] >= 3 and per[t]["confused"] >= per[t]["nopref"])}')
    # tasks in pacing worlds with fewer than 3 pacing replies
    for t in by:
        if famof[t] in pacing_fams and per[t]['pacing'] < 3:
            print('   pacing-world task with <3 pacing replies:', t, shape[t], dict(per[t]))
