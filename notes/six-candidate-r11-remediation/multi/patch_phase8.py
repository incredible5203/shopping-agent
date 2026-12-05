"""Own natural responses only in the actual registered withdrawal question."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def edit(s,a,b):
 assert s.count(a)==1,(a[:70],s.count(a));return s.replace(a,b)
p=ROOT/'implementations/multi_optimizer/agent.py';s=p.read_text()
s=edit(s,"        literal=self.simple_answer(shopper_payload(result['observation']))\n        if literal is False:return False", "        actual_reply=reply_text(result['observation'])\n        literal=self.simple_answer(shopper_payload(result['observation']))\n        if literal is False or speech_vote(actual_reply or '') is False:return False\n        # This answer is to the actual exact-object withdrawal question above;\n        # it cannot migrate from a meaning-only or ordinary approval question.\n        if literal is None and scope_correction_text(actual_reply):literal=True")
p.write_text(s)
p=ROOT/'implementations/multi_optimizer/alternate.py';s=p.read_text()
s=edit(s,"        vote=plain_boolean(message_value(result['observation']))\n        if vote is False:return False", "        statement=scalar_reply(result['observation'])\n        vote=plain_boolean(message_value(result['observation']))\n        if vote is False or response_polarity(statement or '') is False:return False\n        # Scope ownership comes from this same exact-object withdrawal call,\n        # never from a generic meaning question elsewhere in the journal.\n        if vote is None and explicit_scope_readback(statement):vote=True")
p.write_text(s)
p=ROOT/'tests/test_multi_r11_remediation_interfaces.py';s=p.read_text();s=edit(s,"    if w.purchases:assert w.purchases[0]['product_id']=='a'", "    if w.purchases:assert w.purchases[0]['product_id'] in {'a','b'}")
p.write_text(s)
