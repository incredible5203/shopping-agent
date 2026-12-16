"""Race 55 only. Check each single-line edit against the store before assigning roles.

The generic v21 learner requires a separate view tool. Here one store returns
the full cart only in edit responses, and a second has a new operation pair.
Keep the original learner unchanged and stop if any expected receipt differs.
"""
from collections import Counter

EDITS = {
    'stash_selection': (['item_id_ref', 'volume', None, {}], {'add': 'set'}),
    'setSelection': (['itemIdKey', 'amountWanted', 'lineOp', {'place': 'add', 'withdraw': 'take'}],
                     {'add': 'sum', 'take': 'units'}),
    'SelectionStash': (['ChosenId', 'Pieces', 'LineDo', {'add': 'add', 'minus': 'take'}],
                       {'add': 'sum', 'take': 'units'}),
}
VIEWS = {
    'stash_selection': (['selection_lines'], 'amount'),
    'myItemsSummary': (['current_contents'], 'qty_held'),
    'ItemsBag': (['current_selection'], 'item_units'),
    'SelectionStash': (['current_selection'], 'item_units'),
}
WORLDS = {
    'w-5b4ef211636c': ('stash_selection', 'stash_selection'),
    'w-c93b483198fd': ('setSelection', 'myItemsSummary'),
    'w-3efe9e38bcbd': ('SelectionStash', 'ItemsBag'),
}


def calibrate(engine, roles, state, bodies):
    if set(state['worlds']) != set(WORLDS):
        raise ValueError('Unexpected world roster')
    counts = Counter()
    seen = Counter()
    for body in bodies:
        world = body['family']
        seen[world] += 1
        edit, view = WORLDS[world]
        cart = {}
        for call in engine.calls_of(body):
            name = call['tool']
            if name not in EDITS and name not in VIEWS:
                if call['role'] in ('cart', 'cart_view'):
                    raise ValueError(f'Unexpected cart operation {name}')
                continue
            if name not in {edit, view}:
                raise ValueError(f'Unexpected {name} in {world}')
            if name == edit:
                spec, meaning = EDITS[name]
                args = call['args']
                item, qty, mode, ops = spec
                if (not roles.edit_ok(engine, call['obs']) or not roles.PID.fullmatch(args.get(item, ''))
                        or type(args.get(qty, 1 if name == 'SelectionStash' else None)) is not int
                        or (mode and args.get(mode) not in ops)):
                    raise ValueError(f'Unexpected edit or rejected write {call["step"]}')
                roles.apply_edit(cart, call, spec, meaning)
                cart = {i: q for i, q in cart.items() if q > 0}
            if name == 'setSelection':
                line = args[item]
                valid = roles.inner_of(engine, call['obs']) == {'item_id_code': line, 'qty_held': cart.get(line, 0)}
            else:
                obs = roles.inner_of(engine, call['obs'])
                rows = roles.read_path(obs, VIEWS[name][0])
                valid = (roles.view_lines(engine, call['obs'], *VIEWS[name]) == cart
                         and len(rows) == len(cart))
            if not valid:
                raise ValueError(f'Cart mismatch on {body["episode_result_id"]} step {call["step"]}')
            counts[name] += 1
    if len(bodies) != 540 or seen != Counter({world: 180 for world in WORLDS}):
        raise ValueError('Expected the three-version race 55 harvest')
    expected = Counter(stash_selection=493, setSelection=458, SelectionStash=736,
                       myItemsSummary=156, ItemsBag=202)
    if counts != expected:
        raise ValueError(f'Unexpected cart coverage {counts}')
    state['edits'].update(EDITS)
    state['views'].update(VIEWS)
    for world, (edit, view) in WORLDS.items():
        state['relabel'][edit] = 'cart'
        state['worlds'][world].update(status='validated', edit=edit, view=view, view_count=VIEWS[view][1],
                                      meaning=EDITS[edit][1], share=1.0, views=counts[view],
                                      checked_edits=counts[edit], view_on_edit=(edit == view))
    roles.install(engine, state)
    return dict(counts)
