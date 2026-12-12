"""(1) Confused-reply frequency per agent, race 50 and 49, overall / multi-item / single-item; message- and episode-level, plus task counts."""
import pickle, collections, statistics
HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/'
IC = pickle.load(open(HERE + 'itemcount.pkl', 'rb'))
def multi_flag(race, rows):
    ic = dict(IC[race])
    # fill unknowns with median distinct items named in parsed questions
    named = collections.defaultdict(lambda: collections.defaultdict(set))
    for r in rows:
        if r['item']: named[r['task']][(r['agent'], r['run'])].add(r['item'])
    for t, v in ic.items():
        if v is None: ic[t] = statistics.median(len(s) for s in named[t].values()) if named[t] else 1
    return {t: (v or 1) >= 2 for t, v in ic.items()}, ic
if __name__ == '__main__':
    for race in (50, 49):
        rows, hs = pickle.load(open(HERE + f'rows{race}.pkl', 'rb'))
        M, ic = multi_flag(race, rows)
        print(f'=== race {race}: tasks multi {sum(M.values())} single {len(M)-sum(M.values())}; unknown-item tasks filled: {[t for t in IC[race] if IC[race][t] is None]}')
        tab = collections.defaultdict(collections.Counter)
        eps = collections.defaultdict(lambda: collections.defaultdict(list))
        for r in rows:
            g = 'multi' if M[r['task']] else 'single'
            for gg in (g, 'all'):
                c = tab[(r['agent'], gg)]; c['msgs'] += 1; c[r['kind']] += 1
                eps[(r['agent'], gg)][(r['task'], r['run'])].append(r['kind'])
        conf_tasks = collections.defaultdict(set)
        for r in rows:
            if r['kind'] == 'confused': conf_tasks['field'].add(r['task'])
        print(f"tasks with >=1 confused reply (any agent): {len(conf_tasks['field'])}  (multi {sum(M[t] for t in conf_tasks['field'])}, single {sum(not M[t] for t in conf_tasks['field'])})")
        print('%-12s | %-26s | %-26s | %-26s | eps>=1 conf (multi)' % ('agent', 'all conf/msgs', 'multi conf/msgs', 'single conf/msgs'))
        tot = collections.Counter()
        for ag in sorted({r['agent'] for r in rows}, key=lambda a: (a not in ('train', 'sasu_v8'), a)):
            s = []
            for g in ('all', 'multi', 'single'):
                c = tab[(ag, g)]; s.append('%4d/%4d = %.3f' % (c['confused'], c['msgs'], c['confused'] / max(1, c['msgs'])))
                tot[(g, 'c')] += c['confused']; tot[(g, 'm')] += c['msgs']
            E = eps[(ag, 'multi')]
            s.append('%d/%d' % (sum('confused' in v for v in E.values()), len(E)))
            print('%-12s | %s' % (ag, ' | '.join(s)))
        print('%-12s | %s' % ('FIELD', ' | '.join('%4d/%4d = %.3f' % (tot[(g, 'c')], tot[(g, 'm')], tot[(g, 'c')] / tot[(g, 'm')]) for g in ('all', 'multi', 'single'))))
        # kind mix
        print('kind mix all msgs:', collections.Counter(r['kind'] for r in rows))
        # per task-level: confused share per task (field) for multi tasks
        pt = collections.defaultdict(collections.Counter)
        for r in rows: pt[r['task']][r['kind']] += 1
        fr = sorted(((pt[t]['confused'] / sum(pt[t].values()), t) for t in pt), reverse=True)
        print('field confused share per task, multi tasks (sorted):', [round(x, 2) for x, t in fr if M[t]])
        print('field confused share per task, single tasks (sorted, nonzero):', [round(x, 2) for x, t in fr if not M[t] and x > 0])
