# Survey per-world observation formats: which keys appear in product rows.
import json, gzip, os, sys, collections, glob
ROOT = '/work/_tensor/oro/harvest'
RACES = {49: 'race49-2026-12-10', 50: 'race50-2026-12-11', 51: 'race51-2026-12-12'}

def episodes(race):
    base = os.path.join(ROOT, RACES[race], 'raw', 'feedback')
    for p in glob.glob(os.path.join(base, '*', '*.json.gz')):
        yield p

def main():
    race = int(sys.argv[1])
    seen = {}
    for p in episodes(race):
        d = json.load(gzip.open(p))
        b = d.get('body', d)
        fam = b.get('family')
        if fam in seen:
            continue
        seen[fam] = p
        it = b.get('interaction') or []
        print('=== race', race, 'world', fam, p)
        shown = 0
        for st in it:
            for c in st.get('calls') or []:
                obs = c.get('observation')
                s = json.dumps(obs)
                print('  tool', c.get('tool_name'), 'args', json.dumps(c.get('args'))[:150])
                print('    obs', s[:700])
                shown += 1
                if shown >= 6:
                    break
            if shown >= 6:
                break
main()
