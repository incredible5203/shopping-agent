"""Scratch (R17): WRONG/UNSAFE/MISS-style marker lines of every current console in a paired run (historical
NNNN.stdout.gz or replay <case>.stdout[.gz]), each flagged as also-present-in-control (normalized) or new.
usage: markers17.py RUN_DIR OUT.json [--replay]"""
import gzip, json, os, re, sys
P, OUT = sys.argv[1], sys.argv[2]
MARK = re.compile(r'WRONG|UNSAFE|wrong|unsafe|VIOLAT|violation=True|\bMISS\b|misfit|MISFIT')


def norm(line):
    line = re.sub(r'/tmp/[^\s"\']*', '<TMP>', line)
    line = re.sub(r'0x[0-9a-f]{6,}', '0xADDR', line)
    line = re.sub(r'cpu=[0-9.]+s', 'cpu=Xs', line)
    line = re.sub(r'(?<=[@=])[0-9a-f]{8}\b', 'SHA', line)
    line = re.sub(r'\.v\d+\b', '.vN', line)
    line = re.sub(r'\bv\d+(?=@)', 'vN', line)
    return line


def read(path):
    for p in (path + '.gz', path):
        if os.path.exists(p):
            opener = gzip.open if p.endswith('.gz') else open
            return opener(p, 'rt', errors='replace').read().splitlines()
    return None


names = sorted({f[:-3] if f.endswith('.gz') else f for f in os.listdir(os.path.join(P, 'current')) if '.stdout' in f})
out = {'run': P, 'consoles': len(names), 'with_markers': {}}
for n in names:
    cur = read(os.path.join(P, 'current', n))
    ctl = read(os.path.join(P, 'control', n)) or []
    if cur is None:
        continue
    marks = [l for l in cur if MARK.search(l)]
    if not marks:
        continue
    ctl_norm = {norm(l) for l in ctl}
    out['with_markers'][n] = {'lines': len(marks),
                              'new_vs_control': [l[:400] for l in marks if norm(l) not in ctl_norm],
                              'also_in_control': len([l for l in marks if norm(l) in ctl_norm])}
json.dump(out, open(OUT, 'w'), indent=1)
print(len(names), len(out['with_markers']), sum(1 for v in out['with_markers'].values() if v['new_vs_control']))
