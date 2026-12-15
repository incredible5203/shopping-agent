"""The registered end-path bars of the v20 plan on one race, with every run whose ending differs traced.

For the v20 review. The builder judged A and B on races 49 to 53 and, after one bar failed, changed how an ending
is counted (the rule approved and then refined on December 15). Race 54 was harvested after that, so it is a race
the rule was not fitted on. This script reads the replay pickles of one race (made with the builder's
finish_replay.py and decline_replay.py, unchanged) and prints:

  1. the registered bars as written in the plan (net at least v19's at both step counts and in both modes; no order
     turned into a decline; declines not above v19's);
  2. the same nets under the approved rule and under the refined rule (as judge_replays_corrected.py counts them);
  3. every run whose ending differs between the two arms: who ran it, whether it passed, both endings, how each is
     counted, the lines the run had seen unavailable, and the entries v20's end path wrote (end_counts_fixed,
     end_faults, proven_order), read by replaying v20's finish once more on that run.

Nothing is written. Usage (in a replay work directory):
    python3 -I -B judge_race.py REPO_ROOT RACE V19_PATH V20_PATH [--list N] [--fixed]
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
root, race, v19, v20 = sys.argv[1], int(sys.argv[2]), os.path.realpath(sys.argv[3]), os.path.realpath(sys.argv[4])
show = int(sys.argv[sys.argv.index('--list') + 1]) if '--list' in sys.argv else 400
V17 = os.path.join(root, 'forks/fork_2/analysis/v17-build')
sys.path.insert(0, V17)
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import decline_replay as D  # noqa: E402
import engine51 as E  # noqa: E402
import finish_replay as F  # noqa: E402

if '--fixed' in sys.argv:   # the roles and carts of replay_roles.py, as the replays under replay_fixed.py had them
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import replay_roles  # noqa: E402
    replay_roles.apply(E)
E.PATHS['v19'], E.PATHS['v20'] = v19, v20
G = F.G
KINDS = ('end_counts_fixed', 'end_faults', 'proven_order', 'proven_basket', 'finish_bought', 'finish_declined')


def label(passed, out, acc):
    lines = out[1] if isinstance(out, tuple) and out[0] in ('bought', 'filled') else None
    if lines is None:
        return 'neutral'
    accepted = bool(lines) and all(i in acc for i in lines)
    return 'harm' if passed and not accepted else 'rescue' if (not passed and accepted) else 'neutral'


def at(e):
    calls = E.calls_of(e['body'])
    k = E.final_buy(calls)
    if k is None:
        ks = [i for i, c in enumerate(calls) if c['role'] == 'refuse']
        k = ks[0] if ks else len(calls) - 1
    return calls, k


def traced(e, left):
    """v20's finish once more on this run, as finish_replay._act builds it, for the entries its end path wrote."""
    calls, k = at(e)
    t = e['body']['task_id']
    cart = E.cart_at(calls, k)
    V = G['V']
    keys, ep0 = E.keys_for(V, calls, k)
    secs = {line: (E.section_of(ep0, line) or '') for line in cart}
    order = list(dict.fromkeys(secs.values())) or list(G['ne'][t]['sections'] or [])
    tsecs = list(G['ne'][t]['sections'] or [])
    if G.get('task_items') and len(tsecs) >= 2:
        names = {s.lower(): s for s in secs.values() if s}
        order = [names.get(s, s) for s in tsecs]
    src = D._own(t, calls, k, order)
    items = [(s.lower(), s, sum(q for line, q in cart.items() if (secs.get(line) or '').lower() == s.lower()) or 1, list(src.get(s.lower(), []))) for s in order]
    if not items:
        return []
    ep, store = E.build(V, calls, k, items, keys=keys)
    store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}
    store.cart = dict(cart)
    E.set_cart(ep, cart, 0)
    if left is None:
        left = ep.finish_keep() + len(ep.items) + ep.limits.fill_cart_keep
    ep.max_steps = ep.step + left
    mark = len(ep.trace)
    try:
        ep.finish()
    except Exception as ex:
        return [f'call error {type(ex).__name__}']
    return [{k2: v for k2, v in x.items()} for x in ep.trace[mark:] if x.get('kind') in KINDS or str(x.get('kind', '')).startswith('end_')]


G['ne'] = pickle.load(open(f'needs{race}.pkl', 'rb'))
_, G['parsed'], _ = pickle.load(open(f'parsed{race}.pkl', 'rb'))
eps = pickle.load(open(f'eps{race}.pkl', 'rb'))
E.learn_roles([e['body'] for e in eps if e['body']])
G['ver'] = 'v20'
D._init()
by_run = {(e['body']['task_id'], e['agent'], e['run']): e for e in eps if e['body']}
fails = []
print(f'race {race}: {len(by_run)} runs with a body, {len({a for _, a, _ in by_run})} agents')

