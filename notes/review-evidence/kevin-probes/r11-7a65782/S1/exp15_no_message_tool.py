"""World without a message tool (or with a message schema the generated text does not fit).
optional_question() is proposed whenever can_probe() (which never checks for a message tool)
and an observed field varies; ask() returns False without a step, and execute() breaks
(L3565) - the ready purchase is never attempted."""
from common import *
for variant in ["with message tool", "no message tool", "message maxLength 60"]:
    world = RecordedTF6World("normal")
    for p, conn in zip(world.products, ["bluetooth", "wired", "bluetooth"]):
        p["variants"][0]["attributes"] = {"connectivity": conn}
    if variant == "no message tool":
        world.tools = [t for t in world.tools if t["function"]["name"] != "message"]
    if variant == "message maxLength 60":
        next(t for t in world.tools if t["function"]["name"] == "message")["function"]["parameters"]["properties"]["content"]["maxLength"] = 60
    def patch(proxy, variant=variant):
        o = proxy.output
        def output(payload):
            value = o(payload)
            ctx = json.loads(payload["messages"][-1]["content"])
            if variant == "no message tool" and "query" in ctx and "tools" in ctx:
                value["tools"] = [t for t in value["tools"] if t["role"] != "message"]
            return value
        proxy.output = output
    w, proxy, events = run_tf6("normal", world=world, patch_proxy=patch)
    summary(variant, w, proxy, events)
