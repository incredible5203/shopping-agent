"""List tool names per world family in a race cache (built by evidence_v15/remaining-verify/scripts/build_cache.py).
Usage: python3 -I -B race_tools.py CACHE"""
import sys; sys.dont_write_bytecode = True
import pickle
d = pickle.load(open(sys.argv[1], 'rb'))
for f, c in d['tools'].items():
    print(f, sorted(c.items(), key=lambda x: -x[1]))
