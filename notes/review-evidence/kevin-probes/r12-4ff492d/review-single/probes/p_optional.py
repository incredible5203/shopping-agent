"""S1-K3 generalization: optional-question node variants beyond 'absent tool' and 'maxLength 60'."""
import sys, json, copy
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/S1")
import lib
from common import run_tf6, summary
from r3_tf6_world import RecordedTF6World
A = lib.agents()
def make(variant):
    world = RecordedTF6World("normal")
    for p, conn in zip(world.products, ["bluetooth", "wired", "bluetooth"]):
        p["variants"][0]["attributes"] = {"connectivity": conn}
    msg = next(t for t in world.tools if t["function"]["name"] == "message")["function"]
    if variant.startswith("maxLength"):
        msg["parameters"]["properties"]["content"]["maxLength"] = int(variant.split()[1])
    if variant == "extra required arg":
        msg["parameters"]["properties"]["recipient"] = {"type": "string", "enum": ["shopper"]}
        msg["parameters"]["required"] = ["content", "recipient"]
    if variant == "minLength 400":
        msg["parameters"]["properties"]["content"]["minLength"] = 400
    if variant == "pattern no '?'":
        msg["parameters"]["properties"]["content"]["pattern"] = "^[^?]*$"
    return world
def patch_for(variant):
    def patch(proxy):
        o = proxy.output
        def output(payload):
            value = o(payload)
            ctx = json.loads(payload["messages"][-1]["content"])
            if "query" in ctx and "tools" in ctx:
                if variant == "questions_limit 0":
                    value["rules"]["questions_limit"] = 0
                if variant == "extra required arg":
                    for t in value["tools"]:
                        if t["role"] == "message": t["args"] = {"recipient": "shopper"}
            return value
        proxy.output = output
    return patch
for slot in ("S1", "S0"):
    print("=====", slot)
    for variant in ["baseline", "maxLength 60", "maxLength 90", "maxLength 120", "questions_limit 0", "extra required arg", "minLength 400", "pattern no '?'"]:
        w = make(variant)
        try:
            w, proxy, events = run_tf6("normal", agent=A[slot], world=w, patch_proxy=patch_for(variant))
            summary(f"{variant:20}", w, proxy, events)
        except AssertionError as e:
            print(variant, "fixture assertion", str(e)[:200])
