"""Single and stacked levels separately (mean over tasks), so the model error can be located."""
import sys, collections, statistics
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-3/scripts')
import vlib as V
import replay as RP
R = RP.fit_rates(); D, PI = RP.fit_hidden()
MODELS = ('observed', 'observed_matched', 'draft_pacing', 'cal_pacing', 'hidden')
for race in (49, 50, 51):
    runs, by, tasks = RP.data(race)
    lev = collections.defaultdict(list)
    for t, g in by.items():
        task = tasks[t]
        if task['shape'] != 'several' or not task['cats']:
            continue
        pacing = task['pacing_n'] >= 3
        pts = sorted(task['cats'])
        groups = {'single': [], 'stacked': []}
        for r in g:
            widths = [len(a) for a in r['asks'] if a]
            if not widths:
                continue
            share = sum(w == 1 for w in widths) / len(widths)
            if share >= 2 / 3: groups['single'].append(r)
            elif share <= 1 / 3: groups['stacked'].append(r)
        if not (groups['single'] and groups['stacked']):
            continue
        for gname, rs in groups.items():
            for model in MODELS:
                vals = []
                for r in rs:
                    ms = RP.msgs_of(r, task)
                    if model == 'observed':
                        said = set()
                        for kind, props, pcs in r['cls']:
                            if kind == 'requirement':
                                said |= props | {p for p, _ in pcs}
                        vals.append(sum(any(p == s or p in s for s in said) for p in pts) / len(pts)); continue
                    if model == 'observed_matched':
                        got = set()
                        for asks, st, ce in ms:
                            for i, (s, h) in enumerate(st):
                                if s == 'point' and V.answered(ce, h): got.add(h)
                        vals.append(len(got & set(pts)) / len(pts)); continue
                    tot = 0.0
                    for p in pts:
                        miss = 1.0
                        for asks, st, ce in ms:
                            for i, (s, h) in enumerate(st):
                                if s == 'point' and h == p:
                                    miss *= 1 - RP.p_model(model, st, i, pacing, R, D, PI, len(asks)); break
                        tot += 1 - miss
                    vals.append(tot / len(pts))
                lev[(gname, model, 'pacing' if pacing else 'no pacing')].append(statistics.mean(vals))
                lev[(gname, model, 'all')].append(statistics.mean(vals))
    print(f'== race {race}')
    for part in ('all', 'pacing', 'no pacing'):
        for gname in ('single', 'stacked'):
            row = ' | '.join(f'{m} {statistics.mean(lev[(gname, m, part)]):.0%}' for m in MODELS if lev[(gname, m, part)])
            print(f'   {part:9s} {gname:7s}: {row}')
