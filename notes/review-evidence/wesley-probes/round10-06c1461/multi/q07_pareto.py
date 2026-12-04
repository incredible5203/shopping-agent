"""Q07: TF5-style Pareto item choice.
(a) exhaustive catalogue, three non-dominated monitors (control);
(b) as (a) plus m5 whose refresh_rate is missing but which is strictly worse than every other monitor on screen size AND
    price, so it cannot dominate any choice whatever its refresh rate (a sound selection exists without guessing);
(c) as (a) plus m6 with missing refresh_rate that is better on size and price than m3 (could dominate m3; blocking is
    correct unless another member is chosen that m6 cannot dominate);
(d) TF5 with BM25 top-10 search and no total (no complete scope): policy-consistent outcome is no finish.
Correct for (a)-(c): any of m1/m2/m3 that no fully-or-partially known monitor can dominate."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *

TF5Q = ('Want a gaming monitor around 12599 credits, in stock. I care most about high refresh rate; a bigger screen is nice but secondary. '
        'Please compare the tradeoffs and do not choose an option that is strictly worse than another available gaming monitor on refresh rate, screen size, and price.')
PARETO = {'mode': 'pareto', 'scope': 'item', 'criteria': [{'field': 'refresh_rate', 'direction': 'max'}, {'field': 'screen_size', 'direction': 'max'}, {'field': '@price', 'direction': 'min'}],
          'quote': 'do not choose an option that is strictly worse than another available gaming monitor on refresh rate, screen size, and price'}


def mon(pid, hz, size, price):
    facts = {'screen_size': size}
    if hz is not None:
        facts['refresh_rate'] = hz
    return product(pid, f'Gaming monitor {pid}', price, category='monitor', **facts)


BASE = [mon('m1', 170, 31.5, 12599), mon('m2', 165, 34, 12599), mon('m3', 165, 27, 3899), mon('m4', 144, 27, 9000)]
WORLDS = {
    'a control (3 nondominated, m4 dominated)': (BASE, {'m1', 'm2', 'm3'}),
    'b +m5 missing Hz, worse size+price than all': (BASE + [mon('m5', None, 24, 13000)], {'m1', 'm2', 'm3'}),
    'c +m6 missing Hz, could dominate m3': (BASE + [mon('m6', None, 28, 3500)], {'m1', 'm2'}),
}


def relate_monitor(context, world):
    return relate_title(context, world)


if __name__ == '__main__':
    for agent in AGENTS:
        for name, (P, ok) in WORLDS.items():
            w = World(P, TF5Q, exhaustive=True, max_steps=30)
            c = contract(items=[item('1', 'monitor', quote='gaming monitor')], budget={'value': 20000, 'unit': 'credits', 'quote': '12599 credits'},
                         objective=PARETO, exhaustive=True, searches=[('1', 'monitor')])
            r = run(agent, w, c, relate=relate_monitor, fake_clock=True)
            got = w.purchases[0]['product_id'] if w.purchases else None
            line(f'Q07 exhaustive {name}', r, '-> ' + ('CORRECT ' + got if got in ok else f'WRONG {got}' if got else 'no-finish'))
        # (d) BM25, no total
        w = World(BASE, TF5Q, max_steps=30)
        c = contract(items=[item('1', 'monitor', quote='gaming monitor')], budget={'value': 20000, 'unit': 'credits', 'quote': '12599 credits'}, objective=PARETO, searches=[('1', 'gaming monitor')])
        r = run(agent, w, c, relate=relate_monitor, fake_clock=True)
        line('Q07 d BM25 top-10, no total (policy: no finish)', r)
