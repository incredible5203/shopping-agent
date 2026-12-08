"""REAL-3: for the normalized first real compile answer (normalized_replay.py transforms), list the first few
`return False` / raised exceptions inside the artifact before the episode stops, with source line text, to name the
next blocker behind each proposed normalization. No paid call. Usage: next_blocker.py SLOT=path EPISODE"""
import copy, json, os, sys, threading
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import normalized_replay as NR   # noqa: E402  (imports run nothing when argv[1] is a single slot? guard below)
slot, path = sys.argv[1].split('=', 1); episode = sys.argv[2]
run = next(r for r in ('run1', 'run2', 'run3') if any(json.loads(l)['episode'] == episode for l in open(NR.REC / r / 'calls.jsonl')))
row = next(json.loads(l) for l in open(NR.REC / run / 'calls.jsonl') if json.loads(l)['episode'] == episode)
body = copy.deepcopy(row['response']); content = json.loads(body['choices'][0]['message']['content']); NR.T[slot](content)
body['choices'][0]['message']['content'] = json.dumps(content)
module = NR.r16.load_engine(slot, path=Path(path)); world = NR.r16.LiveWorld(episode.split(':', 1)[1], search='complete')
proxy = NR.ReplayProxy(world, [(row.get('status'), body)]); module.ProxyClient = lambda **kw: proxy
lines = Path(path).read_text().splitlines(); target = str(Path(path)); found = []
def local(frame, event, arg):
    if frame.f_code.co_filename != target: return local
    if len(proxy.requests) > 1: return None
    if event == 'return' and arg is False: found.append(('return False', frame.f_code.co_name, frame.f_lineno, lines[frame.f_lineno - 1].strip()[:200]))
    elif event == 'exception': found.append(('raise', frame.f_code.co_name, frame.f_lineno, f'{type(arg[1]).__name__}: {str(arg[1])[:200]}'))
    return local
def glob(frame, event, arg): return local if frame.f_code.co_filename == target else None
sys.settrace(glob); threading.settrace(glob)
try: module.run_episode(world.episode(), telemetry=[])
finally: sys.settrace(None); threading.settrace(None)
seen = []
for f in found:
    if f not in seen: seen.append(f)
print(episode, slot)
for f in seen[:8]: print('  ', f)
