"""Shadow retry rules on a strict replay. Record exposure without suppressing an action."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "v24-paid"
PLAN = runpy.run_path(str(BASE / "diagnose-Codex.py"))
LIB = PLAN["LIB"]
PIN = PLAN["FORK"] / "agent_v24.py"
KEYS = """step msg_used version cart_at cart_lines cart_seen_at pending_write chosen choice_sent
checkout_permission checkout_quote_pending checkout_quote_checked checkout_stock_confirmed
checkout_pending checkout_stock_scopes checkout_stock_short spending_limits budget payment_receipt
process unavailable gone needs refused_at omitted prior_choices held gate_msgs""".split()


def snapshot(agent):
    return tuple(repr(getattr(agent, key, None)) for key in KEYS) + (agent.env.count, repr(agent.env.kept))


def trace(ep, disk, rows, clock):
    if clock == "provider":
        helper = LIB["timed_helper"]({24: PIN})
        last = rows[-1]
        helper["run"].__globals__["completed_at"] = [
            ep["wall_seconds"] - last["elapsed"] + r["elapsed"]
            - (last["response"]["created"] - r["response"]["created"]) for r in rows]
    else:
        helper = runpy.run_path(str(LIB["HELPER"]))
        helper["PATHS"][24] = PIN
    LIB["offline"].configure_world(helper, disk)
    mod = helper["module_for"](24)
    helper["run"].__globals__["module_for"] = lambda _: mod
    act, answer = mod.Loom.act, mod.Loom.answer_turn
    turns, causes = [], []

    def watch(self, name, args):
        failed, due, pending = self.failed_edits, bool(self.choice_due()), self.pending_write
        count = self.env.count
        result = act(self, name, args)
        if (result is None and self.env.count == count and not pending
                and sys._getframe(1).f_code.co_name == "carry_out"):
            if name == self.roles.get("cart") and due and self.failed_edits > failed:
                causes.append("choice")
            elif self.checkout_blocked:
                causes.append(self.checkout_blocked)
        return result

    def turn(self, content, calls):
        before, step, n = snapshot(self), self.step, self.loop_calls
        causes.clear()
        args = tuple((c["function"]["name"], c["function"]["arguments"]) for c in calls)
        edit_only = all(name in (self.roles.get("cart"), self.roles.get("buy")) for name, _ in args)
        result = answer(self, content, calls)
        turns.append(dict(n=n, old=step, new=self.step, cause=tuple(causes), args=args,
                          stationary=before == snapshot(self), state=before, edit_only=edit_only))
        return result

    mod.Loom.act, mod.Loom.answer_turn = watch, turn
    summary, actions = LIB["replay"](helper, 24, rows, ep)
    if summary.get("same") and actions == disk["calls"]:
        return turns
    return None


def inspect_cell(folder):
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    out = []
    for ep, disk, rows in PLAN["load"](folder):
        for clock in ("scaled", "provider"):
            turns = trace(ep, disk, rows, clock)
            if turns is not None:
                break
        else:
            raise ValueError(ep["task"])
        counts, first = Counter(), None
        for a, b in zip(turns, turns[1:]):
            if a["n"] + 1 != b["n"] or not (a["old"] == a["new"] == b["old"] == b["new"]):
                continue
            counts["unchanged_step"] += 1
            if a["state"] != b["state"] or not a["stationary"] or not b["stationary"]:
                continue
            counts["unchanged_state"] += 1
            if not a["cause"] or a["cause"] != b["cause"]:
                continue
            counts["local_hold"] += 1
            if a["args"] != b["args"]:
                continue
            counts["same_arguments"] += 1
            if a["edit_only"] and b["edit_only"]:
                counts["only_writes_or_buys"] += 1
                first = first or dict(turn=b["n"], step=b["new"], cause=b["cause"])
        calls = disk["canonical_calls"]
        writes = Counter(json.dumps(c, sort_keys=True) for c in calls if c["name"] == "put_quantity")
        buys = [i for i, c in enumerate(calls) if c["name"] == "submit_purchase"]
        repeated = len(buys) > 1 and len({json.dumps(calls[i], sort_keys=True) for i in buys}) == 1
        unchanged = repeated and not any(c["name"] == "put_quantity" for c in calls[buys[0]+1:buys[-1]])
        out.append(dict(cell=folder.name, task=ep["task"], correct=ep["verdict"]["correct"],
                        ordered=bool(ep["orders"]), clock=clock, repeated_writes=sum(n-1 for n in writes.values()),
                        repeated_checkout=repeated, no_write_between=unchanged, turns=len(turns),
                        pairs=counts, first=first))
    return out


if __name__ == "__main__":
    assert LIB["digest"](PIN) == PLAN["PLAN"]["HASHES"]["v24"]
    folders = [Path(sys.argv[1]) / f"{cell}-v24-s0" for cell in PLAN["PLAN"]["CELLS"]]
    with ProcessPoolExecutor(max_workers=4) as pool:
        out = [x for batch in pool.map(inspect_cell, folders) for x in batch]
    assert len(out) == 74 and sum(e["correct"] for e in out) == 52
    correct_orders = [e for e in out if e["ordered"] and e["correct"]]
    groups = {}
    for key in sorted({k for e in out for k in e["pairs"]}):
        matched = [e for e in out if key in e["pairs"]]
        groups[key] = dict(episodes=len(matched), credited=sum(e["correct"] for e in matched),
                           pairs=sum(e["pairs"][key] for e in matched))
    print(json.dumps(dict(episodes=len(out), turns=sum(e["turns"] for e in out),
                          credited_orders=len(correct_orders),
                          repeated_checkout=sum(e["repeated_checkout"] for e in correct_orders),
                          no_write_between=sum(e["no_write_between"] for e in correct_orders),
                          repeated_writes=sum(e["repeated_writes"] for e in correct_orders),
                          groups=groups, records=out), indent=2))
