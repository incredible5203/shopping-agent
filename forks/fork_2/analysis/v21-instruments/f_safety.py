"""F's safety bar over every run of a phase: v21 instrument I11.

The bar (F1 of v20-prep/f-trial): every light loop call made at F's estimate cost at most that estimate.

Why a new script. v20-prep/f-trial/f_bars.py reads F1 together with the effect bars E1 and E2, which pair F's runs
with v19's on the trial's cells. The v20 build called it with the cells that had a v19 pair (K6 and KP6), so the
safety bar took the effect bars' scope and never read KL6, where the one call above its estimate was (Wesley's v20
review, V1; Kevin's Codex review). The cell names are not fixed in that script; the scope came from the call. The root
cause: a bar meant for every call shared a command with bars meant for a paired subset, and nothing checked that it
read the whole phase.

So here:
  - F1 stands alone and needs no pairing;
  - --phase DIR reads every run folder under DIR (any folder holding episodes.jsonl) and fails if one cannot be read;
  - the count is given per run, per cell (the folder name without its seed) and in total, with the smallest ratio of
    estimate to cost.
Matching is f_bars.py's: a `loop_guess` entry is matched to the first light-model loop row of the episode's calls
record at or after its time; an entry directly followed by the light model's refusal has no call and is skipped.

usage: python3 -I -B f_safety.py --phase DIR [--phase DIR ...] [RUN_DIR ...]
       python3 -I -B f_safety.py --self-test
"""
import collections
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True
LIGHT = 'anthropic/claude-haiku-5.5'


def events_of(run, ep):
    path = os.path.join(run, 'events', f"{ep['slot']}-{ep['task']}.json")
    if not os.path.exists(path):
        path = next(iter(glob.glob(os.path.join(run, 'events', f"*{ep['task']}*.json"))), None)
    if not path:
        return None
    raw = json.load(open(path))
    return [x for x in (raw if isinstance(raw, list) else raw.get('events', [])) if isinstance(x, dict)]


def made_at_estimate(evs):
    """[(estimate, cost)] for each light loop call made at F's estimate in one episode's trace."""
    rows = next((e.get('model', []) for e in reversed(evs) if e.get('kind') == 'calls'), [])
    loops = sorted([r for r in rows if r.get('call') == 'loop' and r.get('model') == LIGHT], key=lambda r: r.get('at', 0))
    out = []
    for i, e in enumerate(evs):
        if e.get('kind') != 'loop_guess':
            continue
        after = evs[i + 1] if i + 1 < len(evs) else {}
        if after.get('kind') == 'spend_skip' and after.get('model') == LIGHT:
            continue
        row = next((r for r in loops if r.get('at', 0) >= e.get('at', 0) - 0.05), None)
        if row is not None:
            out.append((float(e['f']), float(row.get('usd') or 0.0)))
    return out


def cell_of(run):
    name = os.path.basename(run.rstrip('/'))
    m = re.match(r'(.+?)-s(\d+)$', name)
    return m.group(1) if m else name


def self_test():
    guess = {'kind': 'loop_guess', 'f': 0.006, 'at': 10.0}
    skip = {'kind': 'spend_skip', 'model': LIGHT}
    calls = {'kind': 'calls', 'model': [{'call': 'loop', 'model': LIGHT, 'at': 10.1, 'usd': 0.005},
                                        {'call': 'loop', 'model': LIGHT, 'at': 20.1, 'usd': 0.007}]}
    cases = [('one call under its estimate', [guess, calls], [(0.006, 0.005)]),
             ('an estimate refused at once: no call', [guess, skip, calls], []),
             ('a later call above its estimate', [dict(guess, at=20.0), calls], [(0.006, 0.007)])]
    good = 0
    for name, evs, want in cases:
        got = made_at_estimate(evs)
        good += got == want
        print('ok ' if got == want else 'BAD', name, got)
    print('passed', good, 'of', len(cases))
    sys.exit(0 if good == len(cases) else 1)


def main():
    args = sys.argv[1:]
    if '--self-test' in args:
        self_test()
    runs = []
    while '--phase' in args:
        i = args.index('--phase')
        root = args[i + 1]
        del args[i:i + 2]
        found = sorted(os.path.dirname(p) for p in glob.glob(os.path.join(root, '*', 'episodes.jsonl')))
        if not found:
            sys.exit(f'--phase {root}: no run folder (with episodes.jsonl) found')
        runs += found
    runs += [a for a in args if not a.startswith('--')]
    by_cell = collections.defaultdict(lambda: [0, 0])
    total = over = 0
    ratio = (float('inf'), '')
    missing = []
    for run in runs:
        n = o = 0
        for line in open(os.path.join(run, 'episodes.jsonl')):
            ep = json.loads(line)
            evs = events_of(run, ep)
            if evs is None:
                missing.append(f"{os.path.basename(run)} {ep['task'][:40]}")
                continue
            for est, cost in made_at_estimate(evs):
                n += 1
                if cost > 0 and est / cost < ratio[0]:
                    ratio = (est / cost, f"{os.path.basename(run)} {ep['task'][:40]}")
                if cost > est + 1e-9:
                    o += 1
                    print(f"   above: {os.path.basename(run)} {ep['task'][:48]} cost {cost} > estimate {est}")
        by_cell[cell_of(run)][0] += n
        by_cell[cell_of(run)][1] += o
        total += n
        over += o
        print(f'{os.path.basename(run)}: calls made at F\'s estimate {n}, above it {o}')
    print('\nby cell:')
    for cell, (n, o) in sorted(by_cell.items()):
        print(f'   {cell}: {n} calls, {o} above')
    print(f'\nruns read: {len(runs)}; episodes without a trace: {len(missing)} {missing[:5] if missing else ""}')
    if total:
        print(f'smallest estimate / cost: {ratio[0]:.2f} ({ratio[1]})')
    ok = total > 0 and over == 0 and not missing
    print(f"F1 over every run given: {total} calls made at F's estimate; {over} cost more than it -> {'PASS' if ok else 'FAIL'}")
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
