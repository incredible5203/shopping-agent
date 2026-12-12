import pickle, collections, random, sys
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-2/cache'
random.seed(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
race = int(sys.argv[1])
runs = pickle.load(open(f'{C}/runs{race}.pkl', 'rb'))
msgs = [(r['agent'], m) for r in runs for _, m, rep in r['pairs'] if m]
for a, m in random.sample(msgs, 60):
    print(f'{a[:10]:10s} | {m[:230]}')
