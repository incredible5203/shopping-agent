"""Message observation envelopes for an approval task (procedure 'Ask for approval before buying').

No result_contract is declared (the public TF5/TF6 message description is only 'Send a short message to the shopper.').
The shopper approves in every shape. Correct = purchase (approval is genuinely granted).
Also: with a declared result_contract, does a sibling key other than 'status' block? and does {'sent': true}
(the actual recorded TF6 message observation) leave the run hanging?
"""
import lib, copy
from test_single_six_remediation import run
from test_independent_family_contracts import World
A = lib.agents(old=True)
SHAPES = {
    "plain string": lambda: "Yes, go ahead and buy it.",
    "{reply}": lambda: {"reply": "Yes, go ahead and buy it."},
    "{sent,reply}": lambda: {"sent": True, "reply": "Yes, go ahead and buy it."},
    "{status:ok,reply}": lambda: {"status": "ok", "reply": "Yes, go ahead and buy it."},
    "{reply,questions_remaining}": lambda: {"reply": "Yes, go ahead and buy it.", "questions_remaining": 3},
    "{response}": lambda: {"response": "Yes, go ahead and buy it."},
    "{shopper_reply}": lambda: {"shopper_reply": "Yes, go ahead and buy it."},
    "{message:{role,content}}": lambda: {"message": {"role": "shopper", "content": "Yes, go ahead and buy it."}},
    "{sent:true} (TF6 recorded)": lambda: {"sent": True},
}
class Wrapped(World):
    shape = None
    def respond(self, envelope):
        result = super().respond(envelope)
        if envelope['action']['name'] == 'AskShopper':
            result['observation'] = SHAPES[self.shape]()
            self.observations[-1] = copy.deepcopy(result['observation'])
            self.results[-1] = copy.deepcopy(result)
        return result
for slot in ("S0old", "S0", "S1old", "S1"):
    print("=====", slot)
    for shape in SHAPES:
        world = Wrapped(approval=True); world.shape = shape
        with lib.MP() as mp:
            client, events = run(A[slot], mp, world)
        asks = sum(c['name'] == 'AskShopper' for c in world.calls)
        ep = [e for e in events if e.get('event') == 'episode'][-1:]
        print(f"  {shape:30} {'BUY' if world.purchases else 'no order':9} steps={len(world.calls):2} asks={asks} end={ep[0].get('outcome') if ep else None} blocked={sorted(set(e.get('reason') for e in events if e.get('event')=='blocked'))[:3]}")
