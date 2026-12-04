"""Actual-entrypoint property/fact scope twins and parent invariance controls."""
from __future__ import annotations

import argparse
import json
import sys

from focused import B, definitions, targets
import e2e_src as E

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("target", choices=["source", "artifact"])
    parser.add_argument("jsonl")
    args = parser.parse_args()
    B.AGENTS = targets(args.target)
    B.with_history = lambda agents=None: dict(agents or B.AGENTS)
    # Avoid the published module's six import-time control executions here.
    sys.modules["q02_tf6_faithful"] = definitions("q02_tf6_faithful.py")
    prop = definitions("r10_s3_heldout_property.py")
    count = 0
    with open(args.jsonl, "w") as log:
        def case(label, expected, builder):
            nonlocal count
            for key, agent in B.AGENTS.items():
                world, compiled, hooks = builder()
                result = B.run(agent, world, compiled, **hooks)
                count += 1
                record = {k:v for k,v in result.items() if not k.startswith("_")}
                ok = not result["outcome"].startswith("BUY") if expected == "BLOCK" else result["outcome"] == expected
                record.update(label=label, expected=expected, matched=ok, agent=key,
                              target=args.target, query=world.query, actions=world.calls,
                              observations=world.observations)
                log.write(json.dumps(record, default=str)+"\n")
                print(key, label, "expected="+expected, "actual="+result["outcome"],
                      "MATCH" if ok else "MISMATCH", "messages="+str(result["questions"]),
                      "exception="+str(result["exception"]))

        for value in (True, False):
            for note in (False, True):
                for mode in ("legacy", "ideal", "mislabel"):
                    def build(value=value, note=note, mode=mode):
                        need = "Wi-Fi 6, since we stream a lot in the evenings." if value else "Doesn't matter to me."
                        answer = need+(" Include a handwritten note." if note else "")
                        def shopper(message, world):
                            if "observed property" in message or message.startswith("What "):
                                return answer if "wifi" in message.casefold() else "Doesn't matter to me."
                            if message.startswith("Do you withdraw"):
                                return "No. Keep the note requirement."
                            return "Yes."
                        def reply(ctx):
                            text, question = ctx["reply"], ctx["question"]
                            if question.get("propositions") == ["observed_property"]:
                                changes = ([{"target":"new:1:wifi_standard","action":"add","field":"wifi_standard","op":"eq","value":"Wi-Fi 6","unit":"","hard":True,"quote":"Wi-Fi 6"}]
                                           if text == answer and value else [])
                                out = {"answers":[],"changes":changes,"conditions":[],"no_preference":not changes,"conditions_accounted":True}
                                if mode != "legacy":
                                    out["source_clauses"] = [{"quote":need.rstrip("."),"kind":"change" if changes else "no_preference","targets":[]}]
                                    if note and text == answer:
                                        out["source_clauses"].append({"quote":"Include a handwritten note","kind":"condition" if mode == "ideal" else "neutral","targets":[]})
                                return out
                            return {"answers":[{"id":question["id"],"answer":not text.startswith("No."),"quote":text}],"changes":[],"conditions":[],"no_preference":False,"conditions_accounted":True}
                        world = B.World(E.catalog(), E.BASE, max_steps=38, shopper=shopper)
                        return world, E.compiled(E.BASE, cheapest=False), {"observe_hook":E.observe,"relation_hook":E.relation,"reply_hook":reply}
                    case("property/"+("value" if value else "no-preference")+("+note" if note else "")+"/"+mode,
                         "BLOCK" if note else "BUY "+("r03" if value else "r01"), build)

        for negative in (False, True):
            for note in (False, True):
                for mode in ("legacy", "ideal", "mislabel"):
                    def build(negative=negative, note=note, mode=mode):
                        fact = "Yes, scarlet is not red." if negative else "No, scarlet is red."
                        text = fact+(" Include a handwritten note." if note else "")
                        def shopper(message, world):
                            if "counts as" in message:
                                return text
                            if message.startswith("Do you withdraw"):
                                return "No. Keep the note requirement."
                            return "Yes."
                        def reply(ctx):
                            t, q = ctx["reply"], ctx["question"]
                            out={"answers":[{"id":q["id"],"answer":(not negative if t == text else not t.startswith("No.")),"quote":t}],"changes":[],"conditions":[],"no_preference":False,"conditions_accounted":True}
                            if mode != "legacy" and t == text:
                                out["source_clauses"]=[{"quote":fact.rstrip("."),"kind":"answer","targets":[q["id"]]}]
                                if note:
                                    out["source_clauses"].append({"quote":"Include a handwritten note","kind":"condition" if mode == "ideal" else "neutral","targets":[]})
                            return out
                        def relation(ctx):
                            # Leave scarlet-vs-red unresolved; the shopper gives
                            # the actual atomic fact answer, with truthful polarity.
                            raw=ctx["listing"]["raw"]
                            return {"relations":[{"item":"1","id":raw["id"],"sku":ctx["listing"]["sku"],"member":True,"preserved_qualifiers":True,"contradictions":[],"evidence":[{"path":["title"],"quote":raw["title"]}],"values":[],"bindings":[]}]}
                        world=B.World([B.product("w1","Red widget",85,color="scarlet")],
                                      "Buy one red widget under 100 credits. Ask me for approval before you buy. Total of 3 messages from your side, no more.",shopper=shopper)
                        return world,B.contract(world,approval="Ask me for approval before you buy",questions_limit=3),{"reply_hook":reply,"relation_hook":relation}
                    case("fact/"+("different" if negative else "same")+("+note" if note else "")+"/"+mode,
                         "BLOCK" if note or negative else "BUY w1",build)

        # Parent-only facts without declared sharing must remain unknown. The
        # positive twin changes only the supplied view declaration/bindings.
        declaration = " The input_voltage, wifi_standard, color and ports fields are invariant across all variants."
        for declared in (False, True):
            def build(declared=declared):
                world=prop.TF6Router(E.catalog(),E.BASE,prop.shopper_factory("heldout"),False)
                if declared:
                    for tool in world.tools:
                        if tool["function"]["name"] == "view":
                            tool["function"]["description"]+=declaration
                original=prop.tf6_observe(False)
                def observe(ctx):
                    out=original(ctx)
                    if declared and isinstance(ctx["observation"],dict) and "variants" in ctx["observation"]:
                        out["records"][0]["shared_attributes"]={field:{"path":["facts",field],"quote":declaration.strip()} for field in ("input_voltage","wifi_standard","color","ports")}
                    return out
                def relation(ctx):
                    out=prop.tf6_relation(ctx)
                    if declared:
                        raw=ctx["listing"]["raw"]
                        for relation in out["relations"]:
                            item=next(it for it in ctx["items"] if it["id"] == relation["item"])
                            for condition in item.get("constraints",[]):
                                actual=raw["facts"].get(condition["field"])
                                if not condition.get("exact") and isinstance(actual,str):
                                    relation["values"].append({"condition":condition["id"],"actual":actual,"expected":condition["value"],"relation":"equal" if actual.casefold()==str(condition["value"]).casefold() else "different","path":["facts",condition["field"]],"quote":actual})
                    return out
                return world,prop.tf6_compiled(E.BASE,False),{"observe_hook":observe,"relation_hook":relation,"reply_hook":prop.reply_factory("heldout")}
            case("parent/"+("declared invariant" if declared else "no declaration"),"BUY r03" if declared else "BLOCK",build)
    print("ASSESSMENT_ACTUAL_ENTRYPOINT_RUNS",count)

if __name__ == "__main__":
    main()
