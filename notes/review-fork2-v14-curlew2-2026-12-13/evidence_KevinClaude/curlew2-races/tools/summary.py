"""Scoreboard across races: Curlew2 against sasu_v8 (and train) per behaviour, per race and pooled over races.

Reads out/<race>_metrics.json written by analyze.py (per-task means per agent). For every metric the per-task
difference Curlew2 minus the other agent is bootstrapped over tasks (95% interval) and sign-tested over tasks;
"pooled" stacks the three races' tasks (270 task-pairs at most; tasks are distinct per race).

Marks: ++ the interval excludes 0 on the favourable side; + favourable point estimate, interval includes 0;
-- / - the same on the unfavourable side; = no difference. Direction: up = higher is better, down = lower is better,
. = descriptive (no better side).

Usage: python3 -I summary.py [OTHER] (S default, or T)
"""
import json
import sys

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import lib  # noqa: E402

OTHER = sys.argv[1] if len(sys.argv) > 1 else 'S'
M = {r: json.load(open(f'{lib.BASE}/out/{r}_metrics.json')) for r in lib.RACES}
ROWS = [
    ('Outcome', None, None),
    ('pass', 'up', 'pass, all tasks'),
    ('pass_one', 'up', 'pass, one-item tasks'),
    ('pass_several', 'up', 'pass, several-item tasks'),
    ('pass (non-pacing worlds)', 'up', 'pass, worlds that never pace'),
    ('pass (pacing worlds)', 'up', 'pass, pacing worlds'),
    ('cat:wrong item ordered', 'down', 'wrong item ordered (request_not_met, placed)'),
    ('cat:wrong decline', 'down', 'wrong decline (request_not_met, declined)'),
    ('cat:process miss', 'down', 'process_requirement_missed'),
    ('cat:not_the_best_option', 'down', 'not_the_best_option'),
    ('First divergence (runs on passable tasks)', None, None),
    ('stage:dialogue', 'down', 'failed first at dialogue'),
    ('stage:choice', 'down', 'failed first at choice'),
    ('stage:ending', 'down', 'failed first at ending'),
    ('stage:same order', 'down', 'failed on an order a passing run made'),
    ('Dialogue', None, None),
    ('messages', '.', 'messages per run'),
    ('props/question', '.', 'properties per question'),
    ('stacked share', '.', 'share of questions with 2+ properties'),
    ('distinct props (one)', '.', 'distinct properties per run, one-item'),
    ('distinct props (several)', '.', 'distinct properties per run, several-item'),
    ('items named (several)', '.', 'items named per run, several-item'),
    ('held named loose', 'up', 'held-back properties named in a question (loose)'),
    ('held named exact', 'up', 'held-back properties named in a question (exact)'),
    ('held never asked (run has one)', 'down', 'runs leaving a held-back property never asked'),
    ('questions naming held', 'up', 'questions naming a held-back property'),
    ('held heard share', 'up', 'held-back properties heard (share)'),
    ('held heard share (non-pacing worlds)', 'up', '  ... in worlds that never pace'),
    ('held heard share (pacing worlds)', 'up', '  ... in pacing worlds'),
    ('held all heard', 'up', 'runs hearing every held-back property'),
    ('held all heard (one)', 'up', '  ... one-item tasks'),
    ('held all heard (several)', 'up', '  ... several-item tasks'),
    ('reply:requirement', 'up', 'replies: requirement'),
    ('reply:no preference', '.', 'replies: no preference'),
    ('reply:confused', 'down', 'replies: confused'),
    ('reply:pacing', 'down', 'replies: pacing'),
    ('reply:pacing (pacing worlds)', 'down', '  pacing, in pacing worlds'),
    ('Process duties', None, None),
    ('non-question msgs', '.', 'non-question messages per run'),
    ('msgs after carting', '.', 'runs messaging after the first carting'),
    ('Search', None, None),
    ('search:searches', '.', 'search calls'),
    ('search:queries', '.', 'distinct queries'),
    ('search:depth', '.', 'deepest paging of one query (calls)'),
    ('search:depth>=5', '.', 'runs paging one query 5+ times'),
    ('search:opened', '.', 'distinct listings opened'),
    ('search:compare calls', '.', 'compare calls'),
    ('search:seen', '.', 'distinct listings seen'),
    ('search:steps', '.', 'steps used'),
    ('Endings', None, None),
    ('end:declined', '.', 'declined'),
    ('end:carted then declined', '.', 'carted, then declined'),
    ('end:failed decline, accepted never shown', 'down', 'failed decline, accepted listing never shown'),
    ('end:failed decline, accepted shown/opened/carted', 'down', 'failed decline, accepted listing shown or further'),
    ('end:order refused', '.', 'runs with an order refused'),
    ('end:pass after order refusal', 'up', 'pass after an order refusal'),
]


def mark(res, d):
    if res is None:
        return 'n/a'
    if abs(res['diff']) < 1e-12 and res['wins'] == res['losses'] == 0:
        return '='
    if d == '.':
        return '.'
    good = res['diff'] > 0 if d == 'up' else res['diff'] < 0
    sure = (res['lo'] > 0 or res['hi'] < 0)
    return ('++' if sure else '+') if good else ('--' if sure else '-')


def cell(res, pct):
    if res is None:
        return 'n/a'
    s = 100 if pct else 1
    u = 'pp' if pct else ''
    return f"{res['diff'] * s:+.1f}{u} [{res['lo'] * s:+.1f},{res['hi'] * s:+.1f}] p={res['p']:.2f}"


PCT = lambda name: not any(name.startswith(x) for x in ('messages', 'props/', 'distinct', 'items named', 'non-question', 'search:') ) or name == 'search:depth>=5'  # noqa: E731
print(f'Curlew2 minus {"sasu_v8" if OTHER == "S" else "train"}: per-task difference [95% task bootstrap] sign-test p; mark')
print(f'{"behaviour":52s} {"race 50":34s} {"race 51":34s} {"race 52":34s} {"pooled":34s} better in')
for name, d, label in ROWS:
    if d is None:
        print(f'-- {name}')
        continue
    cells, marks = [], []
    pa, pb = {}, {}
    for r in lib.RACES:
        mt = M[r]['metrics'].get(name, {})
        a, b = mt.get('C', {}), mt.get(OTHER, {})
        res = lib.paired(a, b, reps=4000) if a and b else None
        cells.append(f'{cell(res, PCT(name))} {mark(res, d)}')
        marks.append(mark(res, d))
        for t, v in a.items():
            pa[r + t] = v
        for t, v in b.items():
            pb[r + t] = v
    pooled = lib.paired(pa, pb, reps=4000) if pa and pb else None
    n_good = sum(m == '++' for m in marks)
    n_bad = sum(m == '--' for m in marks)
    tag = (f'{n_good} race(s) ++' if n_good else '') + (f', {n_bad} race(s) --' if n_bad else '')
    print(f'{label[:52]:52s} ' + ' '.join(f'{c:34s}' for c in cells) + f' {cell(pooled, PCT(name)) + " " + mark(pooled, d):34s} {tag}')
