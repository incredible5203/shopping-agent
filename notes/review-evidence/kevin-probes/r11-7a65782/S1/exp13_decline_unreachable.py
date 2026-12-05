"""Every observed candidate is over budget; world has a decline tool; search is the
real top-k shape (no complete/total). prove_no_fit() (L3289-3297) needs exhaustive coverage
or an explicit shopper-authorised decline_scope, so S1 never declines."""
from common import *
for real in [False, True]:
    world = RecordedTF6World("normal")
    for p in world.products:
        p["variants"][0]["price"] = 600
    world.tools.append({"type": "function", "function": {"name": "decline", "description": "Decline the request when no product fits. Ends the session.",
                        "parameters": {"type": "object", "properties": {"reason": {"type": "string"}}, "required": ["reason"]}}})
    orig = world.handle
    def handle(name, args, orig=orig, real=real):
        if name == "decline":
            world.finished = True; world.orders.append({"sku": "DECLINE"}); return {"declined": True}
        v = orig(name, args)
        if real and name in {"search", "filter"}:
            for k in ("returned", "total", "complete"): v.pop(k, None)
        return v
    world.handle = handle
    def patch(proxy):
        o = proxy.output
        def output(payload):
            value = o(payload)
            ctx = json.loads(payload["messages"][-1]["content"])
            if "query" in ctx and "tools" in ctx:
                value["tools"].append({"name": "decline", "role": "decline", "args": {}, "paths": {}})
            return value
        proxy.output = output
    try:
        w, proxy, events = run_tf6("normal", world=world, patch_proxy=patch)
        summary(f"all over budget, real_topk={real}", w, proxy, events)
    except AssertionError as caught:
        print("fixture assertion", str(caught)[:300])
