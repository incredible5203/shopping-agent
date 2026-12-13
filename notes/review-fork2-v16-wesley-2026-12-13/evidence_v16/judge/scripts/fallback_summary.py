"""The no-sasu_v8 fallback (every agent with >=150 runs as control in turn), from g1_race_measures' JSON on scratch
harvest views without sasu_v8 (races 50-52). The frozen script reports each control; the median verdict the
pre-registration names is computed here, three ways (median of LS against median of bars; median of LS-minus-bar;
majority of PASS), and with controls restricted to those whose own runs send no pre-cart non-interview message."""
import sys
sys.dont_write_bytecode = True
import json, statistics
S = '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge/out'
for n in (50, 51, 52):
    res = json.load(open(f'{S}/g1_nosasu_race{n}.json'))
    print(f'==== race {n}: {len(res)} controls')
    rows = []
    for r in res:
        c = r['pairing'].split('control ')[-1]
        rows.append((c, r['ls'], r['ls_bar'], len(r['ls_null']), r['g12'][2], r['g13'][0], r['g13'][1]))
        print(f"   control {c[:20]:20} LS {r['ls']:+4d} bar {r['ls_bar']} (null n={len(r['ls_null'])}) {'PASS' if r['ls_bar'] is not None and r['ls'] <= r['ls_bar'] else 'FAIL' if r['ls_bar'] is not None else 'no null'}"
              f" | G1-2 {r['g12'][2]:+.1f}% {'PASS' if r['g12'][2] >= -2 else 'FAIL'} | G1-3 {r['g13'][0]} vs {r['g13'][1]} {'PASS' if r['g13'][0] <= r['g13'][1] + 2 else 'FAIL'}")
    have = [x for x in rows if x[2] is not None]
    ls = statistics.median(x[1] for x in rows)
    bar = statistics.median(x[2] for x in have) if have else None
    diff = statistics.median(x[1] - x[2] for x in have) if have else None
    npass = sum(x[1] <= x[2] for x in have)
    print(f'   median LS {ls}; median bar {bar}; median (LS - bar) {diff}; LS PASS in {npass} of {len(have)} controls with a null ({len(rows) - len(have)} without)')
    g12 = statistics.median(x[4] for x in rows)
    g13 = sum(x[5] <= x[6] + 2 for x in rows)
    print(f'   G1-2 median {g12:+.2f}% ; G1-3 PASS in {g13} of {len(rows)} controls')
    clean = [x for x in have if x[6] == 0]
    if clean:
        print(f'   controls with no pre-cart non-interview message ({len(clean)}): median LS {statistics.median(x[1] for x in clean)}, '
              f'median bar {statistics.median(x[2] for x in clean)}, PASS {sum(x[1] <= x[2] for x in clean)} of {len(clean)}')
