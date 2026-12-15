"""Change E's trial against its pre-registered bars (README.md): one line a race and mode, v19 against the E arm.

Usage (from this folder):  python3 -I -B summarize.py
"""
import re
import sys

sys.dont_write_bytecode = True
total = {'v19': 0, 'v19e': 0}
failed = []
for r in (49, 50, 51, 52, 53):
    for mode, f in (('end path, cart items', 'out/finish_replay{r}_{a}.out'), ('end path, task items', 'out/finish_replay{r}_{a}_task.out'),
                    ('decline path', 'out/decline_replay{r}_{a}.out')):
        vals = {a: re.findall(r'harms (\d+), rescues (\d+), net ([+-]?\d+)', open(f.format(r=r, a=a)).read())[:2] for a in ('v19', 'v19e')}
        line, fails = f'race {r}, {mode}', []
        for j, label in enumerate(('at the steps', 'with 20 left')):
            h0, r0, n0 = map(int, vals['v19'][j])
            h1, r1, n1 = map(int, vals['v19e'][j])
            line += f' | {label}: v19 harms {h0}, rescues {r0}, net {n0:+d}; E harms {h1}, rescues {r1}, net {n1:+d}'
            if n1 < n0 or h1 > h0:
                fails.append(label)
            if j == 0 and mode == 'end path, cart items':
                total['v19'] += n0
                total['v19e'] += n1
        failed += [(r, mode, x) for x in fails]
        print(line + (' | FAILS (' + ', '.join(fails) + ')' if fails else ' | passes'))
print(f"end path (cart items, at the steps), net over races 49-53: v19 {total['v19']:+d}, E {total['v19e']:+d}")
print('result:', 'E fails its bars in ' + '; '.join(f'race {r} {m} ({x})' for r, m, x in failed) if failed else 'E passes every bar')
