"""Where my estimate replay (notes/review-fork2-v20-wesley-2026-12-15/scripts/f_replay.py) and a run's own trace differ:
the trace's `loop_guess` entries against the replayed ones, episode by episode, with the reason.

The trace records an estimate whenever the agent computed one below v19's, also for a call the guard then refused or a
call that failed; those calls are not in calls.jsonl, so the replay cannot hold them. This prints, for every episode
whose lists differ, both lengths, whether the replayed list equals the trace's with entries removed only where the
trace shows a refused or failed call, and the first value that differs otherwise.

usage: python3 -I -B f_fidelity.py FINISH_PY AGENT_COPY RUN_DIR [RUN_DIR ...]
"""
import collections
import json
import os
import runpy
import sys
import types

sys.dont_write_bytecode = True
finish_py, agent = sys.argv[1], os.path.realpath(sys.argv[2])
m, _ = runpy.run_path(finish_py, run_name='lib')['load'](agent)
LIGHT = m.LIGHT


def plain(messages):
    out = []
    for msg in messages:
        msg = dict(msg)
        if isinstance(msg.get('content'), list):
            msg['content'] = [{k: v for k, v in part.items() if k != 'cache_control'} if isinstance(part, dict) else part for part in msg['content']]
            if len(msg['content']) == 1 and isinstance(msg['content'][0], dict) and msg['content'][0].get('type') == 'text':
                msg['content'] = msg['content'][0].get('text')
        out.append(msg)
    return out


totals = collections.Counter()
for run in sys.argv[3:]:
    by_episode = collections.defaultdict(list)
    for line in open(run + '/calls.jsonl'):
        r = json.loads(line)
        by_episode[r['episode']].append(r)
    for episode, calls in by_episode.items():
        calls.sort(key=lambda r: int(r.get('call') or 0))
        slot, _, task = episode.partition(':')
        path = f'{run}/events/{slot}-{task}.json'
        trace = [e for e in json.load(open(path)) if isinstance(e, dict)] if os.path.exists(path) else []
        live = [e.get('f') for e in trace if e.get('kind') == 'loop_guess']
        if not live:
            continue
        rt = object.__new__(m.Loom)
        rt.start_counts()
        replayed = []
        for r in calls:
            req, resp = r.get('request') or {}, r.get('response')
            model = req.get('model')
            if r.get('status') != 200 or not isinstance(resp, dict) or not resp.get('choices'):
                continue
            messages = plain(req.get('messages') or [])
            kind = 'loop' if req.get('tools') else 'other'
            if kind == 'loop' and model == LIGHT:
                before = len(rt.trace)
                guess = rt.call_guess(LIGHT, messages, 'loop')
                if len(rt.trace) > before:
                    replayed.append(round(guess, 5))
            rt.note_usage(resp, model, types.SimpleNamespace(kind=kind), m._used(resp), messages)
        totals['episodes with loop_guess entries'] += 1
        if live == replayed:
            totals['equal'] += 1
            continue
        refused = sum(1 for e in trace if e.get('kind') in ('refused', 'spend_refused', 'starved', 'guard_refused') or 'refus' in str(e.get('kind')))
        failed = sum(1 for r in calls if r.get('status') != 200)
        prefix = replayed == live[:len(replayed)]
        subseq = iter(live)
        inside = all(any(abs(x - y) < 1e-9 for y in subseq) for x in replayed)
        why = 'the replay is the trace minus its last entries' if prefix else 'the replay is the trace with some entries left out' if inside else 'VALUES DIFFER'
        totals[why] += 1
        print(f'{os.path.basename(run)} {task[:30]}: trace {len(live)}, replay {len(replayed)}; calls not answered {failed}; refusal entries {refused}: {why}')
        if why == 'VALUES DIFFER':
            k = next(i for i, (a, b) in enumerate(zip(live, replayed)) if a != b) if any(a != b for a, b in zip(live, replayed)) else min(len(live), len(replayed))
            print(f'      first difference at entry {k}: trace {live[k:k + 3]} replay {replayed[k:k + 3]}')
print(dict(totals))
