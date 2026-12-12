"""t-7ba534058f run 0 with the request's probable colour need added ('green': every run's first search), limits 39-42."""
import sys
sys.dont_write_bytecode = True
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myh
import cases as C
for needs in (['style: moccasin'], ['style: moccasin', 'color: green']):
    C.NEEDS['t-7ba534058f'] = {"Women's Flats and Heels": needs}
    for lim in (39, 40, 42):
        r = C.run_case('sasu_v8', 't-7ba534058f', '5DZ', lim)
        print(needs, 'limit', lim, 'left', r['left'], 'stuck', r['stuck'], '->', [(a[1], a[2]) for a in r['attempts']][:1])
