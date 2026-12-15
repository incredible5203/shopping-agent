"""v21's own reading of the races' refused checkouts (stage G1, `Ending.checkout_refused`), and what the races did next.

For the v21 review. A refused checkout in races 51-54 carries one to three shopper messages, and they can have different
grounds (the builder's R3: stock, budget, price, drop together). v21 joins the messages into one text (`spoken`) and
files the refusal under one ground, testing price first, then stock, then "budget up", then drop, and only then reads a
figure as a new limit (`stated_limit`). This script runs that method of the frozen agent on every refused checkout of
the races, in a state rebuilt from the run's own calls with the builder's repaired replay instrument (roles<RACE>.json
of his v21 work folders, read only), and compares it with R3's message-by-message grounds.

For each refusal: R3's grounds of its messages; the ground v21 files; whether v21 records a stated limit and which; the
cart total at the refusal as v21 computes it. For each refusal that holds a "budget down" message (R3), the figure that
message states (the largest figure in it) and whether v21's stated limit equals it.

Then what the race did next, for the premises of stage G and of fixture E1:
  - after a "budget down" message stating a figure: the run's final accepted order, its total (prices as the agent read
    them at that call) against the figure, and whether the run passed; or a decline, and whether it passed;
  - after a stock refusal of a one-line cart: whether the run's final order holds that same line, and whether it passed.

Every run's rows are saved as refusal_reading<RACE>.pkl beside the agent copy (outside the repository), for
misread_outcomes.py.

usage: python3 -I -B refusal_reading.py REPO_ROOT WORK_ROOT AGENT_COPY RACE [RACE ...]
       (WORK_ROOT holds the builder's v21-replay<RACE>/ folders; AGENT_COPY is a copy of agent_v21.py outside the repo)
"""
import collections
import os
import pickle
import re
import runpy
import sys
from multiprocessing import Pool

