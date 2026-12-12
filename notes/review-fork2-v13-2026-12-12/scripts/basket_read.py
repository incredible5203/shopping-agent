"""Test whether a final missing detail can change the recorded basket-6 outcome.

Run from repository root with the path to the smoke cross-replay script as the first argument.
The successful previous order selects a diagnostic upper-bound line. Never use it to pick live rows.
"""
import runpy
import sys

replay = runpy.run_path(sys.argv[1])


def one(version, selection, target):
    rows, outcomes = replay['load_run'](67)
    expected = outcomes[5]
    original = replay['module_for']
    state = {}

    def instrument(v):
        module = original(v)
        act = module.Loom.act

        def observed(self, name, args):
            if name == self.roles.get('refuse') and self.step == 120 and not state:
                assert self.left() == 8 and len(self.cart_ids()) == 3
                state['before'] = bool(self.proven_basket())
                pool = [i for i in self.named_ids(4) if i in self.rows and i not in self.full and self.buyable(i)]
                assert target in pool
                state['unread'] = len(pool)
                state['reference_rank'] = pool.index(target) + 1
                choices = {'previous_order': target, 'first': pool[0], 'cheapest': min(pool, key=self.price_of)}
                if selection in choices:
                    self.fill_facts([choices[selection]], keep=2)
                state['after'] = bool(self.proven_basket())
                state['ordered'] = self.order_proven('read sensitivity')
                if self.finished:
                    return None
            return act(self, name, args)

        module.Loom.act = observed
        return module

    replay['run'].__globals__['module_for'] = instrument
    try:
        result, calls = replay['run'](version, rows[expected['task']], expected)
        assert result['matched_calls'] == 22 and 'first_change' not in result
        print(version, selection, state, result['steps'], result['verdict'], [c['name'] for c in calls[120:]])
    finally:
        replay['run'].__globals__['module_for'] = original


if __name__ == '__main__':
    _, reference = replay['load_run'](65)
    line = reference[5]['orders'][0]['lines'][3]['id']
    for version in (12, 13):
        for selection in ('none', 'first', 'cheapest', 'previous_order'):
            one(version, selection, line)
