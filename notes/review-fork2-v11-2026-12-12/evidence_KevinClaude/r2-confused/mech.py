"""What decides confused vs other reply inside confusion-persona tasks (tasks with >=1 confused reply in the field)?"""
import pickle, collections
HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/'
for race in (50, 49):
    rows, hs = pickle.load(open(HERE + f'rows{race}.pkl', 'rb'))
    CT = {r['task'] for r in rows if r['kind'] == 'confused'}
    R = [r for r in rows if r['task'] in CT]
    print(f'=== race {race}: {len(CT)} confusion tasks, {len(R)} msgs')
    def tab(keyf, title):
        c = collections.defaultdict(collections.Counter)
        for r in R: c[keyf(r)][r['kind']] += 1
        print(' ', title)
        for k in sorted(c, key=str):
            n = sum(c[k].values())
            print('    %-30s n=%5d ' % (k, n) + ' '.join('%s %.2f' % (x, c[k][x] / n) for x in ('confused', 'answer', 'nopref', 'pacing', 'ack')))
    tab(lambda r: r['idx'] if r['idx'] < 5 else '5+', 'by message index')
    tab(lambda r: (min(r['width'], 4)), 'by width (0=unparsed)')
    tab(lambda r: (r['named_held'], min(r['width'], 3)), 'by (names held prop, width)')
    tab(lambda r: ('heldtask' if r['held'] else 'noheld'), 'task has held prop?')
