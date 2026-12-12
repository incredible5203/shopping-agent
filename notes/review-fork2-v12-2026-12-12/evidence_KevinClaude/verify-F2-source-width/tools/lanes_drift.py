"""Does reading lanes after the run (source_width.py:74) differ from the lanes at planning time in its 10 cases?"""
import runpy, sys
from pathlib import Path
SW = runpy.run_path(str(Path(sys.argv[2]) / 'source_width.py'), run_name='lib')
lib = runpy.run_path(str(Path(sys.argv[2]) / 'finish.py'), run_name='lib')
m, client = lib['load'](sys.argv[1])
orig_set = m.Loom.set_lanes
seen = []
def set_lanes(self, lanes):
    seen.append({n: list(v) for n, v in lanes.items()})
    return orig_set(self, lanes)
m.Loom.set_lanes = set_lanes
for shopper in ('open', 'pacing first'):
    for count, messages in ((1, 3), (2, 2), (3, 3), (4, 3), (4, 4)):
        seen.clear()
        sent, lanes, error = SW['run'](lib, m, client, count, messages, shopper)
        start = seen[0] if seen else {}
        same = sorted(map(tuple, start.values())) == sorted(map(tuple, lanes.values()))
        print(shopper, count, messages, 'lanes unchanged' if same else f'CHANGED {start} -> {lanes}')
