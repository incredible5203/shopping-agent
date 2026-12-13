import json, gzip, glob, os, sys
sys.dont_write_bytecode = True
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw', 52: '/work/_tensor/oro/harvest/race52-2026-12-13/raw2'}
TRAIN52 = '06b1d546-b2a6-7e6d-8000-5092ead76fef'
SASU52 = '06b18422-cab0-7988-8000-c61201e76116'
def race_dir(r):
    return glob.glob(RAWS[r] + '/race/*')[0]
def agents(r):
    return sorted(os.path.basename(p) for p in glob.glob(race_dir(r) + '/*') if os.path.isdir(p))
def items(r, agent):
    p = json.load(gzip.open(f'{race_dir(r)}/{agent}/problems.json.gz'))
    b = p.get('body', p)
    out = []
    for g in b['generated_results']:
        for it in g['items']['items']:
            out.append(it)
    return out
def fb(r, eid):
    f = f'{RAWS[r]}/feedback/{eid[:2]}/{eid}.json.gz'
    if not os.path.exists(f):
        return None
    d = json.load(gzip.open(f))
    return d.get('body', d)
def sj(x, n=300):
    s = json.dumps(x, ensure_ascii=False) if not isinstance(x, str) else x
    return s if len(s) <= n else s[:n] + '...'
