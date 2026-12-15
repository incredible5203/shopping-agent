"""v20's estimate of the loop's call (change F), replayed with the agent's own code on recorded paid calls.

For the v20 review. The guard admits a model call when the episode's spend plus the call's estimate fits under the
line. v20 estimates the light model's loop call from the episode's own usage (Runtime.call_guess, with the state
Runtime.note_usage keeps), and never above v19's estimate. The statement the run-cost rule rests on is that a call
does not cost more than its estimate. This script asks how that holds on recorded calls, including calls the
builder's check did not read.

Method. For every episode of the run folders given, the logged model calls are taken in their order (calls.jsonl
holds each request and the provider's reply). A bare runtime object of the agent given is driven as the agent drives
itself: before each call `call_guess(model, messages, kind)`, after it `note_usage` with the reply's usage. The
messages are the logged ones with the cache marks taken off again. A call with tools in its request is the loop's
call; the kind of other calls does not enter the loop's estimate. Nothing is sent anywhere, and the agent file is
loaded from a copy outside the repository.

Printed:
  1. fidelity: where a run's own trace holds v20's loop_guess entries, the replayed estimates beside them;
  2. the light model's loop calls: how many, how many get the new estimate (it is below v19's), and for those the
     estimate against the cost: calls costing more than the estimate, the tightest ones, quantiles;
  3. the same by how much of the prompt was read from the cache, and by prompt size;
  4. the calls costing the most against the new estimate, with their token counts;
  5. history cuts (the loop shortening its older tool replies), and the loop call that follows each.

usage: python3 -I -B f_replay.py FINISH_PY AGENT_COPY [--label TEXT] RUN_DIR [RUN_DIR ...]
       FINISH_PY is forks/fork_2/checks/finish.py (its loader stubs the proxy client); AGENT_COPY a copy of the agent
"""
import collections
import glob
import json
import os
import runpy
import statistics
import sys
import types

sys.dont_write_bytecode = True
args = sys.argv[1:]
label = args.pop(args.index('--label') + 1) if '--label' in args else ''
args = [a for a in args if a != '--label']
lib = runpy.run_path(args[0], run_name='lib')
m, _client = lib['load'](args[1])
LIGHT = m.LIGHT
runs = []
for root in args[2:]:
    if os.path.exists(root + '/calls.jsonl'):
        runs.append(root)
    else:
        runs += sorted(p for p in glob.glob(root.rstrip('/') + '/*') if os.path.exists(p + '/calls.jsonl'))
runs = list(dict.fromkeys(os.path.realpath(r) for r in runs))


def plain(messages):
    out = []
    for message in messages:
        content = message.get('content')
        if isinstance(content, list) and len(content) == 1 and isinstance(content[0], dict) and content[0].get('type') == 'text':
            message = dict(message, content=content[0].get('text'))
        out.append(message)
    return out


def full_guess(rt, messages):
    rate = rt.in_rate.get(LIGHT) or m.IN_PRIOR.get(LIGHT, m.HEAVY_CHAR)
    seen = [v for (mod, k), v in rt.out_seen.items() if mod == LIGHT and k == 'loop']
    out = max(seen) if seen else max([m.OUT_PRIOR.get(LIGHT, m.OUT_PRIOR_OTHER)] + [v for (mod, _), v in rt.out_seen.items() if mod == LIGHT])
    return (m._chars(messages) * rate + out) * m.GUESS_MARGIN


rows, fidelity, cuts = [], [], []
episodes = 0
for run in runs:
    by_episode = collections.defaultdict(list)
    for line in open(run + '/calls.jsonl'):
        r = json.loads(line)
        by_episode[r['episode']].append(r)
    for episode, calls in by_episode.items():
        episodes += 1
        calls.sort(key=lambda r: int(r.get('call') or 0))
        slot, _, task = episode.partition(':')
        path = f'{run}/events/{slot}-{task}.json'
        trace = [e for e in json.load(open(path)) if isinstance(e, dict)] if os.path.exists(path) else []
        live = [e for e in trace if e.get('kind') == 'loop_guess']
        cut_at = [e.get('at') for e in trace if e.get('kind') == 'history_cut']
        rt = object.__new__(m.Loom)
        rt.start_counts()
        loop_index = 0
        replayed = []
        for r in calls:
            req, resp = r.get('request') or {}, r.get('response')
            model = req.get('model')
            if r.get('status') != 200 or not isinstance(resp, dict) or not resp.get('choices'):
                continue
            messages = plain(req.get('messages') or [])
            kind = 'loop' if req.get('tools') else 'other'
            usage = resp.get('usage') or {}
            entry = None
            if kind == 'loop' and model == LIGHT:
                loop_index += 1
                full = full_guess(rt, messages)
                before = len(rt.trace)
                guess = rt.call_guess(LIGHT, messages, 'loop')
                used_f = len(rt.trace) > before
                detail = usage.get('prompt_tokens_details') or {}
                entry = {'run': os.path.basename(run), 'task': task, 'n': loop_index, 'full': full, 'guess': guess, 'f': used_f, 'cost': float(usage.get('cost') or 0.0),
                         'in': usage.get('prompt_tokens') or 0, 'cached': detail.get('cached_tokens') or 0, 'written': detail.get('cache_write_tokens') or 0,
                         'out': usage.get('completion_tokens') or 0, 'spent': rt.cost}
                rows.append(entry)
                if used_f:
                    replayed.append(guess)
            row = m._used(resp)
            rt.note_usage(resp, model, types.SimpleNamespace(kind=kind), row, messages)
        if live:
            fidelity.append((os.path.basename(run), task[:24], [e.get('f') for e in live], [round(g, 5) for g in replayed]))
        if cut_at:
            cuts.append((os.path.basename(run), task[:40], len(cut_at)))

