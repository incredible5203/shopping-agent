"""Q2/Q3: the cheapest-pick rule. pick_swap runs before silent_hold (`self.pick_swap() or self.silent_hold()`); with a
cheaper proven listing, does the order end the same on v13 and v14? Drives checkout up to 12 times; prints replies."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/f1')
import f1lib as L
BOTH = L.load_both()
A, B = 'p-aaaaaaaaaaa1', 'p-bbbbbbbbbbb2'
for need, item, shelf, fa, fb in [
        ('water resistance: waterproof', 'rain jacket', 'Rain Jackets', {'specs': 'Waterproof: No', 'material': 'nylon', 'fit': 'regular'}, {'water resistance': 'waterproof', 'material': 'nylon', 'fit': 'regular'}),
        ('size: 10', 'socks', 'Socks', {'pack count': '10', 'material': 'cotton', 'fit': 'regular'}, {'size': '10', 'material': 'cotton', 'fit': 'regular'})]:
    for pb in (40, 60):
        print(f'== {need} | pick cheapest | A 50, B {pb}')
        for v in ('v13', 'v14'):
            m, c = BOTH[v]
            recs = {A: L.rec(A, f'{item.title()} classic', shelf, 50, fa), B: L.rec(B, f'{item.title()} everyday', shelf, pb, fb)}
            ep, store = L.build(m, c, recs, [(item, shelf, 1, [])], {A: 1}, budget=500, pick='cheapest', told={1: [need]}, steps=40)
            ep.env.step = 6
            out = L.drive_checkout(ep, store, tries=12)
            ev = [(e['kind'], e.get('best'), e.get('moved')) for e in out['events']]
            print(f"   {v}: searches={len(out['searches'])} events={ev} -> {out['ended']} {out['bought']}")
            for r in out['replies']:
                print('      reply:', r[:150].replace('\n', ' '))
