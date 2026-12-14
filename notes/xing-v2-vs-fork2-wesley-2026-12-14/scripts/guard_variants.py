"""The fork's spend guard replayed on logged episodes of the unmodified source, with the fork's own figures, in two
forms: as fork_3 v0 holds it (the heavy model plans only if the loop's allowance also fits), and with the plan
given to the heavy model whenever the plan's own estimate fits. Each episode is followed up to the first call the
guard would not have admitted, since it would go on differently after it.

The figures are copied from forks/fork_3/analysis/v0-build/make_f1.py (the fork file itself is not loaded or run).
A call's kind is read from the head of its prompt; a call that offers the store's tools is a loop turn.

usage: python3 -I -B guard_variants.py RUN_ROOT [RUN_ROOT ...]     (run folders named CELL-ARM-sSEED)
"""
import collections
import glob
import json
import os
import statistics
import sys

CEILING = min((2.0 - 0.0067 * 30) / 30, (5.0 - 0.0067 * 90) / 90)
GUESS = {('brief', 'heavy'): 0.0058, ('plan', 'light'): 0.0034, ('judge', 'heavy'): 0.0188, ('judge', 'light'): 0.0007, ('review', 'heavy'): 0.0292,
         ('review', 'light'): 0.0033, ('alts', 'heavy'): 0.0065, ('loop', 'light'): 0.0015, ('hear', 'light'): 0.0003, ('shape', 'light'): 0.0003,
         ('open', 'light'): 0.0003, ('note', 'light'): 0.0005}
PLAN = (0.0108, 0.0158, 0.0202, 0.0268, 0.0353)
LOOP = (0.0068, 0.0071, 0.0179, 0.0148, 0.029)
HEADS = (('brief', 'You prepare a shopping task'), ('plan', '<role> You choose the question'), ('judge', 'You are the last check before'),
         ('review', 'A shopping agent wants to end'), ('hear', '<role> A shopping agent asked'), ('shape', 'A store tool returned'),
         ('open', '<role> You check'), ('note', 'While a shopping agent works'), ('note', '<role> While a shopping agent works'))
NAMES = {'brief': 'request reading', 'plan': 'question plan', 'judge': 'cart judgment', 'review': 'decline review', 'loop': 'loop turn'}


def text_of(message):
    c = message.get('content')
    if isinstance(c, list):
        c = ' '.join(str(p.get('text', '')) for p in c if isinstance(p, dict))
    return ' '.join(str(c or '').split())


def kind_of(row):
    q = row.get('request') or {}
    if q.get('tools'):
        return 'loop'
    head = text_of((q.get('messages') or [{}])[0])[:80]
    return next((k for k, h in HEADS if head.startswith(h)), '')


def first_refused(rows, goals, built):
    seen, spent = {}, 0.0
    for at, r in enumerate(rows):
        kind, side = kind_of(r), 'heavy' if 'sonnet' in str(r.get('model')) else 'light'
        prior = PLAN[min(max(goals, 1), 5) - 1] if kind == 'plan' and side == 'heavy' else GUESS.get((kind, side), GUESS[('judge', side)])
        guess = max(prior, seen.get((kind, side), 0.0))
        room = CEILING - spent
        fits = guess <= room
        if fits and built and kind == 'plan' and side == 'heavy':
            fits = guess + LOOP[min(max(goals, 1), 5) - 1] + GUESS[('judge', 'light')] <= room
        if not fits:
            return at, kind, side, spent
        cost = r.get('cost') or 0.0
        spent += cost
        seen[(kind, side)] = max(seen.get((kind, side), 0.0), cost)
    return None


episodes = []
for root in sys.argv[1:]:
    for run in sorted(glob.glob(os.path.join(root, '*-s[0-9]*/'))):
        if not os.path.exists(run + 'summary.json'):
            continue
        rows_of = collections.OrderedDict()
        for line in open(run + 'calls.jsonl'):
            r = json.loads(line)
            rows_of.setdefault(r['episode'], []).append(r)
        for line in open(run + 'episodes.jsonl'):
            e = json.loads(line)
            if e['episode'] in rows_of:
                episodes.append((len(e['task'].split('+')), rows_of[e['episode']], bool((e.get('verdict') or {}).get('correct'))))
print(f'ceiling ${CEILING:.5f}; episodes {len(episodes)}')
for built, label in ((True, 'as fork_3 v0 holds it: the heavy model plans only if the loop\'s allowance fits as well'), (False, 'the heavy model plans whenever the plan\'s own estimate fits')):
    print(f'== {label}')
    for goals in sorted({e[0] for e in episodes}):
        group = [e for e in episodes if e[0] == goals]
        first, turns, money, passed = collections.Counter(), [], [], 0
        for _, rows, ok in group:
            hit = first_refused(rows, goals, built)
            if not hit:
                continue
            at, kind, side, spent = hit
            first[f'{side} {NAMES.get(kind, kind or "other")}'] += 1
            passed += ok
            if kind == 'loop':
                rest = [r for r in rows[at:] if kind_of(r) == 'loop']
                turns.append(len(rest))
                money.append(sum(r.get('cost') or 0.0 for r in rest))
        line = f"   {goals} goals ({len(group):3d} episodes): touched {sum(first.values()):3d}, of them passed {passed:3d}; the first call not admitted: " + (', '.join(f'{k} {n}' for k, n in first.most_common()) or 'none')
        if turns:
            line += f"; where it is a loop turn, the loop loses {statistics.median(turns):.0f} turns at the median ({max(turns)} at most) and ${statistics.median(money):.4f}"
        print(line)
