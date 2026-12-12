import collections, json, pickle, re, sys
D = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/out/eps_mine.pkl', 'rb'))
exec(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/scripts/finalcart.py').read())
race, task = sys.argv[1], sys.argv[2]
who = sys.argv[3].split(',') if len(sys.argv) > 3 else ['train_v2', 'sasu_v8']
rows = [e for e in D['rows'] if e['race'] == race and e['task'] == task]
print('runs', len(rows), 'passed', sum(e['passed'] for e in rows))
for e in rows:
    if e['passed']:
        c, u, b = track(e)
        print('  PASS', e['agent'], e['val'][:8], c)
for e in rows:
    if e['grp'] not in who: continue
    c, u, b = track(e)
    print('=' * 100)
    print(e['grp'], e['val'][:8], e['passed'], e['cat'], e['term'], 'steps', e['nsteps'], 'final', c)
    L = e['listings']
    for s in e['steps']:
        t = s['tool']; role = s['role']
        line = f"  {s['i']:3d} {role:8s} {t:14s}"
        if role == 'message':
            line += ' MSG: ' + str(s.get('msg') or s['args'])[:200] + '\n' + ' ' * 30 + 'REP: ' + str(s.get('reply'))[:200]
        elif role in ('search',):
            line += ' ' + json.dumps(s['args'])[:150]
        elif role == 'view':
            line += ' ' + json.dumps(s['args'])[:150]
        elif role in ('cart', 'cartview', 'buy', 'decline'):
            line += ' ' + json.dumps(s['args'])[:200] + ' -> ' + json.dumps(s['obs'])[:300]
        if s['notes']:
            line += '\n' + ' ' * 30 + 'NOTES: ' + ' | '.join(s['notes'])[:300]
        print(line)
