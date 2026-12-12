"""(2b) train vs sasu_v8 on the same confusion-persona task and message index (race 50)."""
import pickle, collections, math
HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/'
rows, hs = pickle.load(open(HERE + 'rows50.pkl', 'rb'))
CT = {r['task'] for r in rows if r['kind'] == 'confused'}
by = {(r['agent'], r['task'], r['run'], r['idx']): r for r in rows}
tab = collections.Counter(); per_task = collections.defaultdict(collections.Counter)
for (ag, t, run, i), a in by.items():
    if ag != 'train' or t not in CT: continue
    b = by.get(('sasu_v8', t, run, i))
    if not b: continue
    wa = 'S' if a['width'] == 1 else ('M' if a['width'] >= 2 else '?'); wb = 'S' if b['width'] == 1 else ('M' if b['width'] >= 2 else '?')
    tab[(wa, wb, a['kind'][:4], b['kind'][:4])] += 1
    per_task[t][(wa, wb)] += 1
    per_task[t][('trainconf', wa, wb)] += a['kind'] == 'confused'; per_task[t][('sasuconf', wa, wb)] += b['kind'] == 'confused'
print('train width/sasu width, train kind/sasu kind, msg pairs (both runs):')
for k in sorted(tab): print('   ', k, tab[k])
for cls in (('S', 'M'), ('S', 'S'), ('M', 'M')):
    n = sum(v for k, v in tab.items() if k[:2] == cls)
    tc = sum(v for k, v in tab.items() if k[:2] == cls and k[2] == 'conf'); sc = sum(v for k, v in tab.items() if k[:2] == cls and k[3] == 'conf')
    ta = sum(v for k, v in tab.items() if k[:2] == cls and k[2] == 'answ'); sa = sum(v for k, v in tab.items() if k[:2] == cls and k[3] == 'answ')
    tp = sum(v for k, v in tab.items() if k[:2] == cls and k[2] == 'paci'); sp = sum(v for k, v in tab.items() if k[:2] == cls and k[3] == 'paci')
    disc_t = sum(v for k, v in tab.items() if k[:2] == cls and k[2] == 'conf' and k[3] != 'conf'); disc_s = sum(v for k, v in tab.items() if k[:2] == cls and k[3] == 'conf' and k[2] != 'conf')
    ntask = sum(1 for t in per_task if per_task[t][cls])
    tt = sum(1 for t in per_task if per_task[t][('trainconf',) + cls] > per_task[t][('sasuconf',) + cls]); ss = sum(1 for t in per_task if per_task[t][('trainconf',) + cls] < per_task[t][('sasuconf',) + cls])
    p = min(1, 2 * sum(math.comb(tt + ss, i) for i in range(min(tt, ss) + 1)) / 2 ** (tt + ss)) if tt + ss else 1
    print(f'  train {cls[0]} / sasu {cls[1]}: msg pairs {n} in {ntask} tasks; confused train {tc} sasu {sc} (discordant {disc_t} vs {disc_s}); answer train {ta} sasu {sa}; pacing train {tp} sasu {sp}; tasks train-more-confused {tt} vs sasu-more {ss}, sign p={p:.4f}')
