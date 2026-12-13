"""Sample search/detail observations per tool (to design the price extractor). Usage: python3 -I -B race_sample2.py CACHE TOOL..."""
import sys; sys.dont_write_bytecode = True
import pickle, json
d = pickle.load(open(sys.argv[1], 'rb'))
want = set(sys.argv[2:]); seen = {}
for r in d['runs']:
    for e in r.get('ev') or []:
        if e[1] in want and seen.get(e[1], 0) < 1 and e[3]:
            seen[e[1]] = 1
            print(e[1], '| args', json.dumps(e[2])[:200], '| obs', json.dumps(e[3])[:900]); print()
    if len(seen) == len(want):
        break
