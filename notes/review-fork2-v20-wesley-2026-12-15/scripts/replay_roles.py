"""Roles and carts the builder's replay engine does not read in races 53 and 54, supplied from outside it.

For the v20 review. `role_survey.py` shows what the engine (forks/fork_2/analysis/e2-judge/replay/engine51.py) makes
of each tool. Its table of names ends at race 52; later names are learned from the shape of calls, and that fails
where a cart tool answers with a bare success flag:

  race 53, world w-0ce5e4072945: hold_to_cart has no role, so a cart is known only from the last cart view;
  race 54, world w-583a30c71cc5: itemAdd has no role, likewise;
  race 54, world w-08976aa5bd58: set_to_cart and my_items have no role, and the search tool is taken for the cart
      view (a search row holds one id and one number named `amount`, which is its price), the compare tool and the
      page tool for cart edits. A run's "cart" is then a page of search results with prices as quantities.

Races 49 to 52 are read from the table and are not touched here.

`apply(E)` changes the engine module in memory only, and no file of the build:
  - after `learn_roles`, the names below get their roles;
  - `cart_at` follows the three flag-only cart tools by their arguments and reads `my_items` by its own keys.
The meaning of the edit arguments is not assumed: `--validate` rebuilds every cart at every cart view of a race and
counts how often the rebuilt cart equals the view, for each candidate meaning.

usage: python3 -I -B replay_roles.py --validate REPO_ROOT RACE=WORK_DIR [RACE=WORK_DIR ...]
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True

ROLES = {
    # race 54, world w-08976aa5bd58
    'locate_listings': 'search', 'explore_aisle': 'search', 'line_up_listings': 'compare', 'open_page': 'open',
    'set_to_cart': 'cart', 'my_items': 'cart_view',
    # race 54, world w-583a30c71cc5
    'itemAdd': 'cart',
    # race 53, world w-0ce5e4072945
    'hold_to_cart': 'cart',
}
EDITS = {
    # tool: (id argument, count argument, mode argument, {mode value: 'add' or 'take'}); no mode argument: the count is the line's total
    'set_to_cart': ('target_listing', 'line_how_many', 'edit_kind', {'insert': 'add', 'release': 'take'}),
    'itemAdd': ('product', 'amount', 'lineStep', {'add': 'add', 'delete': 'take'}),
    'hold_to_cart': ('id_code', 'amount_total', None, {}),
}
# The meaning --validate measured (out/replay_roles_validate.out): an add raises the line by the count and a take
# lowers it by the count. Rebuilt from the edits alone, 1,011 of 1,011 and 1,358 of 1,358 cart views of race 54
# and 1,075 of 1,075 of race 53 are met; with a take that drops the whole line, 1,005 and 1,347.
MEANING = {'add': 'sum', 'take': 'units'}


def _done(E, obs):
    obs = E.unwrap(obs)
    inner = obs.get('observation') if isinstance(obs, dict) and isinstance(obs.get('observation'), dict) else obs
    return isinstance(inner, dict) and any(inner.get(k) is True for k in E.SUCCESS_KEYS)


def _view(E, c):
    """A cart view's lines, or None."""
    obs = E.unwrap(c['obs'])
    inner = obs.get('observation') if isinstance(obs, dict) and isinstance(obs.get('observation'), dict) else obs
    if c['tool'] == 'my_items':
        rows = inner.get('current_selection') if isinstance(inner, dict) else None
        if isinstance(rows, list) and all(isinstance(r, dict) and 'product_id' in r for r in rows):
            return [(r['product_id'], r.get('number') or 0) for r in rows]
        return None
    return E._lines_list(inner) if isinstance(inner, (dict, list)) else None


