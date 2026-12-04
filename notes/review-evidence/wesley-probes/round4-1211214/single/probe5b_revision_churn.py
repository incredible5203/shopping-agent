"""Probe 5b: re-reading a product whose stock key is not the built-in default bumps its revision,
erasing question-derived membership/value answers (agent.py:598-634 + 665-676)."""
from harness import *
from probe5_message_length import unknown_membership, UID
agent = load("single_probe_5b")
for stock_key in ("stock", "in_stock"):
    for limit in (None, 1):
        row = product(UID, "Red widget", 45, stock=None)
        row[stock_key] = 5
        def hook(context, stock_key=stock_key):
            obs = context["observation"]
            if isinstance(obs, dict) and "id" in obs:
                return {"records": [{"path": [], "id_path": ["id"], "title_path": ["title"], "category_path": ["category"], "attributes_path": ["attributes"], "price_path": ["price"], "stock_path": [stock_key], "currency_path": ["currency"]}]}
            return None
        world = World([row], "Buy one red widget under 100 credits." + (" At most 1 message." if limit else ""))
        result = run(agent, world, contract(world, questions_limit=limit), relation_hook=unknown_membership, observe_hook=hook)
        revisions = None
        print(f"stock_key={stock_key:9} limit={limit!s:4} -> {result['outcome'][:10]:10} questions={result['questions']} seq={result['calls']}")
