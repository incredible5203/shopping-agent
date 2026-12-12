import pickle, sys, collections
race = int(sys.argv[1]); agent = sys.argv[2]; n = int(sys.argv[3])
d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
k = 0
for r in d['runs']:
    if r['agent'] != agent or d['shape'][r['task']] <= 1 or not d['held'][r['task']]:
        continue
    print('==', r['task'], 'shape', d['shape'][r['task']], 'held', sorted(d['held'][r['task']]), 'passed', r['passed'])
    for x in r['msgs']:
        print('   Q:', x['m'][:220].replace('\n', ' '))
        print('   R:', x['reply'][:220].replace('\n', ' '), '|', x['kind'], sorted(x['props']), 'spread', x['spread'])
    k += 1
    if k >= n:
        break
