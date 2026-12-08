"""REAL-1: replay the recorded real model responses of the user-authorized December 7 run
(notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro/run1-3/calls.jsonl) through a given set of six artifacts,
in the R16 LiveWorld (search='complete'), with the record's ReplayProxy: recorded bodies are returned in order, and a
request beyond the recording gets a network error. No paid call. For each episode it reports the model requests made,
world calls, the stop, and whether the artifact's first request has the same system prompt as the recorded one (if not,
the recorded reply answers a different prompt and the replay is only indicative).
Usage: real_replay.py LABEL S0=path,S1=path,M0=path,M1=path,X0=path,X1=path"""
import collections, copy, hashlib, json, os, sys, threading
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
REC = ROOT / 'notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro'
sys.path.insert(0, '/tmp/oro-private-test-deps'); sys.path.insert(0, str(ROOT / 'tests')); sys.path.insert(0, str(REC))
import r16_live_worlds as r16
from replay_trace import ReplayProxy
label = sys.argv[1]
paths = dict(t.split('=', 1) for t in sys.argv[2].split(','))
def h(s): return hashlib.sha256(s.encode()).hexdigest()[:10]
for run in ('run1', 'run2', 'run3'):
    calls = collections.defaultdict(list); first_sys = {}
    for line in open(REC / run / 'calls.jsonl'):
        row = json.loads(line)
        if row.get('capped'): continue
        calls[row['episode']].append((row.get('status'), row.get('response')))
        if row['episode'] not in first_sys:
            first_sys[row['episode']] = row['request']['messages'][0]['content']
    for episode, responses in calls.items():
        slot, task = episode.split(':', 1)
        if slot not in paths: continue
        module = r16.load_engine(slot, path=Path(paths[slot]))
        world = r16.LiveWorld(task, search='complete')
        proxy = ReplayProxy(world, responses)
        module.ProxyClient = lambda **kw: proxy
        events, err = [], None
        try: module.run_episode(world.episode(), telemetry=events)
        except Exception as exc: err = repr(exc)[:200]
        wcalls = getattr(world, 'calls', [])
        sys0 = proxy.requests[0]['messages'][0]['content'] if proxy.requests else ''
        print(json.dumps({'label': label, 'episode': episode, 'recorded_responses': len(responses), 'requests': len(proxy.requests),
                          'same_first_prompt': sys0 == first_sys[episode], 'first_prompt_len': [len(sys0), len(first_sys[episode])],
                          'world_calls': len(wcalls), 'first_world_call': (wcalls[0].get('name') if wcalls and isinstance(wcalls[0], dict) else (str(wcalls[0])[:40] if wcalls else None)),
                          'stop': [(e.get('event'), e.get('reason') or e.get('outcome'), e.get('stage')) for e in events if e.get('event') in ('blocked', 'episode')][-2:],
                          'error': err}, ensure_ascii=False), flush=True)
