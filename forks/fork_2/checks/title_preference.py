"""Decision replay for Q6's soft title preference (agent_v9 plan, section 5).

**The rule.** Among candidates that are equally eligible (strictly proven, in stock, within caps and budget), a
listing whose title states another observed value of a required key and not the wanted value (a value the read
records of the item's aisle show under that key) ranks after the others. A cart line with such a conflict is
swapped for a proven candidate without one (`title_swap`); nothing is ever excluded.

**The evidence** (labelled replica orders, `notes/fork2-v8-qualifying-defects-2026-12-11/scripts-kevin/`): in the 12
tasks with both kinds of labelled listing, 5 of 18 listings with a conflict meet the requirements, against 48 of 82
without one.

**The cases** (the replica's real records of `t-6d9462687c`'s aisle, with a "legs" listing read):
- the "Dean … Wood Metal Legs" set (field "table base: solid") in the cart is swapped for a proven Qidor set;
- control: a Qidor set in the cart stays;
- control: with no proven listing free of the conflict read, the Dean set stays.

Usage: python3 -I checks/title_preference.py AGENT_PATH
"""
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LIB = runpy.run_path(str(HERE / 'finish.py'), run_name='lib')
sys.path.insert(0, str(ROOT / 'tests'))
import r20_replica_world as RW  # noqa: E402

DEAN, QIDOR = 'p-173fcf1ca02c', 'p-66c7273dde6a'


def episode(m, client, st, ids, cart):
    listings = []
    for i in ids:
        r = st.catalogue[i]['detail']
        listing = LIB['listing'](r['id'], r['aisle_name'], r['price'], r.get('facts') or {}, stock=r.get('stock_ok') is not False)
        listing['title'] = r['name']
        listings.append(listing)
    return LIB['episode'](m, client, listings, [('dining room set', 'Dining Room Sets', 1, ['table base: solid'])], budget=2200, cart=[(cart, 1)], steps=20)


def main():
    m, client = LIB['load'](sys.argv[1])
    st = RW.Store.get()
    legs = next(e['detail']['id'] for e in st.catalogue.values() if (e.get('detail') or {}).get('aisle_name') == 'Dining Room Sets' and (e['detail'].get('facts') or {}).get('table base') == 'legs')
    out = []
    for name, ids, cart, want in (('the Dean set is swapped for a proven Qidor set', [DEAN, QIDOR, legs], DEAN, {QIDOR}),
                                  ('control: a Qidor set stays', [DEAN, QIDOR, legs], QIDOR, {QIDOR}),
                                  ('control: with no conflict-free proven listing, the Dean set stays', [DEAN, legs], DEAN, {DEAN})):
        ep, store = episode(m, client, st, ids, cart)
        swap = getattr(ep, 'title_swap', lambda: '')
        swap()
        got = {k for k, v in store.cart.items() if v}
        out.append((name, got == want, f'cart {sorted(got)}'))
    good = 0
    for name, ok, seen in out:
        good += ok
        print('ok ' if ok else 'BAD', name, '|', seen)
    print('passed', good, 'of', len(out))


if __name__ == '__main__':
    main()
