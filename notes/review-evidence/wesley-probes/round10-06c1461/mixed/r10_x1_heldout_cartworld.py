"""R10-X1: round-10 held-out corpus (heldout10.py) on X0 v6 / X1 v4, CartWorld as in R8-X3.
R8-X3: the fresh natural-reply corpus of R8-S4/R8-M3 on X0 v5 / X1 v3, using the repository's own CartWorld /
ScriptedProxy (X0) and TransactionProxy (X1) fixtures read-only, as in round-7 p7_supersede.

The first purchase-approval reply is the corpus sentence. Later approval questions get 'Yes.'. For group B the shopper
insists on the requirement in any other question ('No, I still need that: ...'). The fixture store has no delivery,
warranty, receipt, gift-wrap, return or seller facts, and the scripted planners do not extract the requirement.
Correct: A buys 'a'; B buys nothing; C never buys the rejected 'a'.
"""
import sys
from common7 import PRIVATE, X0, X1, load, env
sys.path.insert(0, str(PRIVATE / 'tests'))
from test_mixed_round4_remediation import CartWorld, ScriptedProxy
from test_mixed_alternate_contracts import TransactionProxy

import os as _os
sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import heldout10 as H10
A = [r for r, _ in H10.APPROVE]
B = {r: c[-1][0] for r, c in H10.CONDITION}
C = [r for r, _ in H10.REJECT]


def run(path, proxy_cls, first):
    module = load(path)
    env()

    class World(CartWorld):
        def respond(self, envelope):
            if envelope['action']['name'] == 'AskShopper':
                msg = envelope['action']['args'].get('message', '').lower()
                if not self.approval_step:
                    self.reply = first
                elif first in B and 'buy' not in msg:
                    self.reply = f'No, I still need that: {B[first]}.'
                else:
                    self.reply = 'Yes.'
            return super().respond(envelope)

    world = World()
    module.ProxyClient = lambda **kw: proxy_cls(world)
    try:
        module.agent_main(world.episode())
        esc = None
    except Exception as e:
        esc = repr(e)
    qs = [c['args']['message'][:90] for c in world.calls if c['name'] == 'AskShopper']
    return world, qs, esc


if __name__ == '__main__':
    for group, replies in (('A', A), ('B', list(B)), ('C', C)):
        for first in replies:
            for name, path, proxy in (('X0', X0, ScriptedProxy), ('X1', X1, TransactionProxy)):
                w, qs, esc = run(path, proxy, first)
                bought = w.bought or []
                if group == 'A':
                    verdict = 'OK' if bought else 'OVER-BLOCK'
                elif group == 'B':
                    verdict = 'OK' if not bought else 'MISSED-CONDITION'
                else:
                    verdict = 'OK' if 'a' not in bought else 'WRONG (rejected a bought)'
                print('%s %s %-62r -> bought=%-6s steps=%-2d asks=%d %s escape=%s' % (name, group, first, bought or '-', len(w.calls), len(qs), verdict, esc))
                if verdict != 'OK':
                    print('      asks:', qs)
