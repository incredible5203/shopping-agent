"""Q2/Q3 extras on the full checkout path (call_reply), v13 against v14. No model, no network.

1. Cheapest-pick rule with a cheaper proven listing B: does pick_swap (which runs before silent_hold) make F1 moot?
2. No proven alternative in the store: v13 holds with a search, v14 does not; what is bought.
3. The short heard values seen in races 49-51 ("condition: new", "sheet type: set", "packaging type: box",
   "form factor: 2.5", "material: pvc", "connectivity: usb", "input voltage: 12v") against a line that carries the
   word only in an unrelated fact.
4. Two heard needs on one line, the first now "not silent" under F1: which need does silent_hold act on, and what does
   it search?
"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/f1')
import json
import f1lib as L

BOTH = L.load_both()
A, B, C = 'p-aaaaaaaaaaa1', 'p-bbbbbbbbbbb2', 'p-ccccccccccc3'


def run(ver, item, shelf, needs, fa, fb, pick='any', pa=50, pb=40, preread=True, extra=None):
    m, c = BOTH[ver]
    records = {A: L.rec(A, f'{item.title()} classic', shelf, pa, fa)}
    if fb is not None:
        records[B] = L.rec(B, f'{item.title()} everyday', shelf, pb, fb)
    for ident, facts, price in (extra or []):
        records[ident] = L.rec(ident, f'{item.title()} model {ident[-1]}', shelf, price, facts)
    seen = list(records) if preread else [A]
    ep, store = L.build(m, c, records, [(item, shelf, 1, [])], {A: 1}, seen=seen, budget=500, pick=pick, told={1: list(needs)}, steps=40)
    ep.env.step = 6
    so = {n: ep.silent_on(A, n) for n in needs}
    out = L.drive_checkout(ep, store)
    return so, out


def show(title, res):
    print(title)
    for v in ('v13', 'v14'):
        so, out = res[v]
        ev = [(e['kind'], e.get('need', e.get('best')), e.get('best'), e.get('moved')) for e in out['events']]
        print(f"   {v}: silent_on={so} searches={out['searches']} events={ev} -> {out['ended']} {out['bought']}")


def main():
    print('== 1. cheapest pick, B cheaper and proven')
    for item, shelf, need, fa, fb in [
        ('rain jacket', 'Rain Jackets', 'water resistance: waterproof', {'specs': 'Waterproof: No', 'material': 'nylon', 'fit': 'regular'}, {'water resistance': 'waterproof', 'material': 'nylon', 'fit': 'regular'}),
        ('socks', 'Socks', 'size: 10', {'pack count': '10', 'material': 'cotton', 'fit': 'regular'}, {'size': '10', 'material': 'cotton', 'fit': 'regular'})]:
        show(f'{need} | pick cheapest, B 40 < A 50', {v: run(v, item, shelf, [need], fa, fb, pick='cheapest') for v in ('v13', 'v14')})
        show(f'{need} | pick cheapest, B 60 > A 50', {v: run(v, item, shelf, [need], fa, fb, pick='cheapest', pb=60) for v in ('v13', 'v14')})
    print('\n== 2. no proven alternative')
    show('water resistance: waterproof | A "specs: Waterproof: No", B states nothing', {v: run(v, 'rain jacket', 'Rain Jackets', ['water resistance: waterproof'],
         {'specs': 'Waterproof: No', 'material': 'nylon', 'fit': 'regular'}, {'material': 'nylon', 'fit': 'loose', 'hood': 'yes'}) for v in ('v13', 'v14')})
    print('\n== 3. short heard values from races 49-51')
    for item, shelf, need, fa, fb in [
        ('phone case', 'Phone Cases', 'condition: new', {'options': 'new arrival 2024', 'material': 'tpu'}, {'condition': 'new', 'material': 'tpu'}),
        ('bed sheets', 'Bed Sheets', 'sheet type: set', {'pack size': 'set of 2 pillowcases', 'material': 'cotton'}, {'sheet type': 'set', 'material': 'cotton'}),
        ('hangers', 'Clothes Hangers', 'packaging type: box', {'shipping': 'ships in a plain box', 'material': 'wood'}, {'packaging type': 'box', 'material': 'wood'}),
        ('ssd', 'Solid State Drives', 'form factor: 2.5', {'thickness': '2.5 mm', 'interface': 'sata'}, {'form factor': '2.5', 'interface': 'sata'}),
        ('raincoat', 'Raincoats', 'material: pvc', {'buttons': 'pvc snap', 'lining': 'polyester'}, {'material': 'pvc', 'lining': 'polyester'}),
        ('webcam', 'Webcams', 'connectivity: usb', {'cable': 'usb charging cable included', 'mount': 'clip'}, {'connectivity': 'usb', 'mount': 'clip'}),
        ('router', 'Routers', 'input voltage: 12v', {'adapter output': '12v 1a', 'ports': '4 ports'}, {'input voltage': '12v', 'ports': '4 ports'})]:
        show(f'{need} | A {fa}', {v: run(v, item, shelf, [need], fa, fb) for v in ('v13', 'v14')})
    print('\n== 4. two heard needs; the first is "not silent" under F1 only')
    needs = ['water resistance: waterproof', 'color: red']
    fa = {'specs': 'Waterproof: No', 'material': 'nylon', 'fit': 'regular'}
    fb = {'water resistance': 'waterproof', 'color': 'red', 'material': 'nylon', 'fit': 'regular'}
    show('B pre-read', {v: run(v, 'rain jacket', 'Rain Jackets', needs, fa, fb) for v in ('v13', 'v14')})
    show('B unread', {v: run(v, 'rain jacket', 'Rain Jackets', needs, fa, fb, preread=False) for v in ('v13', 'v14')})
    # B reachable only by the first need's word, C (red, not waterproof-stated) by the second
    fb2 = {'water resistance': 'waterproof', 'shade': 'crimson', 'material': 'nylon', 'fit': 'regular'}
    fc = {'color': 'red', 'material': 'nylon', 'fit': 'regular'}
    show('B (waterproof, colour unstated) and C (red, waterproofing unstated), unread', {v: run(v, 'rain jacket', 'Rain Jackets', needs, fa, fb2, preread=False, extra=[(C, fc, 30)]) for v in ('v13', 'v14')})


if __name__ == '__main__':
    main()
