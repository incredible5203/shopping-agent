"""Evaluate the immediate effect of one detail read on archived partial basket reviews."""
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


def trial(ep, disk, rows, policy):
    helper = runpy.run_path(str(LIB["HELPER"]))
    helper["PATHS"][24] = PIN
    LIB["offline"].configure_world(helper, disk)
    mod = helper["module_for"](24)
    helper["run"].__globals__["module_for"] = lambda _: mod
    review = mod.Loom.review_opened
    observed = []

    def observe(self, named, got):
        ids = [str(i) for i in mod._items((got or {}).get("open")) if str(i) in self.rows
               and str(i) not in self.opened and not self.sold_out(str(i))]
        missing = sorted(set(self.unheld_items()) - {mod._item_number(k) for k in named})
        if not (named and missing and ids):
            return review(self, named, got)
        key = self.category_key()
        owners = {}
        for ident in ids:
            label = str((self.rows[ident] or {}).get(key) or "")
            owners[ident] = [n for n, item in enumerate(self.items, 1) if label and self.owns(item, label)]
        record = dict(policy=policy, step=self.step, left=self.left(), tail=self.tail(),
                      finish_keep=self.finish_keep(), read_room=self.read_room(), compare_room=self.compare_room(),
                      named=sorted(named), missing=missing, owners=list(owners.values()))
        observed.append(record)
        if policy == "original":
            return review(self, named, got)
        selected = ids
        if policy == "uncovered":
            selected = []
            for n in missing:
                candidates = [i for i in ids if owners[i] == [n]]
                if candidates:
                    selected.append(candidates[0])
        before, step = set(self.full), self.step
        read = self.open_rows(selected) if selected else False
        record["store_actions"] = self.step - step
        record["new_details"] = [
            dict(owner=owners[i], id=i, attributes_met=self.line_proven(i, owners[i][0])
                 if len(owners[i]) == 1 else None) for i in sorted(set(self.full) - before)]
        # Reproduce what a naive expansion would request. Stop before any different model input.
        if read:
            got = self.audit_call()
            named = self.audit_fits(got)
        return got, named

    mod.Loom.review_opened = observe
    result, actions = LIB["replay"](helper, 24, rows, ep)
    entry, = observed
    entry.update(matched=result["matched_calls"], requests=len(rows), first_change=result.get("first_change"))
    if policy == "original":
        assert result["same"] and actions == disk["calls"]
    else:
        assert actions[:entry["step"]] == disk["calls"][:entry["step"]]
        assert result["first_change"] == result["matched_calls"] + 1
    return entry


if __name__ == "__main__":
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    assert LIB["digest"](PIN) == PLAN["PLAN"]["HASHES"]["v24"]
    out = []
    for case in PLAN["judge"].read(BASE / "causes-Codex.json")["cases"]:
        if not case["v24"]["partial_reviews"] or "+" not in case["task"]:
            continue
        folder = Path(sys.argv[1]) / (case["cell"] + "-v24-s0")
        ep, disk, rows = next(r for r in PLAN["load"](folder) if r[0]["task"] == case["task"])
        out.append(dict(cell=case["cell"], task=ep["task"], trials=[
            trial(ep, disk, rows, policy) for policy in ("original", "in_order", "uncovered")]))
    assert len(out) == 2
    print(json.dumps(out, indent=2))
