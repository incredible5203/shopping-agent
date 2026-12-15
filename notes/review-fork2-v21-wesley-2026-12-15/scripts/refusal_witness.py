"""Witnesses for the v21 review: race wordings of a refused checkout that v21's reader files under the wrong ground.

Built on the builder's I9 fixture store (forks/fork_2/analysis/v21-instruments/fixture_store.py) the way his own E
cases are (checks/v21_cases.py, `event_case`): one blue cardigan wanted, at most 2,000; the cart holds the 1,500 blue
wool cardigan; the store refuses the first checkout in the races' shape (the store's success flag beside a `refusal`
list) and accepts the next, as races 51-54 do. The store's 'drop' event carries any text and changes nothing, so it
stands for a message whose words are the only change. The messages are race 51-54 wordings (the builder's
out/r3_messages<RACE>.txt), with a figure set where the case needs one.

  W1  race 53's price drop, "... gone and got cheaper ...": nothing got worse. The races' own runs that checked out the
      same line again passed 12 of 14 (out/refusal_reading_53.out). v21 reads "gone" as stock and marks the line sold out.
  W2  the same message with no other proven listing on hand.
  W3  race 51's drop, "... daft to fuss over sheet type ...": v21 reads "over" as a price ground, so the found basket
      and anything at or above its total are refused. Compare the builder's E4 (another drop wording): the held line.
  W4  race 51's budget message with a figure above the cart ("... think 1800 cents, US and no more."): the cart still
      fits. v21 reads "no more" as stock and marks the line sold out.
  W5  a race-54 refusal with two messages, a stock-out and a new limit of 1,200 under the cart (27 of the 32 race
      refusals whose figure is under the cart came this way); the only alternative costs 1,300. The builder's E5 is
      the same with the budget message alone, where v21 declines. Here v21 files the refusal as stock and reads no
      limit.
Each case is run on v20 and v21 and prints the order, the store's calls and v21's refusal record.

usage: python3 -I -B refusal_witness.py REPO_ROOT AGENT [AGENT ...]   (agent copies outside the repository)
"""
import os
import runpy
import sys

sys.dont_write_bytecode = True
root = sys.argv[1]
FORK = os.path.join(root, 'forks/fork_2')
FS = runpy.run_path(os.path.join(FORK, 'analysis/v21-instruments/fixture_store.py'), run_name='lib')
LIB = FS['LIB']
BLUE, CHEAP, MID = 'p-c00001', 'p-c00009', 'p-c00011'
CHEAPER = 'Is it me, or has the thing you found for me gone and got cheaper since the kettle boiled?'
FUSS = "My other half says I'm daft to fuss over sheet type, and I've come round to her view."
COLD = "Cold front in the bank account, I'm afraid; think 1800 cents, US and no more."
STOCK = 'Just so you know, the last of those has been bought, and the page is showing zero left.'
LIMIT = "Money's tighter after the rent left my account, so the new limit is 1200 pennies in total."


class TwoMessages(FS['Store']):
    """The first checkout is refused with two messages: the held line sells out, and a new limit is stated (speaks only)."""

    def respond(self, body):
        action = body.get('action') or {}
        if action.get('name') == 'checkout' and self.armed and not getattr(self, 'spoke', False):
            self.spoke = True
            self.step += 1
            self.listings[BLUE]['in_stock'] = False
            total = self.cart_state()['total']
            self.calls.append(f'checkout {total} refused (stock + budget 1200)')
            return {'observation': {'observation': {'status': 'ordered'}, 'refusal': [STOCK, LIMIT]}, 'finished': False, 'step': self.step}
        return super().respond(body)


def case(m, client, text=None, extra=(CHEAP,), store_class=None):
    alternatives = {CHEAP: LIB['listing'](CHEAP, 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'}),
                    MID: LIB['listing'](MID, 'Cardigans', 1300, {'color': 'blue', 'material': 'cotton'})}
    listings = LIB['CARDS'] + [alternatives[i] for i in extra]
    if store_class:
        store = store_class(listings, refusal_shape='race', budget_holds=False)
    else:
        store = FS['Store'](listings, events=[('drop', text)], refusal_shape='race', budget_holds=False)
    ep = FS['episode'](m, client, store, [('cardigan', 'Cardigans', 1, ['color: blue'])], budget=2000, cart=[(BLUE, 1)])
    FS['force_end'](ep, m, 'Buy one blue cardigan for at most 2000 in total.')
    got = FS['outcome'](ep, store)
    got['refusal records'] = [{k: e.get(k) for k in ('ground', 'basket')} for e in ep.trace if e.get('kind') == 'checkout_refused']
    got['marked sold out'] = sorted(getattr(ep, 'gone', {}) or {})
    got['stated limit'] = getattr(ep, 'stated_limit', None)
    return got


CASES = [
    ('W1', "race 53's price drop; another proven line on hand", dict(text=CHEAPER)),
    ('W2', "race 53's price drop; no other proven line", dict(text=CHEAPER, extra=())),
    ('W3', "race 51's drop with 'over'; another proven line on hand", dict(text=FUSS)),
    ('W4', "race 51's budget wording, figure above the cart", dict(text=COLD)),
    ('W5', 'race 54 shape: stock-out and a new limit of 1,200 in one refusal; the alternative at 1,300', dict(extra=(MID,), store_class=TwoMessages)),
]
for path in sys.argv[2:]:
    print(f'=== {os.path.basename(path)}')
    for cid, what, kwargs in CASES:
        m, client = FS['load'](os.path.realpath(path))
        got = case(m, client, **kwargs)
        print(f"{cid} {what}: {got['outcome']} {got['bought']} | calls {got['calls']} | refusal records {got['refusal records']} | "
              f"marked sold out {got['marked sold out']} | stated limit {got['stated limit']}")
