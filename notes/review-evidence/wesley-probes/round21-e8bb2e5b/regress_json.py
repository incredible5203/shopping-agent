"""Outcome changes in the JSON-line outputs between the round-20 outputs (v19) and the round-21 reruns (e8bb2e5b).
Round 19: rows are also keyed by source and answer_kind; before, money rows that shared an answer text collapsed into one."""
import json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
# Old: the round-20 outputs (v19/v17), i.e. round20-497a90f0/<family>/ and round20-497a90f0/rerun-round19/<family>/.
# New: the round-21 reruns of the same scripts on the e8bb2e5b files, rerun-round20/<family>/ beside this file.
# Optional arguments OLD_ROOT NEW_ROOT, each holding <family>/*.out, replace both.
OLD = [pathlib.Path(sys.argv[1])] if len(sys.argv) > 2 else [HERE.parent / 'round20-497a90f0', HERE.parent / 'round20-497a90f0' / 'rerun-round19']
NEW = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / 'rerun-round20'
def old_file(fam, name):
    return next((r / fam / name for r in OLD if (r / fam / name).exists()), None)
KEYS = ('shape', 'engine', 'case', 'group', 'candidate', 'text', 'label', 'typed', 'target', 'reply', 'inclusive', 'corpus', 'listed_word', 'first', 'mode', 'run', 'answer', 'family',
        'source', 'answer_kind', 'phrase', 'world', 'later', 'variant', 'facts')  # round 19: source/answer_kind added (money rows shared a key)
DUP = set()
def rows(p):
    out = {}
    for l in p.read_text(errors='replace').splitlines():
        if not l.startswith('{'): continue
        try: r = json.loads(l)
        except Exception: continue
        key = json.dumps({k: r[k] for k in r if k in KEYS}, sort_keys=True)
        val = r.get('purchases', r.get('bought', r.get('listed', r.get('first_result'))))
        if 'unlisted' in r: val = (r['listed'], r['unlisted'])
        if 'second_result' in r: val = (r['first_result'], r['second_result'])
        if key in out: DUP.add(str(p))
        out.setdefault(key, json.dumps(val, sort_keys=True))
    return out
for fam in ('single', 'multi', 'mixed'):
    for b in sorted((NEW / fam).glob('*.out')):
        a = old_file(fam, b.name)
        if a is None: continue
        ra, rb = rows(a), rows(b)
        if not ra: continue
        ch = [(k, ra[k], rb[k]) for k in rb if k in ra and ra[k] != rb[k]]
        if ch:
            print(f'{fam}/{b.stem}: {len(ch)} changed of {len(rb)}')
            for k, x, y in ch: d = json.loads(k); print('    ', d.get('case') or d.get('text') or d.get('reply') or d.get('first') or d, '|', d.get('engine') or d.get('candidate') or d.get('target') or '', d.get('mode') or d.get('run') or d.get('label') or '', '|', x, '->', y)

if DUP: print('WARNING: duplicate row keys (first row kept) in', sorted(str(pathlib.Path(p).relative_to(HERE.parent)) for p in DUP))