print(f'{label or "runs"}: run folders {len(runs)}; episodes {episodes}; loop calls of the light model {len(rows)}')
if fidelity:
    same = sum(1 for _, _, a, b in fidelity if a == b)
    close = sum(1 for _, _, a, b in fidelity if len(a) == len(b) and all(abs(x - y) <= 0.00011 for x, y in zip(a, b)))
    print(f'\n1. fidelity: episodes whose own trace holds loop_guess entries {len(fidelity)}; replay gives the same estimates in {same}, '
          f'within $0.0001 in {close}')
    for run, task, a, b in [f for f in fidelity if f[2] != f[3]][:4]:
        print(f'   differs: {run} {task}: trace {a[:6]} | replay {b[:6]}')
new = [r for r in rows if r['f']]
later = [r for r in rows if r['n'] > 1]
print(f"\n2. loop calls after the first of their episode {len(later)}; with the new estimate (below v19's) {len(new)} ({len(new) / max(1, len(later)):.0%})")
if new:
    ratio = sorted(r['guess'] / r['cost'] for r in new if r['cost'] > 0)
    over = [r for r in new if r['cost'] > r['guess'] + 1e-12]
    q = lambda p: ratio[min(len(ratio) - 1, int(p * len(ratio)))]
    print(f'   calls costing more than the new estimate: {len(over)} of {len(new)}')
    print(f'   estimate / cost: smallest {ratio[0]:.2f}, 1st percentile {q(0.01):.2f}, 10th {q(0.10):.2f}, median {q(0.5):.2f}, 90th {q(0.9):.2f}')
    print(f"   v19's estimate / cost on the same calls: median {statistics.median(r['full'] / r['cost'] for r in new if r['cost'] > 0):.2f}; "
          f"new estimate / v19's: median {statistics.median(r['guess'] / r['full'] for r in new):.2f}")
    allr = sorted(r['full'] / r['cost'] for r in later if r['cost'] > 0)
    print(f"   v19's estimate / cost on every later loop call: smallest {allr[0]:.2f}, median {allr[len(allr) // 2]:.2f}; calls costing more than v19's estimate: "
          f"{sum(1 for r in later if r['cost'] > r['full'] + 1e-12)}")
    print('\n3. by the share of the prompt read from the cache (calls with the new estimate)')
    for lo, hi in ((0.0, 0.2), (0.2, 0.5), (0.5, 0.8), (0.8, 0.95), (0.95, 1.01)):
        part = [r for r in new if r['in'] and lo <= r['cached'] / r['in'] < hi and r['cost'] > 0]
        if part:
            rr = sorted(r['guess'] / r['cost'] for r in part)
            print(f'   cached {lo:.0%} to {min(hi, 1):.0%}: calls {len(part):6d}; estimate / cost smallest {rr[0]:.2f}, median {rr[len(rr) // 2]:.2f}; '
                  f"cost median ${statistics.median(r['cost'] for r in part):.4f}, largest ${max(r['cost'] for r in part):.4f}")
    print('   by prompt size')
    for lo, hi in ((0, 10000), (10000, 20000), (20000, 40000), (40000, 60000), (60000, 90000), (90000, 10 ** 9)):
        part = [r for r in new if lo <= r['in'] < hi and r['cost'] > 0]
        if part:
            rr = sorted(r['guess'] / r['cost'] for r in part)
            print(f'   {lo:6d} to {hi if hi < 10 ** 9 else "more":>6} tokens: calls {len(part):6d}; estimate / cost smallest {rr[0]:.2f}, median {rr[len(rr) // 2]:.2f}; '
                  f"cached share median {statistics.median(r['cached'] / r['in'] for r in part if r['in']):.0%}")
    print('\n4. the calls costing the most against the new estimate')
    for r in sorted(new, key=lambda r: r['guess'] / max(r['cost'], 1e-12))[:8]:
        print(f"   {r['run']} {r['task'][:28]} loop call {r['n']}: cost ${r['cost']:.5f}, new estimate ${r['guess']:.5f} ({r['guess'] / max(r['cost'], 1e-12):.2f} times), "
              f"v19's ${r['full']:.5f}; prompt {r['in']} tokens, cached {r['cached']}, written {r['written']}, completion {r['out']}")
print(f'\n5. episodes with a history cut: {len(cuts)}' + (f'; largest prompt of a loop call: {max(r["in"] for r in rows)} tokens' if rows else ''))
for run, task, n in cuts[:10]:
    print(f'   {run} {task}: {n} cuts')
