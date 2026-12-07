"""Scratch (R17): normalized control-vs-current unified diffs of every replay console (stdout+stderr) in a test run.
usage: replaydiff17.py RUN_DIR OUT.txt"""
import difflib, gzip, json, os, re, sys
P, OUT = sys.argv[1], sys.argv[2]
def read(path):
    for p in (path + '.gz', path):
        if os.path.exists(p):
            return (gzip.open if p.endswith('.gz') else open)(p, 'rt', errors='replace').read()
    return ''
def norm(t):
    t = re.sub(r'/tmp/[^\s"\']*', '<TMP>', t)
    return re.sub(r'0x[0-9a-f]{6,}', '0xADDR', t)
c = json.load(open(os.path.join(P, 'comparison.json')))
changed = c.get('replay_console', {}).get('changed', [])
names = sorted({re.sub(r'\.(stdout|stderr)(\.gz)?$', '', f) for f in os.listdir(os.path.join(P, 'current')) if re.search(r'\.(stdout|stderr)(\.gz)?$', f) and not f.startswith('shard')})
with open(OUT, 'w') as out:
    for n in names:
        for kind in ('stdout', 'stderr'):
            a = norm(read(os.path.join(P, 'control', f'{n}.{kind}'))).splitlines()
            b = norm(read(os.path.join(P, 'current', f'{n}.{kind}'))).splitlines()
            d = [l for l in difflib.unified_diff(a, b, lineterm='', n=0) if l[:1] in '+-' and not l.startswith(('---', '+++'))]
            out.write(f'#### {n} {kind} ({len(d)} diff lines){" [replay_console.changed]" if n in changed else ""}\n')
            for l in d[:600]:
                out.write(l[:500] + '\n')
print(len(names), 'cases;', len(changed), 'console-changed keys')
