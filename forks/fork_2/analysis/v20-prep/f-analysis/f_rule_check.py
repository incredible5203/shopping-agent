"""F's rule as the trial arm computes it, checked on every recorded loop call (pre-registration support for F).

The agent cannot know token prices, so F prices the next loop call of the light model from the episode's own usage:

    F = min(v19's estimate, 2 x 1.25 x (P_prev + max(0, in_next - in_prev) x r_max + O_max))

where P_prev is the prompt cost of the previous light loop call (what it paid for its cached prefix and its new
part), r_max the highest prompt cost per prompt token among the episode's light calls so far, and O_max the highest
completion cost of its light loop calls. Re-reading a prefix costs at most what the previous call paid for it unless
the cache is lost; r_max prices the new part at the dearest rate seen. It is therefore at least the plan's
cache-aware estimate (previous prompt at the read price, new part at the write price).

Offline, prompt and completion costs are split with the prices fitted by loop_estimate.py (the agent reads the split
from the provider's cost details); in_next is the call's real prompt size (the agent scales it from characters).

It prints how many recorded calls cost more than F (must be 0 for F to be safe on the record), the ratio of F to the
cost, and, at the starved moments, how many loop calls F would let through, simulated call by call with the cost of
the last paid loop call.

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v20-prep/f-analysis/f_rule_check.py RUN_DIR [RUN_DIR ...]
"""
import os
import statistics
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import loop_estimate as LE  # noqa: E402

LINE = 0.04886


def main():
    data = list(LE.episodes(sys.argv[1:]))
    loop_rows = [r for _, _, rows in data for r in rows if r.get('call') == 'loop' and r.get('model') == LE.LIGHT]
    p_new, p_read, p_write, p_out = LE.fit(loop_rows)
    ratios, over, judged = [], [], 0
    for path, evs, rows in data:
        rows = sorted(rows, key=lambda r: r.get('at', 0))
        r_max, o_max, prev = 0.0, 0.0, None
        for r in rows:
            if r.get('model') != LE.LIGHT:
                continue
            done = p_out * (r['out'] + (r.get('thought') or 0))
            prompt = max(0.0, r['usd'] - done)
            if r.get('call') == 'loop' and prev is not None and r_max > 0 and o_max > 0 and r['usd'] > 0:
                f = 2 * 1.25 * (prev[1] + max(0, r['in'] - prev[0]) * r_max + o_max)
                judged += 1
                ratios.append(f / r['usd'])
                if r['usd'] > f:
                    over.append((r['usd'] - f, os.path.relpath(path), r['usd'], f))
            if r['in'] > 0:
                r_max = max(r_max, prompt / r['in'])
            if r.get('call') == 'loop':
                o_max = max(o_max, done)
                prev = (r['in'], prompt)
    print(f'light loop calls judged: {judged}')
    print(f'  F / actual cost: median {statistics.median(ratios):.2f}, p10 {LE.q(ratios, .1):.2f}, p90 {LE.q(ratios, .9):.2f}, smallest {min(ratios):.2f}')
    print(f'  calls costing more than F: {len(over)} of {judged}')
    for row in sorted(over, reverse=True)[:5]:
        print('   ', row)
    print('\nstarved moments: loop calls F would let through, call by call (each costing what the last paid loop call cost)')
    for path, evs, rows in data:
        kinds = [e.get('kind') for e in evs]
        if 'starved' not in kinds:
            continue
        spent = evs[kinds.index('starved')].get('cost', 0)
        loops = sorted([r for r in rows if r.get('call') == 'loop' and r.get('model') == LE.LIGHT], key=lambda r: r.get('at', 0))
        light = sorted([r for r in rows if r.get('model') == LE.LIGHT], key=lambda r: r.get('at', 0))
        if len(loops) < 2:
            continue
        r_max = max(max(0.0, r['usd'] - p_out * (r['out'] + (r.get('thought') or 0))) / r['in'] for r in light if r['in'] > 0)
        o_max = max(p_out * (r['out'] + (r.get('thought') or 0)) for r in loops)
        growth = statistics.median([b['in'] - a['in'] for a, b in zip(loops, loops[1:])])
        last = loops[-1]
        prompt = max(0.0, last['usd'] - p_out * (last['out'] + (last.get('thought') or 0)))
        n = 0
        while True:
            f = 2 * 1.25 * (prompt + max(0, growth) * r_max + o_max)
            if spent + f > LINE:
                break
            spent += last['usd']
            prompt += max(0, growth) * p_read
            n += 1
        print(f'  {os.path.relpath(path)[-70:]}: {n} more loop calls under F (v19: 0)')


if __name__ == '__main__':
    main()
