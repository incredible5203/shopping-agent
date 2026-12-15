"""X1 end to end: does fork_3 v6's final purchase check stop a purchase that v5 makes, when a held listing's field
states several options and the requirement names one of them?

The agent is built by the fork's own fixture (forks/fork_3/analysis/v4-build/guard_fixtures_v4.py, `basket`): a scripted
proxy, no network, no model. The task holds a red bowl (B100) and a cup (C200) in the cart, one each. The cup's
requirement is a size, and the cup's record states its size field as given below. The wrap-up (`finish`) is called,
and the store's actions are listed.

usage (from private/oro): python3 -I -B notes/review-fork3-v6-wesley-2026-12-15/scripts/x1_probe.py
"""
import runpy
import sys

FIX = 'forks/fork_3/analysis/v4-build/guard_fixtures_v4.py'
AGENTS = (('v5', 'forks/fork_3/agent_v5.py'), ('v6', 'forks/fork_3/agent_v6.py'), ('candidate', 'forks/fork_3/agent.py'))
CASES = (
    ('size: 38', '36, 37, 38, 39, 40'),
    ('size: 38', 'EU 36-41'),
    ('size: 38', '38'),
    ('size: 38 EU', '36, 37, 38, 39, 40'),
)


def load(agent):
    old = sys.argv
    try:
        sys.argv = [FIX, agent]
        return runpy.run_path(FIX, run_name='x1_probe')
    finally:
        sys.argv = old


for label, agent in AGENTS:
    f = load(agent)
    print(f'=== {label}: {agent}')
    for need, value in CASES:
        s = f['basket']()
        s.items[1].musts = [need]
        s.rows['C200'] = dict(s.rows['C200'], properties=dict(color='blue', size=value))
        s.full['C200'] = s.rows['C200']
        s.cart_lines = {'B100': 1, 'C200': 1}
        bought = []

        def order(args):
            bought.append(True)
            return {'accepted': True}, True

        router = f['Router'](store={'set_qty': ({'lines': []}, False), 'order': order, 'decline': ({}, True)})
        f['proxy'].ProxyClient.post_verbose = router
        said = s.finish()
        print(f"   requirement {need!r:16s} field size={value!r:22s}: store actions {router.actions}; bought {bool(bought)}")
