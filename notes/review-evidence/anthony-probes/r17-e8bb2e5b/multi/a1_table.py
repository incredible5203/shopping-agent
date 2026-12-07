"""A1 - analysis of p2_heldout.out: per-axis held-out pass rate next to the matched public-wording control (CTRL) on the
same goals, per engine, plus the goal x variant verdict matrix (R=right, S=stop, X=compile reject, W=wrong buy, D=wrong decline)."""
import re, collections
D = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '')
ROW = re.compile(r'^(M0|M1) (\S+)\s+(G\S+) \| (RIGHT|STOP|WRONG-BUY|WRONG-DECLINE)\s+.*compile=(OK|REJECT)')
V = collections.OrderedDict()
for ln in open(D + 'p2_heldout.out'):
    m = ROW.match(ln)
    if m:
        e, v, g, verdict, comp = m.groups()
        V[(e, v, g)] = 'X' if comp == 'REJECT' else {'RIGHT': 'R', 'STOP': 'S', 'WRONG-BUY': 'W', 'WRONG-DECLINE': 'D'}[verdict]
variants = list(dict.fromkeys(k[1] for k in V))
goals = list(dict.fromkeys(k[2] for k in V))
print('per-axis: held-out RIGHT/n vs CTRL (public wording, same goals) RIGHT/n; [gap]; compile rejects; wrong buys')
for v in variants:
    cells = []
    for e in ('M0', 'M1'):
        gs = [g for g in goals if (e, v, g) in V]
        held = sum(V[(e, v, g)] == 'R' for g in gs)
        ctrl = sum(V[(e, 'CTRL', g)] == 'R' for g in gs)
        rej = sum(V[(e, v, g)] == 'X' for g in gs)
        wrong = sum(V[(e, v, g)] in 'WD' for g in gs)
        cells.append(f'{e}: {held}/{len(gs)} vs CTRL {ctrl}/{len(gs)} [gap {ctrl - held:+d}] rej={rej} wrong={wrong}')
    print(f'  {v:10s} ' + ' || '.join(cells))
print('\nmatrix (M0/M1 per cell):')
print('  ' + ' '.join(f'{g[:12]:12s}' for g in goals))
for v in variants:
    print(f'{v:10s} ' + ' '.join(f"{V.get(('M0', v, g), '-')}/{V.get(('M1', v, g), '-')}{'':9s}" for g in goals))
