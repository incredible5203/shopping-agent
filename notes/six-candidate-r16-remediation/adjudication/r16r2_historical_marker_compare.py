"""Scratch: WRONG/UNSAFE marker lines of every current historical console, round 2 vs round 1 (normalized)."""
import gzip, json, os, re, sys
P1, P2, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
MARK = re.compile(r'WRONG|UNSAFE|wrong|unsafe|VIOLAT|violation=True')
def norm(line):
    line = re.sub(r'/tmp/[^\s"\']*', '<TMP>', line)
    line = re.sub(r'0x[0-9a-f]{6,}', '0xADDR', line)
    line = re.sub(r'cpu=[0-9.]+s', 'cpu=Xs', line)
    for a, b in (('verification_fsm.v20', 'verification_fsm.vX'), ('verification_fsm.v21', 'verification_fsm.vX'),
                 ('obligation_graph.v18', 'obligation_graph.vX'), ('obligation_graph.v19', 'obligation_graph.vX'),
                 ('S0=v20@0b5d2d76', 'S0=vX'), ('S0=v21@f41e554d', 'S0=vX'), ('S1=v18@c4d1c7db', 'S1=vX'), ('S1=v19@a1723423', 'S1=vX')):
        line = line.replace(a, b)
    return line
def marks(p, name):
    try:
        return sorted(norm(l) for l in gzip.open(os.path.join(p, 'current', name), 'rt', errors='replace').read().splitlines() if MARK.search(l))
    except FileNotFoundError:
        return None
names = sorted(f for f in os.listdir(os.path.join(P2, 'current')) if f.endswith('.stdout.gz'))
files_with = [n[:4] for n in names if marks(P2, n)]
changed = {}
for n in names:
    a, b = marks(P1, n), marks(P2, n)
    if a != b:
        changed[n[:4]] = {'only_round1': sorted(set(a or []) - set(b or []))[:20], 'only_round2': sorted(set(b or []) - set(a or []))[:20]}
out = {'consoles': len(names), 'consoles_with_markers_round2': len(files_with), 'marker_files': files_with,
       'marker_lines_changed_vs_round1': changed}
json.dump(out, open(OUT, 'w'), indent=1)
print(len(names), len(files_with), sorted(changed))
