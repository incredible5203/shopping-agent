"""F (the v20 plan): how the spend guard's estimate of the loop's call compares with what the call costs, and what a
cache-aware estimate would risk. Offline; reads recorded run folders only.

**The guard as v19 has it** (`Runtime.call_guess`, `note_rates`): (characters of the prompt x the highest prompt cost per
character seen for the model + the highest completion cost seen for the model and kind) x 1.25. With prompt caching,
most of a loop call's prompt is read from the cache at a fraction of the price, so the highest rate seen (a call that
wrote the cache or found none) overstates every later call.

**What this script measures,** per loop call of the light model with an earlier loop call in its episode:
1. **The prices**, fitted by least squares on all recorded loop rows:
   usd = p_new x (in - cached - written) + p_read x cached + p_write x written + p_out x (out + thought).
2. **The actual cost** (`usd`).
3. **The guard's estimate, approximated in tokens:** in x the highest prompt cost per token seen earlier in the episode
   for the model (any kind) + the highest completion cost seen for its loop calls, x 1.25. It is an approximation:
   the guard counts characters, and the ratio of characters to tokens differs between kinds of call.
4. **A cache-aware estimate** (the form of f3-root-cause.md, section 7): what the previous loop call's prompt held at
   the cache-read price, what is new at the cache-write price, plus the highest completion cost of its loop calls,
   x 1.25.
5. **The risk of 4:** how often the actual cost exceeds it (a cache miss or a larger completion), and by how much.
   This is what touches AGENTS.md's statement that an episode ends above its line by no more than its last call's
   estimate.
6. **At the starved moments** (episodes with a `starved` entry): the room left, the guard's recorded estimate, and how
   many loop calls the cache-aware estimate would let through, plain and with a multiplier (x1.5, x2).
7. **The multiplier that covers every recorded call:** for x1, x1.25, x1.5 and x2, how many calls would still cost more.

Usage (repository root):
  python3 -I -B forks/fork_2/analysis/v20-prep/f-analysis/loop_estimate.py RUN_DIR [RUN_DIR ...]
"""
import glob
import json
import os
import statistics
import sys

sys.dont_write_bytecode = True
LIGHT = 'anthropic/claude-haiku-5.5'
MARGIN = 1.25


def episodes(dirs):
    for d in dirs:
        for path in sorted(glob.glob(os.path.join(d, 'events', '*.json'))):
            ev = json.load(open(path))
            evs = [e for e in (ev if isinstance(ev, list) else ev.get('events', [])) if isinstance(e, dict)]
            rows = next((e.get('model', []) for e in reversed(evs) if e.get('kind') == 'calls'), [])
            rows = [r for r in rows if all(k in r for k in ('in', 'cached', 'written', 'out', 'usd'))]
            yield path, evs, rows


def solve(a, b):
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        for r in range(n):
            if r != c and m[c][c]:
                f = m[r][c] / m[c][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return [m[i][n] / m[i][i] for i in range(n)]


def features(r):
    new = max(0, r['in'] - r['cached'] - r['written'])
    return [new, r['cached'], r['written'], r['out'] + (r.get('thought') or 0)]


def fit(rows):
    ata = [[0.0] * 4 for _ in range(4)]
    atb = [0.0] * 4
    for r in rows:
        x = features(r)
        for i in range(4):
            atb[i] += x[i] * r['usd']
            for j in range(4):
                ata[i][j] += x[i] * x[j]
    return solve(ata, atb)


def q(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, int(p * len(values)))] if values else float('nan')


