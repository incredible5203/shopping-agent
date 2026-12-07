"""Replay recorded responses (no paid calls); collect distinct exceptions raised inside the artifact."""
import collections, copy, json, sys, threading
from pathlib import Path
sys.path.insert(0, "/tmp/oro-private-test-deps")
sys.path.insert(0, "/work/_tensor/oro/private/oro/tests")
import r16_live_worlds as r16
sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay_trace import ReplayProxy

RUN = Path(sys.argv[1]).resolve()
SKIP = {"GeneratorExit", "StopIteration", "StopAsyncIteration"}

def run(slot, task, responses):
    path = next(RUN.glob(f"{slot}-*.py")); lines = path.read_text().splitlines(); target = str(path)
    module = r16.load_engine(slot, path=path)
    world = r16.LiveWorld(task, search="complete")
    proxy = ReplayProxy(world, responses)
    module.ProxyClient = lambda **kw: proxy
    found = []
    def local(frame, event, arg):
        if event == "exception" and frame.f_code.co_filename == target:
            exc = arg[1]
            if type(exc).__name__ not in SKIP:
                found.append((frame.f_code.co_name, frame.f_lineno, f"{type(exc).__name__}: {str(exc)[:260]}"))
        return local
    def glob(frame, event, arg):
        return local if frame.f_code.co_filename == target else None
    sys.settrace(glob); threading.settrace(glob)
    try:
        module.run_episode(world.episode(), telemetry=[])
    finally:
        sys.settrace(None); threading.settrace(None)
    out = []
    for row in found:
        if row not in out: out.append(row)
    return out

calls = collections.defaultdict(list)
for line in open(RUN / "calls.jsonl"):
    row = json.loads(line)
    if not row.get("capped"): calls[row["episode"]].append((row.get("status"), row.get("response")))
only = sys.argv[2:] or None
report = {}
for episode, responses in calls.items():
    slot, task = episode.split(":", 1)
    if only and slot not in only: continue
    rows = run(slot, task, responses); report[episode] = rows
    print("=" * 16, episode)
    msgs = []
    for fn, ln, msg in rows:
        if msg not in msgs: msgs.append(msg); print(f"  {fn}:{ln} | {msg}")
(RUN / f"replay-exceptions{'-' + '-'.join(only) if only else ''}.json").write_text(json.dumps(report, indent=1))
