import sys, re, collections
sys.path.insert(0,'.')
import hs_common as H
RX = re.compile(r"^  (G\d\d) (S[01]) (.*?)\s+(PASS|WRONG-BUY|WRONG-DECLINE|STOP)\s+(\S.*?)\s+compile=(\S+) steps=(\d+) msgs=(\d+) infer=(\d+)")
def rows(side, inv):
    return [RX.match(l).groups() for l in H.console(side, inv) if RX.match(l)]
if __name__ == '__main__':
    inv = int(sys.argv[1])
    R = {s: rows(s, inv) for s in ('control', 'current')}
    E = {s: H.episodes(s, inv) for s in ('control', 'current')}
    for s in R: print(s, len(R[s]), len(E[s]), collections.Counter(r[3] for r in R[s]))
    bad = sum((e.get('world') or {}).get('outcome', '').strip() != r[4].strip() for s in R for r, e in zip(R[s], E[s]))
    print('misaligned', bad)
    req = {e['index']: e['category'] for e in H.records()[inv]['comparison']['episodes'] if e.get('adjudication_required')}
    for i, (ra, rb) in enumerate(zip(R['control'], R['current'])):
        if i in req:
            print(i, req[i][:10], ra[0], ra[1], ra[2][:40], '|', ra[3], ra[4], 'st', ra[6], '->', rb[3], rb[4], 'st', rb[6], rb[5][:30] if rb[5] != 'ok' else '')