sys.dont_write_bytecode = True
root, work_root, agent = sys.argv[1], sys.argv[2], os.path.realpath(sys.argv[3])
races = [int(r) for r in sys.argv[4:]]
INSTR = os.path.join(root, 'forks/fork_2/analysis/v21-instruments')
sys.path.insert(0, os.path.join(INSTR, 'replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

_argv = sys.argv
sys.argv = ['r3', root, work_root]          # R3's file with no race given: only its definitions run
ground = runpy.run_path(os.path.join(INSTR, 'r3_checkout_events.py'), run_name='r3lib')['ground']
sys.argv = _argv
E.PATHS['v21'] = agent
FIG = re.compile(r'\d[\d,]*(?:\.\d+)?')
G = {}


def _init(race):
    work = os.path.join(work_root, f'v21-replay{race}')
    R.load(E, os.path.join(work, f'roles{race}.json'))
    G['V'] = E.Version('v21')


def state(calls, k):
    """v21's episode fed with the run's calls before call k, its keys inferred, the cart then set."""
    keys, ep = E.keys_for(G['V'], calls, k)
    ep.price_key, ep.stock_key = keys
    E.set_cart(ep, E.cart_at(calls, k), 0)
    return ep


def total_of(ep):
    lines = {i: ep.held_units(i) or 0 for i in ep.cart_ids()}
    prices = {i: ep.price_of(i) for i in lines if lines[i] > 0}
    if not prices or any(p is None for p in prices.values()):
        return None
    return float(sum(p * lines[i] for i, p in prices.items()))


def work(e):
    b = e['body']
    calls = E.calls_of(b)
    buys = [k for k, c in enumerate(calls) if c['role'] == 'buy']
    refused = [k for k in buys if R.classify(E, calls[k]['obs']) == 'refused']
    if not refused:
        return None
    out = []
    for k in refused:
        o = E.unwrap(calls[k]['obs'])
        texts = o.get('refusal') if isinstance(o, dict) else None
        texts = texts if isinstance(texts, list) else [texts] if isinstance(texts, str) else []
        texts = [t for t in texts if isinstance(t, str)]
        grounds = [ground(t) for t in texts]
        try:
            ep = state(calls, k)
            total = total_of(ep)
            mark = len(ep.trace)
            ep.checkout_refused({'observation': calls[k]['obs']})
            filed = next((x for x in ep.trace[mark:] if x.get('kind') == 'checkout_refused'), None)
            v21 = (filed or {}).get('ground', 'not filed')
            limit = getattr(ep, 'stated_limit', None)
            cart = dict(E.cart_at(calls, k))
        except Exception as ex:   # reported, never hidden
            total, v21, limit, cart = None, f'error {type(ex).__name__}', None, {}
        budget_figs = [max(float(f.replace(',', '')) for f in FIG.findall(t)) for t, g in zip(texts, grounds) if g == 'budget down' and FIG.findall(t)]
        out.append(dict(k=k, texts=texts, grounds=grounds, v21=v21, limit=limit, total=total, cart=cart, figure=min(budget_figs) if budget_figs else None))
    # what the run did after its first refusal
    k0 = refused[0]
    later = [k for k in buys if k > k0 and R.classify(E, calls[k]['obs']) == 'accepted']
    final = later[-1] if later else None
    end = 'ordered' if final is not None else ('declined' if b.get('termination_code') == 'declined' else str(b.get('termination_code')))
    final_total, final_cart = None, {}
    if final is not None:
        try:
            epf = state(calls, final)
            final_total, final_cart = total_of(epf), dict(E.cart_at(calls, final))
        except Exception:
            pass
    return dict(agent=e['agent'], task=b['task_id'], run=e['run'], world=str(b.get('family')), passed=bool(b.get('passed')),
                refusals=out, end=end, final_total=final_total, final_cart=final_cart)


def main():
    for race in races:
        work_dir = os.path.join(work_root, f'v21-replay{race}')
        eps = pickle.load(open(os.path.join(work_dir, f'eps{race}.pkl'), 'rb'))
        _init(race)
        todo = [e for e in eps if e['body']]
        del eps
        with Pool(10, initializer=_init, initargs=(race,)) as pool:
            rows = [r for r in pool.imap_unordered(work, todo, chunksize=8) if r]
        refusals = [(r, x) for r in rows for x in r['refusals']]
        print(f'\nrace {race}: runs with a refused checkout {len(rows)}; refused checkouts {len(refusals)}')
        by = collections.defaultdict(collections.Counter)
        for r, x in refusals:
            by[tuple(sorted(set(x['grounds'])))][x['v21']] += 1
        print("   R3's grounds of the refusal's messages -> the ground v21 files (counts)")
        for combo, c in sorted(by.items(), key=lambda kv: -sum(kv[1].values())):
            print(f'      {"+".join(combo) or "(no message)":32s} {sum(c.values()):4d}: {dict(c.most_common())}')
        bud = [(r, x) for r, x in refusals if 'budget down' in x['grounds']]
        why = collections.Counter()
        for r, x in bud:
            if x['v21'] == 'limit' and x['limit'] is not None and x['figure'] is not None and abs(x['limit'] - x['figure']) < 1e-6:
                why['read: the stated limit is the message figure'] += 1
            elif x['v21'] == 'limit':
                why[f'read as a limit, another figure ({x["limit"]} for {x["figure"]})'] += 1
            elif x['v21'] == 'budget up':
                why['filed "budget up": the figure is at or above the cart total' if x['total'] is not None and x['figure'] is not None and x['figure'] >= x['total'] - 1e-6 else 'filed "budget up" with the figure below the total'] += 1
            elif x['v21'] == 'price' and x['figure'] is not None and x['total'] is not None and x['figure'] < 0.2 * x['total'] and set(x['grounds']) == {'budget down'}:
                why['not read: the figure is under a fifth of the cart total'] += 1
            else:
                why[f'not read: filed "{x["v21"]}" (messages: {"+".join(sorted(set(x["grounds"])))})'] += 1
        print(f'   refusals holding a "budget down" message: {len(bud)}')
        for k, v in why.most_common():
            print(f'      {v:4d}  {k}')
        wrong_limit = [(r, x) for r, x in refusals if x['limit'] is not None and 'budget down' not in x['grounds']]
        print(f'   refusals with no "budget down" message for which v21 records a stated limit: {len(wrong_limit)}')
        for r, x in wrong_limit[:6]:
            print(f'      {r["agent"]} {r["task"]} {r["run"]}: limit {x["limit"]} total {x["total"]} {x["texts"]}')
        errors = collections.Counter(x['v21'] for _, x in refusals if x['v21'].startswith('error') or x['v21'] == 'not filed')
        if errors:
            print(f'   refusals v21 could not be run on: {dict(errors)}')
        # what followed a budget-down message, all agents and train
        for who in ('all', 'train'):
            c = collections.Counter()
            for r in rows:
                if who != 'all' and r['agent'] != who:
                    continue
                x = next((x for x in r['refusals'] if 'budget down' in x['grounds'] and x['figure'] is not None), None)
                if not x:
                    continue
                if r['end'] == 'ordered':
                    if r['final_total'] is None:
                        kind = 'ordered, total unknown'
                    elif r['final_total'] > x['figure'] + 1e-6:
                        kind = 'ordered over the stated figure'
                    else:
                        kind = 'ordered within the stated figure'
                else:
                    kind = r['end']
                c[(kind, 'passed' if r['passed'] else 'failed')] += 1
            print(f'   after a "budget down" message ({who}): ' + '; '.join(f'{k} {p}: {v}' for (k, p), v in sorted(c.items())))
        for who in ('all', 'train'):
            c = collections.Counter()
            for r in rows:
                if who != 'all' and r['agent'] != who:
                    continue
                x = r['refusals'][0]
                if x['grounds'] != ['stock'] or len(x['cart']) != 1:
                    continue
                line = next(iter(x['cart']))
                if r['end'] == 'ordered':
                    kind = 'ordered the same line again' if line in r['final_cart'] else 'ordered without that line'
                else:
                    kind = r['end']
                c[(kind, 'passed' if r['passed'] else 'failed')] += 1
            print(f'   after a stock refusal of a one-line cart ({who}): ' + '; '.join(f'{k} {p}: {v}' for (k, p), v in sorted(c.items())))
        with open(os.path.join(os.path.dirname(agent), f'refusal_reading{race}.pkl'), 'wb') as f:   # beside the agent copy, outside the repo
            pickle.dump(rows, f)


if __name__ == '__main__':
    main()
