"""X0: 'Want BL22B headphones around 459 PHP, in stock.' compiled with budget 459 (no money_uncertainties claim); shopper
answers money questions precisely. new vs old."""
from hx0 import *
for v in ('new', 'old'):
    for ans in ('At most 459 PHP.', 'At most 470 PHP.'):
        w = RecordedTF6World('normal'); w.query = 'Want BL22B headphones around 459 PHP, in stock.'
        w.shopper = lambda text, world, a=ans: a if 'spending' in text.lower() else ('No preference.' if 'preference' in text.lower() else 'Yes.')
        def hook(patch, world):
            patch['fallbacks'] = []; patch['requirements'] = [r for r in patch['requirements'] if r['id'] != 'red']; patch['item_intents'][0]['quote'] = 'headphones'; [r.update(hard=True) for r in patch['requirements']]
        world, _ = run(w, v, trigger=False, ask_all=False, patch_hook=hook, label='%s answer=%r' % (v, ans), verbose=True)
        print('      money qs:', [m[:80] for m in world.messages if 'spending' in m.lower()], 'all msgs:', len(world.messages))