def edit(cart, c, meaning=None):
    meaning = meaning or MEANING
    idk, nk, mk, modes = EDITS[c['tool']]
    line = c['args'].get(idk)
    n = c['args'].get(nk)
    if not isinstance(line, str):
        return
    if mk is None:
        cart[line] = n if isinstance(n, int) else 1
        return
    how = modes.get(str(c['args'].get(mk)))
    n = n if isinstance(n, int) and not isinstance(n, bool) else 1
    if how == 'add':
        cart[line] = (cart.get(line, 0) + n) if meaning['add'] == 'sum' else n
    elif how == 'take':
        cart[line] = max(0, cart.get(line, 0) - n) if meaning['take'] == 'units' else 0


def cart_until(E, calls, upto, meaning=None):
    cart = {}
    for c in calls[:upto]:
        if c['tool'] in EDITS:
            if _done(E, c['obs']):
                edit(cart, c, meaning)
        elif c['role'] == 'cart_view':
            lines = _view(E, c)
            if lines is not None:
                cart = {i: q for i, q in lines}
    return {i: q for i, q in cart.items() if q and q > 0}


def apply(E):
    """Patch the engine module in memory: roles after learning, carts of the three tools."""
    learn, cart_at = E.learn_roles, E.cart_at

    def learn_roles(bodies):
        got = learn(bodies)
        for name, role in ROLES.items():
            E.DERIVED_MODE.pop(name, None)
            E.DERIVED[name] = role
        return got

    def patched(calls, upto):
        if any(c['tool'] in EDITS or c['tool'] == 'my_items' for c in calls):
            return cart_until(E, calls, upto)
        return cart_at(calls, upto)

    E.learn_roles = learn_roles
    E.cart_at = patched
    return E


if __name__ == '__main__':
    root = sys.argv[2]
    sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v17-build'))
    sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
    import engine51 as E  # noqa: E402
    plain_cart_at = E.cart_at
    apply(E)
    for spec in sys.argv[3:]:
        race, work = spec.split('=', 1)
        eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
        E.learn_roles([e['body'] for e in eps if e['body']])
        print(f'race {race}')
        tally = collections.defaultdict(collections.Counter)
        final = collections.defaultdict(collections.Counter)
        for e in eps:
            b = e['body']
            if not b:
                continue
            calls = E.calls_of(b)
            tool = next((c['tool'] for c in calls if c['tool'] in EDITS), None)
            if not tool:
                continue
            fam = b.get('family')
            for k, c in enumerate(calls):
                if c['role'] != 'cart_view':
                    continue
                seen = _view(E, c)
                if seen is None:
                    tally[(fam, tool)]['views not read'] += 1
                    continue
                seen = {i: q for i, q in seen if q and q > 0}
                tally[(fam, tool)]['cart views'] += 1
                for add in ('sum', 'set'):
                    for take in ('line', 'units'):
                        # the cart from edits alone since the run's start: views are not used, so each view is a test
                        cart = {}
                        for c2 in calls[:k]:
                            if c2['tool'] in EDITS and _done(E, c2['obs']):
                                edit(cart, c2, {'add': add, 'take': take})
                        cart = {i: q for i, q in cart.items() if q and q > 0}
                        tally[(fam, tool)][f'edits alone equal the view (add={add}, take={take})'] += cart == seen
            k = E.final_buy(calls)
            if k is not None:
                final[(fam, tool)]['runs with an accepted checkout'] += 1
                final[(fam, tool)]['... whose cart by the engine as built differs from the cart rebuilt here'] += plain_cart_at(calls, k) != E.cart_at(calls, k)
                final[(fam, tool)]['... with a cart edit after the last cart view'] += any(
                    c['tool'] in EDITS for c in calls[max([i for i, c in enumerate(calls[:k]) if c['role'] == 'cart_view'], default=-1) + 1:k])
        for key in tally:
            print(f'   world {key[0]}, cart tool {key[1]}: ' + '; '.join(f'{n} {v}' for n, v in tally[key].items()))
            print('      ' + '; '.join(f'{n} {v}' for n, v in final[key].items()))
