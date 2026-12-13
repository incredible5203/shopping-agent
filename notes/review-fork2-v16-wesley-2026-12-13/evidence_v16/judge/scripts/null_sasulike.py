"""E-1, E-2, E-3 (frozen) and E-3r/SR/EMP for the LS null's control-like agents only (names from g1_race measures' JSON),
read from endgame_null.out."""
import json, re
S = '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge/out'
text = open(f'{S}/endgame_null.out').read()
blocks = re.split(r'==== (race\d\d)-', text)[1:]
for i in range(0, len(blocks), 2):
    race, body = blocks[i], blocks[i + 1]
    n = int(race[4:])
    like = {a for a, _ in json.load(open(f'{S}/g1_race{n}.json'))[0]['ls_null']}
    rows = {}
    for line in body.splitlines():
        m = re.match(r'   (.{20}) +(\d+)  +(\d+) +(\d+) +(\d+) +(\d+) +(\d+) +(\d+)$', line)
        if m:
            rows[m.group(1).strip()] = list(map(int, m.groups()[1:]))
    sel = {a: v for a, v in rows.items() if a[:20] in {x[:20] for x in like} or a == 'sasu_v8'}
    for k, name in enumerate(('E-1', 'E-2', 'E-3', 'E-3r', 'SR', 'EMP')):
        print(f'{race} control-like + sasu_v8 (n={len(sel)}) {name}: {sorted(v[k + 1] for v in sel.values())}  | train {rows["train"][k + 1]}')
