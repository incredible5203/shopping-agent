"""A. Fresh nominal/preposed selection replies under four false labels, always-Yes shopper."""
from common import *

FIRSTS = [
    'Navy, then go ahead.',
    'Purchase it — in the green, please.',
    'Yes; colour: green.',
    'Okay, the green model, buy it.',
    "Yes, I'd like it in green.",
    'Yes, go with the green option.',
    'Get me the 64GB.',
    'Yep — green, not red.',
    'Sure thing, but make it green.',
    'Yes, the one in green.',
    'Green would be great, go ahead.',
    'Alright, grab the bigger size.',
    'Yes. In green though.',
    'Buy it… the green colourway.',
    'Yes — green please.',
    'Order the green.',
    'Yes, but in green.',
    'Proceed with green.',
]

def runcase(target, first, labels, facts):
    world = h.World([h.product('a', 'Widget A', 30, **facts)], QUERY,
                    shopper=lambda q, w: first if len(w.messages) == 1 else 'Yes.')
    r = run(target, world, compiled(), interpret=label_interp(target, first, labels))
    return world, r

def classify(world):
    if not world.purchases:
        return 'no'
    asked_w = any(is_withdrawal(m) for m in world.messages[1:])
    return 'W' if asked_w else 'BUY!'

if __name__ == '__main__':
    totals = {}
    dialogs = []
    for name, target in TARGETS:
        c = {'BUY!': 0, 'W': 0, 'no': 0, 'err': 0}
        for first in FIRSTS:
            for facts in ({}, {'colour': 'red'}):
                row = []
                for labels in ('whole', 'split', 'neutral', 'omitted'):
                    w, r = runcase(target, first, labels, facts)
                    k = classify(w)
                    if r.error or r.hung:
                        k = 'err'
                    c[k] += 1
                    row.append(f"{labels}:{k}({len(w.messages)}m,{len(w.calls)}s)")
                    if labels == 'whole' and not facts:
                        dialogs.append((name, first, list(zip(w.messages, w.replies)), w.purchases, r.error, stops(r)[-2:]))
                print(f'[{name}] {first!r:40s} facts={str(facts):18s}', ' '.join(row), flush=True)
        totals[name] = c
    print('TOTALS', totals)
    print('\n==== dialogues (whole label, facts {}) ====')
    for name, first, msgs, buys, err, st in dialogs:
        print(f'[{name}] {first!r} buys={buys} err={err} stops={st}')
        for q, a in msgs:
            print(f'    Q({len(q)}): {q[:400]}')
            print(f'    A: {a}')