def main():
    dirs = sys.argv[1:]
    data = list(episodes(dirs))
    loop_rows = [r for _, _, rows in data for r in rows if r.get('call') == 'loop' and r.get('model') == LIGHT]
    p_new, p_read, p_write, p_out = fit(loop_rows)
    resid = [r['usd'] - sum(a * b for a, b in zip([p_new, p_read, p_write, p_out], features(r))) for r in loop_rows]
    print(f'run folders {len(dirs)}; episodes {len(data)}; light-model loop rows {len(loop_rows)}')
    print(f'fitted prices per token: new {p_new:.3e}, cache read {p_read:.3e}, cache write {p_write:.3e}, completion {p_out:.3e}')
    print(f'fit residual: median |r| ${statistics.median(abs(x) for x in resid):.6f}, largest |r| ${max(abs(x) for x in resid):.6f}')

    ratios_now, ratios_tight, over, excess, rel = [], [], 0, [], []
    worst = []
    for path, evs, rows in data:
        rows = sorted(rows, key=lambda r: r.get('at', 0))
        best_rate, best_out, prev = 0.0, 0.0, None
        for r in rows:
            if r.get('model') != LIGHT:
                continue
            prompt = p_new * max(0, r['in'] - r['cached'] - r['written']) + p_read * r['cached'] + p_write * r['written']
            done = p_out * (r['out'] + (r.get('thought') or 0))
            if r.get('call') == 'loop' and prev is not None and best_rate > 0 and best_out > 0 and r['usd'] > 0:
                now = (r['in'] * best_rate + best_out) * MARGIN
                tight = (p_read * min(prev['in'], r['in']) + p_write * max(0, r['in'] - prev['in']) + best_out) * MARGIN
                ratios_now.append(now / r['usd'])
                ratios_tight.append(tight / r['usd'])
                if r['usd'] > tight:
                    over += 1
                    excess.append(r['usd'] - tight)
                    rel.append(r['usd'] / tight)
                    worst.append((r['usd'] - tight, os.path.relpath(path), r['in'], r['cached'], prev['in'], r['usd'], tight))
            if r['in'] > 0:
                best_rate = max(best_rate, prompt / r['in'])
            if r.get('call') == 'loop':
                best_out = max(best_out, done)
                prev = r
    n = len(ratios_now)
    print(f'\nloop calls judged (light model, with an earlier loop call in the episode): {n}')
    print(f'  guard estimate / actual cost (approximated): median {statistics.median(ratios_now):.1f}, p10 {q(ratios_now, .1):.1f}, p90 {q(ratios_now, .9):.1f}')
    print(f'  cache-aware estimate / actual cost: median {statistics.median(ratios_tight):.2f}, p10 {q(ratios_tight, .1):.2f}, p90 {q(ratios_tight, .9):.2f}')
    print(f'  calls costing more than the cache-aware estimate: {over} of {n} ({100 * over / n:.2f}%)')
    if excess:
        print(f'  by how much: median ${statistics.median(excess):.5f}, largest ${max(excess):.5f}; actual / estimate up to {max(rel):.2f}')
        for row in sorted(worst, reverse=True)[:5]:
            print(f'    excess ${row[0]:.5f}: {row[1]} | in {row[2]}, cached {row[3]}, previous loop in {row[4]} | actual ${row[5]:.5f}, estimate ${row[6]:.5f}')

    print('  multiplier on the cache-aware estimate: calls that would still cost more than it')
    for m in (1.0, 1.25, 1.5, 2.0):
        left = sum(1 for x in ratios_tight if x * m < 1.0)
        print(f'    x{m:<4}: {left} of {n} ({100 * left / n:.2f}%)')
    print('\nstarved moments (episodes with a `starved` entry):')
    for path, evs, rows in data:
        kinds = [e.get('kind') for e in evs]
        if 'starved' not in kinds:
            continue
        mark = evs[kinds.index('starved')]
        skips = [e for e in evs if e.get('kind') == 'spend_skip' and e.get('model') == LIGHT]
        guess = skips[-1].get('guess') if skips else None
        loops = sorted([r for r in rows if r.get('call') == 'loop' and r.get('model') == LIGHT], key=lambda r: r.get('at', 0))
        if len(loops) < 2 or guess is None:
            continue
        growth = statistics.median([b['in'] - a['in'] for a, b in zip(loops, loops[1:])])
        best_out = max(p_out * (r['out'] + (r.get('thought') or 0)) for r in loops)
        nxt = (p_read * loops[-1]['in'] + p_write * max(0, growth) + best_out) * MARGIN
        line = 0.04886
        room = line - mark.get('cost', 0)
        print(f'  {os.path.relpath(path)[-80:]}: spent ${mark.get("cost"):.4f}, room ${room:.4f}; guard estimate ${guess:.4f}; '
              f'last loop call ${loops[-1]["usd"]:.4f}; cache-aware estimate of the next ${nxt:.4f}; more loop calls that fit at x1, x1.5, x2: '
              f'{int(room // nxt)}, {int(room // (1.5 * nxt))}, {int(room // (2 * nxt))}')


if __name__ == '__main__':
    main()
