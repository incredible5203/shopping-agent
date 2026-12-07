import gzip, json, sys
R = '/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-historical'
def rows(side, inv):
    out, other = [], []
    with gzip.open(f'{R}/{side}/{inv:04d}.stdout.gz', 'rt') as f:
        for l in f:
            l = l.strip()
            if not l:
                continue
            try:
                d = json.loads(l)
            except Exception:
                other.append(l); continue
            if 'r17_replay_script' in d or 'label' not in d:
                other.append(l[:200]); continue
            out.append(d)
    return out, other
if __name__ == '__main__':
    inv = int(sys.argv[1]); keys = sys.argv[2].split(',')
    for side in ('control', 'current'):
        rs, other = rows(side, inv)
        print('==', side, len(rs), 'rows; other lines', len(other))
        for d in rs:
            print({k: d.get(k) for k in keys})
