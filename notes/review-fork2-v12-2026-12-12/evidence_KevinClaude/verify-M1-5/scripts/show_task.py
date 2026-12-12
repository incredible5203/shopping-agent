import pickle, sys
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-5/cache'
race, task = int(sys.argv[1]), sys.argv[2]
agents = sys.argv[3].split(',') if len(sys.argv) > 3 else None
runs = pickle.load(open(f'{C}/cls{race}_s5.pkl', 'rb'))
for r in runs:
    if r['task'] == task and r['passed'] and (agents is None or r['agent'] in agents):
        print('---', r['agent'], 'passed', r['passed'], 'order size', len(r['order']), r['validator'][:6])
        for (m, rep), rc in zip(r['pairs'], r['rc']):
            print('   Q:', m[:220]); print('   A:', rep[:220], rc)
