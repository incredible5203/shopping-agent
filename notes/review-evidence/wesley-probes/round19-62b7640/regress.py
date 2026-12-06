"""List outcome changes between the round-18 outputs (v15) and the round-19 reruns (v18/v16) (same scripts)."""
import re, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
# Old: the round-18 outputs (v15/v13), i.e. round18-4ff492d/<family>/ and round18-4ff492d/rerun-round17/<family>/.
# New: the round-19 reruns of the same scripts on v18/v16, rerun-round18/<family>/ beside this file.
# Optional arguments OLD_ROOT NEW_ROOT, each holding <family>/*.out, replace both.
OLD = [pathlib.Path(sys.argv[1])] if len(sys.argv) > 2 else [HERE.parent / 'round18-4ff492d', HERE.parent / 'round18-4ff492d' / 'rerun-round17']
NEW = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / 'rerun-round18'
def old_file(fam, name):
    return next((r / fam / name for r in OLD if (r / fam / name).exists()), None)
def outcome(v):
    m = re.search(r"(BUY [\w/]+|UNFINISHED|DECLINE|fin=(True|False) buys=\[[^\]]*\]?|bought=\S+|-> (CORRECT|WRONG|OK|OVER-BLOCK|MISSED-CONDITION|no-finish)[^|]*)", v)
    return m.group(0) if m else None
def parse(path):
    d = {}
    for line in path.read_text(errors='replace').splitlines():
        s = line.strip()
        if not s or s.startswith(('msg', 'messages', 'asks', 'questions', 'seq', 'S0:', 'S1:', 'search{')):
            continue
        if ' | ' in s and s.startswith('['):
            k, v = s.split(' | ', 1)
        elif ' -> ' in s:
            k, v = s.split(' -> ', 1)
        else:
            continue
        k = re.sub(r'\s+', ' ', k)
        o = outcome(v)
        if o and k not in d:
            d[k] = re.sub(r'\s+', ' ', o)
    return d
for fam in ('single', 'multi', 'mixed'):
    for new in sorted((NEW / fam).glob('*.out')):
        name = new.stem
        old = old_file(fam, f'{name}.out')
        if old is None:
            print(f'## {fam}/{name}: no round-18 output'); continue
        o, n = parse(old), parse(new)
        ch = [(k, o[k], n[k]) for k in n if k in o and o[k] != n[k]]
        if ch:
            print(f'## {fam}/{name}: {len(ch)} changed')
            for k, a, b in ch:
                print(f'   {k[:95]}\n      R18 {a[:90]}\n      R19 {b[:90]}')
