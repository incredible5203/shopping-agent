"""Probe 10: verbose but unconditional approvals containing 'if'/'but' (typical LLM-simulator style)."""
from harness import *

agent = load()
QUERY = "Buy one red widget under 100 credits. Ask me for approval before you buy. You may send at most 3 messages."
PRODUCTS = [product("w1", "Red widget", 45)]

for reply in ["Yes, go ahead and order it. Let me know if anything comes up!",
              "Sounds good, but please make sure it ships soon. Go ahead.",
              "Yes, please order it. I'd be happy if it arrives this week.",
              "Yes please, go ahead and buy it."]:
    for limit in (3, 1):
        world = World(PRODUCTS, QUERY, shopper=lambda m, w, reply=reply: reply if "May I" in m else "Yes.")
        result = run(agent, world, contract(world, approval="Ask me for approval before you buy", questions_limit=limit))
        print(f"limit={limit} reply={reply!r:70} -> {result['outcome']:10} q={result['questions']} msgs={[m[:70] for m in result['messages']]}")
