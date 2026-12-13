"""Anthony's v16 review: does `pick_swap` (D1) show a rescue signature in races?

D1 acts on the model's checkout call: it replaces a cart line with a cheaper listing and returns the checkout with
a note. In a race body that appears as a cart change in the few steps before the first finishing call. The race
request text is null, so a task's cheapest-pick rule cannot be read; this is a signature count only.

Per run, over the cart states written in the WINDOW steps before the first finishing call (the same window and the
same readers as the pre-registered E-3, `forks/fork_2/analysis/tools/g1_race_measures.py`):
- kept swap: a non-empty cart A is followed by a different non-empty cart B with the same number of lines, and the
  last state before the first finishing call is B (no return to A);
- reverted swap: the cart goes A -> B -> A (E-3).

For each agent: runs, kept-swap runs and their passes, reverted-swap runs and their passes. `train` carries D1 in
races 51 (v8) and 52 (v13) and not in race 50 (v0). `sasu_v8` never carries D1.

Usage: python3 -I -B late_swap_signature.py RAW [RAW ...]   (from the repository root)
"""
import collections
import os
import sys

TOOLS = os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', 'forks', 'fork_2', 'analysis', 'tools')
sys.path.insert(0, os.path.abspath(TOOLS))
sys.dont_write_bytecode = True
import g1_race_measures as G  # noqa: E402

WINDOW = G.WINDOW


def lines_of(state):
    return dict(state or ())


def classify(r):
    first = r['ends'][0] if r['ends'] else None
    if not first:
        return None
    states = [lines_of(s) for si, ci, s in r['carts'] if (si, ci) < first[:2] and si >= first[0] - WINDOW]
    states = [s for s in states if s is not None]
    reverted = any(states[i] == states[i + 2] and states[i + 1] != states[i] for i in range(len(states) - 2))
    kept = False
    if len(states) >= 2 and states[-1]:
        last = states[-1]
        for s in states[:-1]:
            if s and s != last and len(s) == len(last) and set(s) != set(last):
                kept = True
                break
    return kept, reverted


def main():
    for raw in sys.argv[1:]:
        runs = G.load(raw)
        G.annotate(runs)
        rows = collections.defaultdict(collections.Counter)
        for r in runs:
            a = r['agent']
            c = rows[a]
            c['runs'] += 1
            c['pass'] += r['passed']
            res = classify(r)
            if res is None:
                continue
            kept, reverted = res
            if kept:
                c['kept'] += 1
                c['kept_pass'] += r['passed']
            if reverted:
                c['reverted'] += 1
                c['reverted_pass'] += r['passed']
        name = os.path.basename(os.path.dirname(raw.rstrip('/')))
        print(f'== {name}')
        print(f"   {'agent':14} {'runs':>5} {'pass':>5} {'kept':>5} {'kept_pass':>9} {'reverted':>8} {'rev_pass':>8}")
        field = collections.Counter()
        for a in sorted(rows, key=lambda a: (a not in ('train', 'sasu_v8'), a)):
            c = rows[a]
            if a in ('train', 'sasu_v8'):
                print(f"   {a:14} {c['runs']:5} {c['pass']:5} {c['kept']:5} {c['kept_pass']:9} {c['reverted']:8} {c['reverted_pass']:8}")
            else:
                field.update(c)
        print(f"   {'field (others)':14} {field['runs']:5} {field['pass']:5} {field['kept']:5} {field['kept_pass']:9} {field['reverted']:8} {field['reverted_pass']:8}")


if __name__ == '__main__':
    main()
