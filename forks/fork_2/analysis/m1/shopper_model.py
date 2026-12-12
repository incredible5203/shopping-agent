"""M1's shopper model (v13 plan, section 2), fitted on public race records and judged on reply prediction.

Reads the public race harvests (field_divergence.py's loader); nothing downloaded is executed. Question parsing
keeps the listed order (failure_mechanisms.asked). Reply classes come from shopper_replies.py.

**The model of one question** (properties p1..pk listed for an item, in order):
- **Subjects.** A property that the task's other runs heard as a stated requirement is a known point (leave-one-run-out:
  the current run is excluded from the estimate). Any other listed property is a hidden subject (a decoy, or a point
  never drawn out) with probability `q`.
- **Pacing.** In a pacing world, a question listing two or more properties gets a pacing reply with probability
  `r[width]` (widths 2, 3-4, 5+). Other worlds never pace. A world paces when pacing replies answer more than 2% of
  its stacked questions in the race (a world trait, identified from that race's replies).
- **One subject per message.** Otherwise the first subject in the listed order takes the reply:
  - a known point is stated with probability 1 - `e` (otherwise the task's pool reply);
  - a hidden subject gets the task's pool reply;
  - no subject gets the pool reply.
- **The pool.** Each task answers "nothing I hold" from one pool: confused or no preference. It is identified from
  the task's other runs.

**Classes predicted:** requirement, pool, pacing (and "other" for everything else, given a small floor).

**Fitting.** `q`, `e` and `r` by grid search maximising the mean log-likelihood on the fitting races.

**Judging** on another race. The mean log-likelihood per question is compared with a shape-only baseline, which
uses class frequencies by width and task shape from the fitting races. The judge also reports:
- the requirement rate by the position of the first known point, predicted and observed;
- the pacing rate by width in pacing worlds.

Usage: python3 -I shopper_model.py --fit RAW49 RAW50 --judge RAW51 [--json OUT]
       python3 -I shopper_model.py --params m1_params_race52.json --judge RAW52 [--json OUT]
"""
import argparse
import collections
import gzip
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import failure_mechanisms as FMOD  # noqa: E402
import field_divergence as FD  # noqa: E402
import race_process_probe as P  # noqa: E402
import shopper_replies as S  # noqa: E402

CLASSES = ('requirement', 'pool', 'pacing', 'other')
FLOOR = 0.01


def width_bucket(k):
    return '1' if k <= 1 else '2' if k == 2 else '3-4' if k <= 4 else '5+'


def load_race(raw):
    """Questions of one race: (run key, task, family, ordered props, item, class, stated props)."""
    runs = FD.load(raw)
    family = {}
    for agent in json.load(open(raw + '/race-selection.json'))['agents']:
        doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        for g in (doc.get('body') or {}).get('generated_results') or []:
            for it in (g.get('items') or {}).get('items') or []:
                family[it['item_id']] = it['family']
    spread = S.reply_spread(runs)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by.items()}
    shape = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    questions = []
    for i, r in enumerate(runs):
        for message, reply in r['pairs']:
            asked = FMOD.asked(message)
            if not asked:
                continue
            item, props = asked[0]
            props = [p for p in props if p]
            if not props:
                continue
            kind, named = S.reply_class(reply, spread, vocab[r['task']])
            cls = 'requirement' if kind == 'requirement' else 'pacing' if kind == 'pacing' else \
                'pool' if kind in ('confused', 'no preference') else 'other'
            questions.append({'run': i, 'task': r['task'], 'family': family.get(r['task'], ''), 'shape': shape[r['task']],
                              'props': props, 'class': cls, 'pool_kind': kind if kind in ('confused', 'no preference') else None,
                              'named': sorted(named)})
    return questions


