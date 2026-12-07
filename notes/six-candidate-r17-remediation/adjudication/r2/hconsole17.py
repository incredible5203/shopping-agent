"""Scratch: unified diffs of control vs current raw stdout/stderr for every selected historical invocation."""
import difflib, gzip, json, re, sys
P, OUT = sys.argv[1], sys.argv[2]
c = json.load(open(P + '/comparison.json'))
ADDR = re.compile(r'0x[0-9a-f]{6,}')
TMP = re.compile(r'/tmp/[^\s"\']*')
def lines(side, idx, kind):
    try:
        raw = gzip.open(f'{P}/{side}/{idx:04d}.{kind}.gz', 'rt', errors='replace').read()
    except FileNotFoundError:
        return []
    return [TMP.sub('<TMP>', ADDR.sub('0xADDR', l)) for l in raw.splitlines()]
with open(OUT, 'w') as out:
    for rec in c['records']:
        if not (rec['adjudication_required'] or rec['console_changed']):
            continue
        i = rec['index']
        for kind in ('stdout', 'stderr'):
            a, b = lines('control', i, kind), lines('current', i, kind)
            d = [l for l in difflib.unified_diff(a, b, lineterm='', n=0) if not l.startswith(('---', '+++', '@@'))]
            out.write(f'#### {i} {kind} {rec["category"]} {rec["script"]} {" ".join(rec["arguments"])} ({len(d)} diff lines; {len(a)}/{len(b)} lines)\n')
            for l in d[:400]:
                out.write(l[:400] + '\n')
