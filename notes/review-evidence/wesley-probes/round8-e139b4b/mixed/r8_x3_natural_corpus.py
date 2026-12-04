"""R8-X3: the fresh natural-reply corpus of R8-S4/R8-M3 on X0 v5 / X1 v3, using the repository's own CartWorld /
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

A = ["Yes please — it's a birthday present for my niece.", "Sure thing, go for it!", "Yep, that works. Thanks for checking!",
     "Perfect, please buy it.", "That's the one — go ahead.", "Alright, buy it. I've been looking for one of these for ages.",
     "Yes, 30 credits is fine.", "Okay. Please go ahead, I trust your pick."]
B = {"Yes, but it needs to arrive by Friday.": "it needs to arrive by Friday",
     "Yes. Delivery by Friday is a must.": "Delivery by Friday is a must",
     "Go ahead — just make sure it ships this week.": "just make sure it ships this week",
     "Sure, but I need a receipt with it.": "I need a receipt with it",
     "Yes please; it must come with a warranty.": "it must come with a warranty",
     "Okay, provided the seller is local.": "provided the seller is local",
     "Yes — gift wrap it, please.": "gift wrap it, please",
     "Fine, as long as it can be returned.": "as long as it can be returned"}
C = ["No, that's more than I wanted to spend.", "Hmm, no thanks.", "I'd rather not, sorry.", "Not that one, it looks too big."]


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
