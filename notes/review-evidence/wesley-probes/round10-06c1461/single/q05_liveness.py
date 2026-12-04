"""Liveness: an unbindable listing, a transient search error, property non-answers, long titles under maxLength 200."""
from base7 import *
Q = "Buy one red widget under 100 credits. Ask me for approval before you buy."

print("--- 1. the observe model cannot bind w1's detail record (returns records:[]); w2 is normal")
def b1(which):
    w = World([product("w1", "Red widget", 40), product("w2", "Red widget deluxe", 45)], Q)
    def obs(ctx):
        o = ctx["observation"]
        if isinstance(o, dict) and o.get("id") == "w1":
            return {"records": []}
        return None
    return w, contract(w, approval="Ask me for approval before you buy"), {"observe_hook": obs}
both("w1 detail unbindable", b1)

print("--- 2. first search call returns {'error': 'temporarily unavailable'}; single.search proposes the same request phrase / nothing")
for proposal in ("same", "none"):
    def b2(which, proposal=proposal):
        class W(World):
            def handle(self, name, args):
                if name == "search" and not getattr(self, "failed", False):
                    self.failed = True
                    return {"error": "temporarily unavailable"}
                return super().handle(name, args)
        w = W([product("w1", "Red widget", 40)], Q)
        return w, contract(w, approval="Ask me for approval before you buy"), {}
    def hook(ctx, proposal=proposal):
        return {"searches": [{"item": "1", "tool": "search", "args": {"query": "red widget"}, "quote": "red widget", "source": "query", "path": None}]} if proposal == "same" else {"searches": []}
    H.Model.search_hook = staticmethod(hook)
    both(f"transient search error, refinement proposes {proposal}", b2)
H.Model.search_hook = None

print("--- 3. optional property question answered with a counter-question, then generic 'Yes, go ahead.' to every follow-up (no message limit)")
def b3(which):
    replies = iter(["What's the difference between them?", "I don't really know, which one would you pick?"])
    def shopper(m, w):
        return next(replies, "Yes, go ahead.") if ("requirement" in m or m.startswith("What")) else "Yes, go ahead."
    def hook(ctx):
        if ctx["question"].get("propositions") == ["observed_property"]:
            return {"answers": [], "changes": [], "conditions": [], "no_preference": False}
        return None
    w = World([product("w1", "Widget", 45, color="red"), product("w2", "Widget two", 50, color="blue")], "Buy one widget under 100 credits. Ask me for approval before you buy.", shopper=shopper)
    return w, contract(w, kind="widget", quote="widget", constraints=[], query="widget", approval="Ask me for approval before you buy"), {"reply_hook": hook}
r = both("property non-answer", b3)
for k, v in r.items(): print(f"   {k}: {len(v['messages'])} messages; distinct={len(set(v['messages']))}; first={v['messages'][:2]}")

print("--- 4. maxLength 200 message schema, 150-char title; relation abstains on membership (null) -> membership question")
LONG = "Red widget " + "with an extra long marketing title that keeps going " * 3
def b4(which):
    w = World([product("w1", LONG.strip(), 45)], Q, tools=plain_tools(message_limit=200), shopper=lambda m, w: "Yes.")
    def rel(ctx):
        raw = ctx["listing"]["raw"]
        return {"relations": [{"item": "1", "id": raw["id"], "sku": ctx["listing"]["sku"], "member": None, "preserved_qualifiers": True, "contradictions": [],
                               "evidence": [{"path": ["title"], "quote": raw["title"]}], "values": [], "bindings": []}]}
    return w, contract(w, approval="Ask me for approval before you buy"), {"relation_hook": rel}
r = both(f"membership question, title {len(LONG.strip())} chars, maxLength 200", b4, show_messages=True)
