"""Why do the draft dialects match races 49/50 but not 51 on single-minus-stacked? Describe the stacked runs' asks of
item-matched points in the replay tasks: width of the question and the point's position."""
import sys, collections, statistics
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-3/scripts')
import vlib as V
import replay as RP
for race in (49, 50, 51):
    runs, by, tasks = RP.data(race)
    pos = collections.Counter(); width = []; n_point_asks = 0; heard_obs = []
    for t, g in by.items():
        task = tasks[t]
        if task['shape'] != 'several' or not task['cats']:
            continue
        for r in g:
            widths = [len(a) for a in r['asks'] if a]
            if not widths:
                continue
            share = sum(w == 1 for w in widths) / len(widths)
            if share > 1 / 3:
                continue
            for asks, st, ce in RP.msgs_of(r, task):
                pts = [i for i, (s, h) in enumerate(st) if s == 'point']
                if not pts:
                    continue
                n_point_asks += 1
                pos['first' if pts[0] == 0 else 'after 1' if pts[0] == 1 else 'after 2+'] += 1
                width.append(len(asks))
    tot = sum(pos.values())
    print(f'race {race}: stacked runs, messages asking an item-matched point {n_point_asks}; first listed point position: ' +
          ', '.join(f'{k} {v / tot:.0%}' for k, v in sorted(pos.items())) + f'; mean properties per such message {statistics.mean(width):.1f}')
