"""In the paid smoke runs, does each silent_search need come from the request (brief musts) or from the dialogue?
The race replay installs only dialogue-revealed needs, so request-sourced fires are invisible to it."""
import glob, json, sys
EVAL = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
for run in sys.argv[1:]:
    src = {'request': 0, 'dialogue': 0}
    rows = []
    for p in sorted(glob.glob(f'{EVAL}/{run}/events/*.json')):
        ev = json.load(open(p))
        brief = next((e['brief'] for e in ev if e['kind'] == 'brief'), {})
        musts = {m for it in brief.get('items', []) for m in it.get('musts', [])}
        for e in ev:
            if e['kind'] == 'silent_search':
                s = 'request' if e['need'] in musts else 'dialogue'
                src[s] += 1
                rows.append((p.rsplit('/', 1)[1][3:40], e['need'], s, e['moved']))
    print(run, src)
    for r in rows:
        print('   ', r)
