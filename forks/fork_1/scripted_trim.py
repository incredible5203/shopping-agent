"""Scripted offline episode: a helper removes an extra cart line through the store's remover.

No model, no network. A scripted planner puts two listings of the same requested
item into the trolley of an add/remove store (R16 ``put_in_trolley`` /
``take_from_trolley``) and then checks out. Before checkout the endgame trim
keeps one line per item; with F8 it drops the extra line through the remover
(``cart_step`` with an UNCART entry). The control has no remover path and
leaves both lines, so its checkout buys both.

Usage: python3 -I forks/fork_1/scripted_trim.py AGENT_PATH [AGENT_PATH ...]
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
import r16_live_worlds as r16  # noqa: E402

TASK = "t-20fcb00ff0"          # one dining set with bench seating, budget 7550 US cents
KEEP, EXTRA = "p-671bf57b28df", "p-b6dd62e3c22c"   # both bench seating, same aisle

BRIEF = {"items": [{"name": "dining room set", "shelf": "Dining Room Sets", "quantity": 1,
                    "musts": ["table feature: bench seating"]}],
         "budget": 15000, "budget_unit": "US cents", "budget_scope": "total", "in_stock_only": True, "pick": "any",
         "pick_measure": "", "messages": 3, "steps": 38, "lookups": [], "rules": [], "wishes": [], "ask_first": [],
         "process": [], "quiet_decline": True, "fits": [],
         "roles": {"search": "find_goods", "open": "detail_product", "offer": None, "compare": None,
                   "ask": "contact_customer", "cart": "put_in_trolley", "uncart": "take_from_trolley",
                   "cart_view": "trolley_contents", "buy": "settle_trolley", "refuse": "walk_away"},
         "search_words": {"tool": "find_goods", "field": "free_search_for", "args": {}},
         "buy_args": {}, "refuse_args": {}}
SHAPE = {"rows": "listings_set", "count": "count_count", "next": "further", "next_arg": "token_token",
         "price": "price", "stock": "stock_ok"}
OPENING = [[("find_goods", {"free_search_for": "dining room"})],
           [("detail_product", {"chosen_item_id": KEEP})],
           [("detail_product", {"chosen_item_id": EXTRA})]]


def next_calls(turn, world):
    """The scripted planner: search and read both listings, cart both, then check out."""
    if turn < len(OPENING):
        return OPENING[turn]
    held = {row["id"] for row in world.trolley}
    for ident in (KEEP, EXTRA):
        if ident not in held:
            return [("put_in_trolley", {"chosen_item_id": ident, "how_many": 1})]
    return [("settle_trolley", {})]


def responder(payload, proxy):
    text = json.dumps(payload.get("messages") or [])[:400]
    if payload.get("tools"):
        turn = proxy.__dict__.setdefault("turn", 0)
        proxy.turn = turn + 1
        calls = next_calls(turn, proxy.world)
        return r16.ToolCalls([r16.tool_call(n, a, f"s{turn}_{i}") for i, (n, a) in enumerate(calls)])
    if "shopping task ready" in text:
        return BRIEF
    if "gave back the result below" in text:
        return SHAPE
    if "final check before a shopping agent checks out" in text:
        return {"ok": True, "problems": [], "better": []}
    return {}


def main():
    for path in sys.argv[1:]:
        module = r16.load_engine("V", path=Path(path))
        world = r16.LiveWorld(TASK)
        removed = []
        original = module.Cairn.act

        def act(self, tool, args, _original=original):
            if tool == "take_from_trolley":
                removed.append({"step": self.step + 1, "args": args,
                                "stack": [f.name for f in traceback.extract_stack()[-6:-1]]})
            return _original(self, tool, args)
        module.Cairn.act = act

        class Late:   # the source builds its clients at import time; reach the harness proxy at call time
            def __getattr__(self, name, _module=module):
                return getattr(_module.ProxyClient(), name)
        module._llm = module._env = Late()
        module._llm_short.clear()
        run = r16.run_engine(module, world, responder, strict_models=False, watchdog=120)
        print(json.dumps({"agent": path, "verdict": run.verdict.category if run.verdict else None,
                          "orders": world.orders, "world_calls": [c.get("name") for c in world.calls],
                          "removals": removed, "error": run.error}, default=str))


if __name__ == "__main__":
    main()
