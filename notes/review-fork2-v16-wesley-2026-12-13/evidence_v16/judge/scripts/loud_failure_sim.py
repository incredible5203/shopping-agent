"""Would a race-53 world whose tools the role table does not know fail loudly? Simulated on race 52 by deleting the
race-52 entries from the scratch copy's role table in memory (the repo is untouched):
(a) every race-52 finishing name removed; (b) only w-b8a5cf's mode tool removed; (c) only the decline tool of
w-8e8aeb removed (a world whose buy tool is known and decline tool unknown); (d) w-0a1d70's mode tool keeps its name
but its mode values are new."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge/mirror_new/forks/fork_2/analysis/tools')
import contextlib, io, copy
import g1_race_measures as G
RAW = '/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
ROLE0, MODE0 = dict(G.E.ROLE), copy.deepcopy(G.E.MODE_ROLE)


def run(label, drop=(), drop_mode=(), new_modes=()):
    G.E.ROLE.clear(); G.E.ROLE.update({k: v for k, v in ROLE0.items() if k not in drop})
    G.E.MODE_ROLE.clear(); G.E.MODE_ROLE.update({k: v for k, v in copy.deepcopy(MODE0).items() if k not in drop_mode})
    for k in new_modes:
        key, modes = G.E.MODE_ROLE[k]
        G.E.MODE_ROLE[k] = (key, {m + '_x': r for m, r in modes.items()})
    runs = G.load(RAW)
    buf = io.StringIO(); code = 0
    with contextlib.redirect_stdout(buf):
        try:
            G.check_worlds(runs)
        except SystemExit as e:
            code = e.code
    print(f'== {label}: exit {code}')
    print('   ' + buf.getvalue().strip().replace('\n', '\n   '))
    if code == 0:
        by = G.annotate(runs)
        for who in ('train', 'sasu_v8'):
            e = [G.endgame(r) for r in runs if r['agent'] == who]
            print(f'   {who}: E-1 {sum(x[0] for x in e)}, E-2 {sum(x[1] for x in e)}, E-3 {sum(x[2] for x in e)}')
        e = [G.endgame(r) for r in runs if r['agent'] not in ('train', 'sasu_v8')]
        print(f'   field: E-1 {sum(x[0] for x in e)}, E-2 {sum(x[1] for x in e)}, E-3 {sum(x[2] for x in e)}')


run('(0) role table as frozen')
run('(a) all race-52 finishing names unknown', drop=('order_item', 'pass_request'), drop_mode=('TaskWrapUp', 'order_end'))
run('(b) only order_end unknown', drop_mode=('order_end',))
run('(c) only pass_request (w-8e8aeb decline) unknown', drop=('pass_request',))
run('(d) TaskWrapUp known, its mode values new', new_modes=('TaskWrapUp',))
