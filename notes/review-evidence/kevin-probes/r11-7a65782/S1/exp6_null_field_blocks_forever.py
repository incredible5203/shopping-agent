"""One single.observe answer carries a JSON null for an empty optional list
("conversions": null) on the first and the repair call. extract() records
pending['evidence:...'] which nothing ever removes; commit() and prove_no_fit()
both require `not self.pending`, so the episode can never finish."""
from common import *
for target in [None, "inspect_cart", "view#3"]:
    def patch(proxy, target=target):
        orig = proxy.output
        seen = {"view": 0}
        def output(payload):
            value = orig(payload)
            ctx = json.loads(payload["messages"][-1]["content"])
            if "observation" in ctx and "tool" in ctx:
                name = ctx["tool"]["name"]
                if name == "view" and not ctx.get("previous_output"):
                    seen["view"] += 1
                tag = name + ("#%d" % seen["view"] if name == "view" else "")
                if target and tag == target:
                    value["conversions"] = None
            return value
        proxy.output = output
    world, proxy, events = run_tf6("normal", patch_proxy=patch)
    blocked = [e.get("fields") for e in events if e.get("reason") == "typed_extraction_unresolved"]
    summary(f"null list field on {target}", world, proxy, events)
    print("   typed_extraction_unresolved:", blocked)
