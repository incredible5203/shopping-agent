"""Side check (outside F1): in races 49-51, do any runs send the cart tool a non-listing id (a shelf label), as the
offline harness showed probe_shelf doing when no browse tool exists?"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import glob, gzip, json, re, collections
import engine51 as E
PID = re.compile(r'p-[0-9a-f]{12}')
for r, h in ((49, 'race49-2026-12-10'), (50, 'race50-2026-12-11'), (51, 'race51-2026-12-12')):
    n, bad, ex = 0, 0, []
    for f in glob.glob(f'/work/_tensor/oro/harvest/{h}/raw/feedback/**/*.json.gz', recursive=True):
        b = json.load(gzip.open(f)).get('body') or {}
        for c in E.calls_of(b):
            if c['role'] == 'cart':
                n += 1
                if not PID.search(json.dumps(c['args'])):
                    bad += 1
                    ex.append(json.dumps(c['args'])[:120])
    print(r, 'cart calls', n, 'without a listing id', bad, ex[:5])