def structure(questions):
    """Per question: known points (leave-one-run-out), task pool, world pacing flag."""
    heard = collections.defaultdict(lambda: collections.defaultdict(set))
    pools = collections.defaultdict(collections.Counter)
    for q in questions:
        if q['class'] == 'requirement':
            for p in q['named']:
                heard[q['task']][p].add(q['run'])
        if q['pool_kind']:
            pools[q['task']][q['pool_kind']] += 1
    paced = collections.defaultdict(lambda: [0, 0])
    for q in questions:
        if len(q['props']) >= 2:
            paced[q['family']][0] += 1
            paced[q['family']][1] += q['class'] == 'pacing'
    pacing_world = {f: (n and p / n > 0.02) for f, (n, p) in paced.items()}
    for q in questions:
        q['points'] = {p for p, rs in heard[q['task']].items() if len(rs - {q['run']}) >= 2}
        q['pacing_world'] = bool(pacing_world.get(q['family']))
    return pacing_world


VARIANT = 'A'


def predict(q, prm):
    """Class distribution for one question under parameters prm = (q, e, r).

    Variant A: in a pacing world a stacked question paces with probability r[width].
    Variant B: it paces with probability r[width] only when it names two or more subjects (known points count as
    subjects; each other property is one with probability q)."""
    qd, e, r = prm
    k = len(q['props'])
    dist = collections.Counter()
    rate = r.get(width_bucket(k), 0.0) if (q['pacing_world'] and k >= 2) else 0.0
    if VARIANT == 'A' or rate == 0.0:
        pace = rate
    else:
        known = sum(1 for p in q['props'] if p in q['points'])
        unknown = k - known
        p0 = (1 - qd) ** unknown
        p1 = unknown * qd * (1 - qd) ** max(unknown - 1, 0)
        two = 1.0 if known >= 2 else (1 - p0) if known == 1 else max(0.0, 1 - p0 - p1)
        pace = rate * two
    dist['pacing'] += pace
    rest = 1.0 - pace
    reach = 1.0
    for p in q['props']:
        if p in q['points']:
            dist['requirement'] += rest * reach * (1 - e)
            dist['pool'] += rest * reach * e
            reach = 0.0
            break
        dist['pool'] += rest * reach * qd
        reach *= (1 - qd)
    dist['pool'] += rest * reach
    total = sum(dist.values())
    out = {c: (dist[c] / total) * (1 - FLOOR * len(CLASSES)) + FLOOR for c in CLASSES}
    return out


def loglik(questions, prm):
    return sum(math.log(predict(q, prm)[q['class']]) for q in questions) / max(len(questions), 1)


def fit(questions):
    best = None
    for qd in [x / 20 for x in range(1, 19)]:
        for e in [x / 20 for x in range(0, 12)]:
            prm = (qd, e, {})
            ll = loglik([q for q in questions if not (q['pacing_world'] and len(q['props']) >= 2)], prm)
            if best is None or ll > best[0]:
                best = (ll, qd, e)
    _, qd, e = best
    r = {}
    for b in ('2', '3-4', '5+'):
        sel = [q for q in questions if q['pacing_world'] and width_bucket(len(q['props'])) == b]
        if VARIANT == 'A':
            r[b] = sum(q['class'] == 'pacing' for q in sel) / len(sel) if sel else 0.0
        else:
            best_r = max(((sum(math.log(predict(q, (qd, e, {b: x / 20}))[q['class']]) for q in sel), x / 20) for x in range(0, 21)), default=(0, 0.0))
            r[b] = best_r[1]
    return (qd, e, r)


def baseline_fit(questions):
    tab = collections.defaultdict(collections.Counter)
    for q in questions:
        tab[(width_bucket(len(q['props'])), q['shape'])][q['class']] += 1
    return tab


def baseline_ll(questions, tab):
    total = 0.0
    for q in questions:
        c = tab[(width_bucket(len(q['props'])), q['shape'])]
        n = sum(c.values())
        p = (c[q['class']] / n if n else 0.25) * (1 - FLOOR * len(CLASSES)) + FLOOR
        total += math.log(p)
    return total / max(len(questions), 1)


