"""R3 detail: split confused->next pairs by the confused question's width and whether the re-ask narrowed; examples."""
import collections, sys, random
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v13plan-review/scripts')
import r3_reask as R  # noqa: E402
import common as C  # noqa: E402

for race in (49, 50, 51):
    rows = R.rows_for(race)
    print(f'== race {race}')
    for w0 in ('single', 'stacked'):
        sub = [x for x in rows if (x['width0'] == 1) == (w0 == 'single')]
        for move in ('same prop, same item', 'same prop, other item', 'only new properties'):
            p, n = R.rate([x for x in sub if x['move'] == move])
            print(f'   confused question {w0:7s} -> {move:24s} n={n:5d} requirement {p:.1%}')
        a, na = R.rate([x for x in sub if x['reask']])
        b, nb = R.rate([x for x in sub if not x['reask']])
        print(f'   confused question {w0:7s}: re-ask {a:.1%} (n={na}) vs new {b:.1%} (n={nb}) diff {a - b:+.1%}')
    # share of confused replies (several-item) that followed a question naming a held-back property
    nh = sum(x['named_held'] for x in rows)
    print(f'   confused question named a held-back property: {nh}/{len(rows)} = {nh / len(rows):.0%}')
