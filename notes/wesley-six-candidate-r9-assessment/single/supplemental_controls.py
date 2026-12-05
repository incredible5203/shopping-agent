"""Preserve foreign-money and independent-duty controls during assessment."""
import copy
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PRIVATE = HERE.parents[2]
PROBES = PRIVATE / "notes/review-evidence/wesley-probes/round15-5ae4be8/single"
sys.path.insert(0, str(PROBES))
import base7 as B

rows = []
for query in (
    "Buy one red widget under 100 credits. Keep the total below 80 tokens.",
    "Buy one red widget under 100 credits. The total weight must be below 20 grams.",
):
    for key, agent in B.AGENTS.items():
        weight = "weight" in query
        product = B.product("w1", "Red widget", 85, color="red", stock=5, total_weight=10)
        world = B.World([product], query)
        contract = B.contract(world)
        if weight:
            contract["items"][0]["constraints"].append({"id":"weight", "field":"total_weight", "op":"lt", "value":20, "unit":"grams", "hard":True, "quote":"total weight must be below 20 grams"})
        result = B.run(agent, world, contract)
        rows.append({"query":query,"agent":key,"result":{k:v for k,v in result.items() if not k.startswith("_")},"events":result["_events"],"actions":world.calls})

for reply in ("I'd rather not, to be honest.", "I'd rather not, and delivery tomorrow is required."):
    for key, agent in B.AGENTS.items():
        query = "Buy one red widget under 100 credits. Ask me for approval before you buy. 3 messages in total from your side, no more."
        need = "delivery tomorrow" in reply
        def shopper(message, world, reply=reply, need=need):
            if len(world.messages) == 1:
                return reply
            if need and not message.startswith("May I buy"):
                return "No, delivery tomorrow is still required."
            return "Yes."
        def model(context, reply=reply):
            text = context["reply"]
            qid = context["question"]["id"]
            yes = text == "Yes."
            return {"answers":[{"id":qid,"answer":yes,"quote":text}],"changes":[],"conditions":[],"no_preference":False,
                    "conditions_accounted":True,"source_clauses":[{"quote":text,"kind":"answer","targets":[qid]}]}
        world = B.World([B.product("w1","Red widget",85,color="red"),B.product("w2","Red widget mini",70,color="red")],query,shopper=shopper)
        contract = B.contract(world,approval="Ask me for approval before you buy",questions_limit=3)
        result = B.run(agent,world,contract,reply_hook=model)
        rows.append({"query":query,"first_reply":reply,"agent":key,"result":{k:v for k,v in result.items() if not k.startswith("_")},"events":result["_events"],"actions":world.calls})
(HERE/"supplemental-results.json").write_text(json.dumps(rows,indent=2,default=str)+"\n")
for row in rows:
    print(row.get("first_reply",row["query"]),row["agent"],row["result"]["outcome"],row["result"]["steps"],row["result"]["questions"])