def position_table(questions, prm):
    rows = collections.defaultdict(lambda: [0, 0.0, 0])
    for q in questions:
        pos = next((i for i, p in enumerate(q['props']) if p in q['points']), None)
        if pos is None:
            continue
        key = str(min(pos, 3)) + ('+' if pos >= 3 else '')
        cell = rows[(key, 'pacing world' if q['pacing_world'] else 'other world')]
        cell[0] += 1
        cell[1] += predict(q, prm)['requirement']
        cell[2] += q['class'] == 'requirement'
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fit', nargs='*', default=[])
    ap.add_argument('--params', help='frozen parameters and baseline table (JSON), used instead of --fit')
    ap.add_argument('--judge', nargs='*', default=[])
    ap.add_argument('--json')
    args = ap.parse_args()
    if args.params:
        frozen = json.load(open(args.params))
        prm = (frozen['q'], frozen['e'], frozen['r'])
        base = collections.defaultdict(collections.Counter)
        for k, v in frozen['baseline_table'].items():
            w, sh = k.split('|')
            base[(w, sh)] = collections.Counter(v)
        report = {'params_file': args.params, 'params': {'q': prm[0], 'e': prm[1], 'r': prm[2]}, 'judged': {}}
        print(f'frozen parameters from {args.params}: q={prm[0]} e={prm[1]} r={prm[2]}')
    else:
        fitq = []
        for raw in args.fit:
            qs = load_race(raw)
            structure(qs)
            fitq += qs
        prm = fit(fitq)
        base = baseline_fit(fitq)
        report = {'fitted_on': args.fit, 'params': {'q': prm[0], 'e': prm[1], 'r': prm[2]}, 'n_fit': len(fitq),
                  'fit_ll': loglik(fitq, prm), 'fit_baseline_ll': baseline_ll(fitq, base), 'judged': {}}
        print(f"fitted on {len(fitq)} questions: q={prm[0]} e={prm[1]} r={prm[2]}; mean log-lik {report['fit_ll']:.4f} "
              f"(shape-only baseline {report['fit_baseline_ll']:.4f})")
    for raw in args.judge:
        qs = load_race(raw)
        worlds = structure(qs)
        ll, bl = loglik(qs, prm), baseline_ll(qs, base)
        name = os.path.basename(os.path.dirname(raw.rstrip('/')))
        print(f'== judged on {name}: {len(qs)} questions; pacing worlds {sorted(f[:8] for f, v in worlds.items() if v)}')
        print(f'   mean log-likelihood per question: M1 {ll:.4f}, shape-only baseline {bl:.4f}, difference {ll - bl:+.4f}')
        obs = collections.Counter(q['class'] for q in qs)
        pred = collections.Counter()
        for q in qs:
            for c, p in predict(q, prm).items():
                pred[c] += p
        print('   class totals, observed / predicted: ' + ', '.join(f'{c} {obs[c]} / {pred[c]:.0f}' for c in CLASSES))
        print('   requirement rate by position of the first known point (n, predicted, observed):')
        pos = position_table(qs, prm)
        for key in sorted(pos):
            n, p, o = pos[key]
            print(f'     {key[0]:3s} {key[1]:12s} n={n:5d}  predicted {p / n:5.1%}  observed {o / n:5.1%}')
        pr = collections.defaultdict(lambda: [0, 0])
        for q in qs:
            if q['pacing_world'] and len(q['props']) >= 2:
                cell = pr[width_bucket(len(q['props']))]
                cell[0] += 1
                cell[1] += q['class'] == 'pacing'
        print('   pacing rate by width in pacing worlds (observed; predicted is r): ' +
              ', '.join(f"{b}: {p / n:.0%} of {n} (r {prm[2].get(b, 0):.0%})" for b, (n, p) in sorted(pr.items())))
        report['judged'][name] = {'n': len(qs), 'll': ll, 'baseline_ll': bl, 'observed': dict(obs), 'predicted': {c: pred[c] for c in CLASSES},
                                  'positions': {f'{k[0]}|{k[1]}': v for k, v in pos.items()}, 'pacing': {k: v for k, v in pr.items()}}
    if args.json:
        json.dump(report, open(args.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
