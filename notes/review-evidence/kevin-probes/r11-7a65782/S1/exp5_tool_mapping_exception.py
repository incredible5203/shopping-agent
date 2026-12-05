"""The request model maps a tool slightly wrong (omits one path). configure() accepts
the contract (it never checks role descriptors against schemas), and the later
uncaught ValueError from arguments() aborts the whole episode (run_episode catch)."""
from common import *
cases = {
    "cart_add without sku path": lambda c: next(t for t in c["tools"] if t["role"] == "cart_add")["paths"].pop("sku"),
    "cart_view paths=list": lambda c: next(t for t in c["tools"] if t["role"] == "cart_view").update(paths=[]),
    "objective criteria as string": lambda c: c.update(objective={"mode": "none", "scope": "item", "criteria": ["price"], "quote": ""}),
}
for label, mutate in cases.items():
    def patch(proxy, mutate=mutate):
        orig = proxy.output
        def output(payload):
            value = orig(payload)
            ctx = json.loads(payload["messages"][-1]["content"])
            if "query" in ctx and "tools" in ctx:
                mutate(value)
            return value
        proxy.output = output
    try:
        world, proxy, events = run_tf6("normal", patch_proxy=patch)
    except AssertionError as caught:
        events = caught.args[0]
        print(label, ": team adapter assertion tripped; final event:", events[-1]); continue
    errors = [e for e in events if e.get("error_class")]
    summary(label, world, proxy, events)
    print("   episode error events:", errors[-1:] )