for name in ('v19', 'v20'):
    d = pickle.load(open(f'decline_replay{race}_{name}.pkl', 'rb'))
    print(f'decline path, {name}: ' + '; '.join(f'{w}: harms {c["harm"]}, rescues {c["rescue"]}, net {c["rescue"] - c["harm"]:+d}' for w, c in zip(('at the steps', 'with 20 left'), d['counts'])) if isinstance(d, dict) and 'counts' in d else f'decline path, {name}: {type(d).__name__} (read the .out file)')

for t in ('', '_task'):
    G['task_items'] = bool(t)
    a = pickle.load(open(f'finish_replay{race}_v19{t}.pkl', 'rb'))
    b = pickle.load(open(f'finish_replay{race}_v20{t}.pkl', 'rb'))
    mode = 'task items' if t else 'cart items'
    for j, when in enumerate(('at the steps', 'with 20 left')):
        na = a['counts'][j]['rescue'] - a['counts'][j]['harm']
        nb = b['counts'][j]['rescue'] - b['counts'][j]['harm']
        turned = [run for run, (_, _, outs) in a['per_run'].items()
                  if outs[j][0] in ('bought', 'filled') and b['per_run'].get(run, (0, 0, [('?',)] * 2))[2][j][0] == 'declined']
        da = sum(1 for _, _, outs in a['per_run'].values() if outs[j][0] == 'declined')
        db = sum(1 for _, _, outs in b['per_run'].values() if outs[j][0] == 'declined')
        print(f'\nend path ({mode}), {when}: v19 harms {a["counts"][j]["harm"]}, rescues {a["counts"][j]["rescue"]}, net {na:+d}; '
              f'v20 harms {b["counts"][j]["harm"]}, rescues {b["counts"][j]["rescue"]}, net {nb:+d}; order -> decline {len(turned)}; declined {da} -> {db}')
        print(f'   registered bars: net {"pass" if nb >= na else "FAIL"}; no order turned into a decline {"pass" if not turned else "FAIL"}; declines {"pass" if db <= da else "FAIL"}')
        if nb < na:
            fails.append(f'{mode} {when}: net {nb:+d} below v19 {na:+d}')
        rows = []
        tally = collections.Counter()
        net = {'approved': [na, nb], 'refined': [na, nb]}
        for run, (passed, term, outs) in sorted(a['per_run'].items()):
            other = b['per_run'].get(run)
            if not other or other[2][j] == outs[j]:
                continue
            e = by_run[run]
            calls, k = at(e)
            keys, ep0 = E.keys_for(G['V'], calls, k)
            gone = set(ep0.unavailable) | set(ep0.gone)
            acc = a['acc'].get(run[0], set())
            labs = []
            for n, (arm, out) in enumerate((('v19', outs[j]), ('v20', other[2][j]))):
                lab = label(passed, out, acc)
                lines = out[1] if isinstance(out, tuple) else []
                hit = [i for i in lines if i in gone]
                labs.append((lab, hit))
                if lab != 'neutral' and hit:
                    delta = 1 if lab == 'rescue' else -1
                    net['approved'][n] -= delta
                    if lab == 'rescue':
                        net['refined'][n] -= delta
            tally[(('passed' if passed else 'failed'), labs[0][0], labs[1][0])] += 1
            rows.append((run, passed, term, outs[j], other[2][j], labs, e))
        print(f'   runs whose ending differs: {len(rows)}; by (run, v19 counted, v20 counted): {dict(sorted(tally.items()))}')
        for rule, (xa, xb) in net.items():
            print(f'   under the {rule} rule: net v19 {xa:+d}, v20 {xb:+d} -> {"pass" if xb >= xa else "FAIL"}')
        if j == 0:
            for run, passed, term, oa, ob, labs, e in rows[:show]:
                G['ver'] = 'v20'
                try:
                    notes = traced(e, None)
                except Exception as ex:
                    notes = [f'trace error {type(ex).__name__}: {ex}']
                brief = []
                for x in notes:
                    if isinstance(x, dict):
                        brief.append({kk: (vv if kk != 'faults' else [str(f)[:70] for f in vv]) for kk, vv in x.items()})
                    else:
                        brief.append(x)
                print(f'      {run[0]} {run[1]} run {run[2]}: {"passed" if passed else "failed"} ({term}) | v19 {oa[0]} {list(oa[1])} [{labs[0][0]}{", seen unavailable " + str(labs[0][1]) if labs[0][1] else ""}]'
                      f' | v20 {ob[0]} {list(ob[1])} [{labs[1][0]}{", seen unavailable " + str(labs[1][1]) if labs[1][1] else ""}] | v20 wrote {brief}')
print('\nregistered net bars:', 'every one passes' if not fails else 'FAIL: ' + '; '.join(fails))
