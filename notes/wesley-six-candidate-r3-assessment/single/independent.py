"""Independent actual-entrypoint controls for the round-three single review.

All providers/store actions are scripted, network is disabled, both current
source and built targets run the same cases. No implementation is modified.
"""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import sys
from types import SimpleNamespace
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
PROBES = ROOT / "notes/review-evidence/wesley-probes/round8-e139b4b/single"
sys.path.insert(0, str(PROBES))
def offline(*args, **kwargs):
    raise RuntimeError("Network disabled in assessment")
socket.socket.connect = offline
import base7 as B
import e2e_src as E
H = B.H
rows = []

def candidate(target, role):
    path = ROOT / ("implementations/single_precision/"+("agent.py" if role == "S0" else "alternate.py") if target == "source" else "miners/01_single_precision/"+("agent.py" if role == "S0" else "agent_v1.py"))
    spec = importlib.util.spec_from_file_location("r3_independent_"+target+role, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    assert hashlib.sha256(path.read_bytes()).hexdigest().startswith(B.EXPECT[role])
    return module

def run(agent, world, contract, name, target, role, **hooks):
    result = H.run(agent, world, contract, **hooks)
    rows.append({"case": name, "target": target, "role": role,
                 "outcome": result["outcome"], "finished": world.finished,
                 "episode": result["episode"], "exception": result["exception"],
                 "steps": len(world.calls), "questions": result["questions"],
                 "calls": world.calls, "results": world.results, "messages": world.messages,
                 "query": world.query, "contract": contract, "events": [e for e in result["_events"] if e.get("event") in {"episode", "blocked", "revision", "update_committed", "inference_blocked", "action_outcome"}]})
    return result

def reply_for(text, disposition=None, condition_quote=None, change=None):
    def reply(ctx):
        actual = ctx["reply"]
        answer = not actual.lower().startswith("no")
        data = {"answers": [{"id": ctx["question"]["id"], "answer": answer, "quote": actual}],
                "changes": [change] if actual == text and change else [],
                "conditions": [], "conditions_accounted": True, "no_preference": False}
        if actual == text and disposition:
            data["source_clauses"] = [{"quote": condition_quote or text, "kind": disposition}]
        if actual == text and condition_quote and disposition == "declared_condition":
            data.pop("source_clauses", None)
            data["conditions"] = [{"quote": condition_quote}]
        return data
    return reply

for target in ["source", "artifact"]:
 for role in ["S0", "S1"]:
  agent = candidate(target, role)
  for phrase in ["at or below 100 credits", "at or under 100 credits", "100 credits or below", "100 credits or less", "under 100 credits", "below 100 credits", "less than 100 credits"]:
   for price in [99,100,101]:
    q = "Buy one red widget "+phrase+"."
    w = B.World([B.product("w1", "Red widget", price)], q)
    c = B.contract(w)
    run(agent,w,c,"budget:"+phrase+":"+str(price),target,role)
  w = B.World([B.product("w1","Red widget",100)],"Buy one red widget at most 100 credits.")
  c = B.contract(w); c["rules"]["budget_strict"] = True
  run(agent,w,c,"inclusive_actual_source_with_wrong_decoded_strict_true",target,role)

  # Valid source subspans can be inside one deterministic clause or dash-linked.
  for name,text,disposition,quote in [
   ("condition_subspan", "Yes. Shipment by Friday is essential.","condition","Shipment by Friday"),
   ("declared_subspan", "Yes. Shipment by Friday is essential.","declared_condition","Shipment by Friday"),
   ("condition_entire_clause", "Yes. Shipment by Friday is essential.","condition","Shipment by Friday is essential"),
   ("neutral_mislabel", "Yes. Shipment by Friday is essential.","neutral","Shipment by Friday is essential"),
   ("courtesy_dash", "Yes — thanks for checking.","neutral","thanks for checking"),
   ("condition_ascii_dash", "Yes - gift wrap it, please.","condition","gift wrap it, please"),
   ("condition_em_dash", "Yes — gift wrap it, please.","condition","gift wrap it, please"),
   ("compound_correct_label", "Yes. Have it gift wrapped, please.","condition","Have it gift wrapped"),
  ]:
   w = B.World([B.product("w1","Red widget",40)], "Buy one red widget under 100 credits. Ask me for approval before you buy.",
               shopper=lambda message,world,t=text: t if len(world.messages)==1 else "No, keep that condition." if "withdraw" in message.lower() else "Yes.")
   c=B.contract(w,approval="Ask me for approval before you buy",questions_limit=3)
   run(agent,w,c,name,target,role,reply_hook=reply_for(text,disposition,quote))

  # A committed property answer does not cover an extra unrepresented clause.
  for labelled in [False,True]:
   text="It must be premium. It needs to arrive by Friday."
   def shopper(message,world):
    if "observed property grade" in message or "What grade" in message: return text
    return "No, keep that condition." if "withdraw" in message.lower() else "Yes."
   w=B.World([B.product("w1","Red widget",40,grade="premium"),B.product("w2","Red widget",30,grade="basic")],
             "Buy one red widget under 100 credits. Ask about grade. Ask me for approval before you buy.",shopper=shopper)
   c=B.contract(w,approval="Ask me for approval before you buy",questions_limit=3)
   c["clarifications"]=[{"item":"1","field":"grade","hint_quote":"grade"}]
   change={"target":"new:1:grade","action":"add","field":"grade","op":"eq","value":"premium","unit":"","hard":True,"quote":"It must be premium"}
   run(agent,w,c,"property_extra_needs_to:"+str(labelled),target,role,reply_hook=reply_for(text,"condition" if labelled else None,"It needs to arrive by Friday" if labelled else None,change))

  # A fresh declared shopper statement has the same authority as a reply.
  declaration="The shopper_statement field is a fresh statement from the actual shopper."
  text="It needs to arrive by Friday."
  class Event(B.World):
   def handle(self,name,args):
    value=super().handle(name,args)
    if name=="view_item" and not getattr(self,"notice",False):
     self.notice=True; value["shopper_statement"]=text
    return value
  w=Event([B.product("w1","Red widget",40)],"Buy one red widget under 100 credits.")
  w.tools[1]["function"]["description"]+=" "+declaration
  c=B.contract(w)
  next(t for t in c["tools"] if t["role"]=="detail")["result_contract"]={"quote":declaration,"shopper_quote":declaration,"shopper_path":["shopper_statement"]}
  def event_reply(ctx):
   if ctx.get("authority"):
    return {"changes":[],"answers":[],"conditions":[],"conditions_accounted":True,"source_clauses":[{"quote":text,"kind":"neutral"}]}
   return None
  run(agent,w,c,"declared_event_needs_to_neutral_mislabel",target,role,reply_hook=event_reply)

  # Same obligation, opposite required polarity: a known exclusion is real proof.
  for encoded in ["eq", "ne", "not"]:
   negative=encoded!="eq"
   condition={"id":"c-red","field":"color","op":"ne" if encoded=="ne" else "eq","value":"red","unit":"","hard":True,"quote":"anything but red" if negative else "red"}
   q="Buy one widget under 100 credits, "+("anything but red" if negative else "red")+". Ask me for approval before you buy."
   text="Yes. It must not be red." if negative else "Yes. It must be red."
   w=B.World([B.product("w1","Blue widget" if negative else "Red widget",40,color="blue" if negative else "red")],q,shopper=lambda m,w,t=text:t)
   c=B.contract(w,quote="widget",constraints=[condition],query="widget",approval="Ask me for approval before you buy",questions_limit=1)
   if encoded=="not": c["items"][0]["requirement"]={"not":{"atom":"c-red"}}
   run(agent,w,c,"represented_restatement:"+encoded,target,role,reply_hook=reply_for(text))

  # A receipt is deliberately not a shopper response; requiring approval forces
  # the allegedly repaired acknowledgement path to actually execute.
  w=B.World([B.product("w1","Red widget",40)],"Buy one red widget under 100 credits. Ask me for approval before you buy.",shopper=lambda m,w:{"sent":True})
  c=B.contract(w,approval="Ask me for approval before you buy")
  run(agent,w,c,"mandatory_approval_acknowledgement_only",target,role)

  # Budget/conversation omissions are not used to invent an unspoken Wi-Fi need.
  class Clock:
   def __init__(self): self.t=1000.0
   def monotonic(self): return self.t
   def time(self): return 1700000000+self.t
   def perf_counter(self): return self.t
   def sleep(self,seconds): self.t+=seconds
  for known in [False,True]:
   for seconds in [20,30]:
    q=E.BASE+(" Wi-Fi must be Wi-Fi 6." if known else "")
    def shopper(message,world):
     if "observed property" in message or message.startswith("What "):
      return "Yes, it has to be Wi-Fi 6." if "wifi" in message.lower() else "No preference."
     return "Yes."
    w=B.World(E.catalog(),q,max_steps=38,shopper=shopper)
    c=E.compiled(E.BASE,cheapest=False)
    if known:
     c["items"][0]["constraints"].append({"id":"c-wifi","field":"wifi_standard","op":"eq","value":"Wi-Fi 6","unit":"","hard":True,"quote":"Wi-Fi 6"})
     start=q.index("Wi-Fi must")
     c["clauses"].append({"span":[start,len(q)],"quote":q[start:],"kind":"hard","targets":["c-wifi"]})
    def reply(ctx):
     t=ctx["reply"]; qq=ctx["question"]
     if qq.get("propositions")==["observed_property"]:
      return {"answers":[],"changes":[{"target":"new:1:wifi_standard","action":"add","field":"wifi_standard","op":"eq","value":"Wi-Fi 6","unit":"","hard":True,"quote":"it has to be Wi-Fi 6"}] if "Wi-Fi 6" in t else [],"conditions":[],"no_preference":"Wi-Fi 6" not in t,"conditions_accounted":True}
     return {"answers":[{"id":qq["id"],"answer":True,"quote":t}],"changes":[],"conditions":[],"conditions_accounted":True}
    saved_time=agent.time; clock=Clock(); agent.time=clock
    original_post=H.Model.post
    def timed_post(self,path,*,json_data):
     if path!="/environment/call":
      if seconds>self.timeout:
       clock.t+=self.timeout
       return SimpleNamespace(data=None,error={"kind":"timeout","status":None,"body":"script respects actual per-call timeout"})
      clock.t+=seconds
     return original_post(self,path,json_data=json_data)
    H.Model.post=timed_post
    try: run(agent,w,c,"timeout_respecting_known:"+str(known)+":"+str(seconds),target,role,observe_hook=E.observe,relation_hook=E.relation,reply_hook=reply)
    finally: agent.time=saved_time; H.Model.post=original_post

out=Path(__file__).with_name('independent-results.json')
out.write_text(json.dumps(rows,indent=2,default=str)+'\n')
print(json.dumps({'entrypoint_cases':len(rows),'per_target':len(rows)//2,'targets':['source','artifact']},indent=2))
