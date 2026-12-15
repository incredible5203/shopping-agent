"""Long race-form baskets on the R20 qualifying replica (test tooling).

The short basket world (``basket_world.py``) joins R16 goals whose invented stores hold a handful of listings, so a
three-goal basket ends in about 30 steps. Race 48's long baskets are not like that: ``sasu_v8`` used a median of 84
steps on four-item tasks, read 65 result pages and saw about 290 distinct listings, with searches counting about 77
results. This world keeps the replica's real catalogue, recorded search pages, real detail records and observed
shoppers, and joins several qualifying goals into one request:

* Goals: the qualifying goals whose correct ending is an order (decline-correct goals are left out), grouped so
  that every goal of a basket has its own aisle (the aisle of its labelled orders).
* Request: each goal's text without the shared message, step and decline sentences, joined, and one rule block:
  3 messages, 30 steps per item plus 8. Each goal keeps its own budget and pick sentences, so both are per item.
* Store: one replica world serves every tool over the shared catalogue, with the race-48 store variants by default
  (text records, wrapped observations, renamed contract, pacing shopper).
* Shopper: a message goes to the goal whose product it names (most words of the goal's product kind and aisle);
  that goal's own replica shopper answers, so its hidden needs can be revealed as in qualifying.
* Judge: each order line goes to the goal of its aisle; every goal must hold exactly one line, which that goal's
  replica judge (empirical labels, then validated rules) calls correct, and no line may be left over.

Usage (through fork_eval.py): --replica-basket N [--replica-variants race48_contract]
"""
from __future__ import annotations

import collections
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
import r20_replica_world as RW  # noqa: E402
from basket_world import _strip_rules  # noqa: E402


def _row(store, ident):
    entry = store.catalogue.get(ident) or {}
    return entry.get("row") or entry.get("row_from_detail") or entry.get("detail") or {}


def unit_count_for(tasks, k, part, store):
    """unit_counts: goal k's count, drawn per basket, goal and REPLICA_SHOPPER_SEED in RW.UNIT_COUNT_SHARES, then capped
    at the largest count for which a correct listing fits the goal's budget at the line's total (no goal is left
    without a correct answer; option (a) of fork_2's reply to fork_3's request). Without a budget the draw stands;
    with a budget and no priced correct listing the count is 1."""
    seed = RW.os.environ.get("REPLICA_SHOPPER_SEED", "0")
    draw = RW._unit_draw("unit_count", "+".join(tasks), k, seed) * sum(n for _, n in RW.UNIT_COUNT_SHARES)
    count = RW.UNIT_COUNT_SHARES[-1][0]
    for units, n in RW.UNIT_COUNT_SHARES:
        if draw < n:
            count = units
            break
        draw -= n
    labels = part.task.get("labels") or {}
    budget = (labels.get("rules") or {}).get("budget")
    if not isinstance(budget, (int, float)) or isinstance(budget, bool):
        return count
    correct = [json.loads(key)[0][0] for key, label in (labels.get("orders") or {}).items()
               if label.get("category") == "correct" and len(json.loads(key)) == 1]
    prices = [p for p in (_row(store, ident).get("price") for ident in correct) if isinstance(p, (int, float))]
    if not prices:
        return 1
    while count > 1 and not any(p * count <= budget for p in prices):
        count -= 1
    return count


def aisle_of(task_id, store=None):
    store = store or RW.Store.get()
    counts = collections.Counter()
    for key, label in (store.tasks[task_id]["labels"].get("orders") or {}).items():
        lines = json.loads(key)
        if len(lines) == 1:
            aisle = _row(store, lines[0][0]).get("aisle_name")
            if aisle:
                counts[aisle] += 3 if label.get("category") == "correct" else 1
    return counts.most_common(1)[0][0] if counts else None


def buyable(task_id, store=None):
    store = store or RW.Store.get()
    labels = store.tasks[task_id]["labels"]
    return (labels.get("decline") or {}).get("category") != "correct" and aisle_of(task_id, store) is not None


def long_baskets(size: int, store=None) -> list[list[str]]:
    store = store or RW.Store.get()
    pool = [t for t in sorted(store.tasks) if buyable(t, store)]
    groups = []
    while True:
        group = []
        for task in list(pool):
            if len(group) == size:
                break
            if aisle_of(task, store) not in {aisle_of(g, store) for g in group}:
                group.append(task)
                pool.remove(task)
        if len(group) < size:
            return groups
        groups.append(group)


def _words(text):
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z]+", str(text).lower()) if len(w) > 2}


def _reveal_text(reply, need):
    """Whether a reply is one of a held-back point's recorded reveal texts (its ``reveal`` or a key of ``reveals``)."""
    return str(reply) in (set(need.get("reveals") or {}) | {need.get("reveal") or ""}) - {""}


class ReplicaBasket(RW.ReplicaWorld):
    def __init__(self, tasks: list[str], variants=("race48_contract",), search: str = "observed"):
        steps = 30 * len(tasks) + 8
        super().__init__(tasks[0], search=search, variants=variants, max_steps=steps, message_limit=3)
        self.tasks = list(tasks)
        self.parts = [RW.ReplicaWorld(task, search=search, max_steps=steps, message_limit=3) for task in tasks]
        if "subject_shopper" in self.variants:
            for part in self.parts:
                part.shopper = RW.SubjectShopper(part.task, part.store.shopper_model)
        self.aisles = [aisle_of(task, self.store) for task in tasks]
        self.kinds = [_words(RW.L.GoalSpec.load(task).kind) | _words(aisle) for task, aisle in zip(tasks, self.aisles)]
        texts = [_strip_rules(part.task["goal_text"]) for part in self.parts]
        if "tied_budgets" in self.variants:
            texts = [f"For the {RW.L.GoalSpec.load(task).kind}: {text}" for task, text in zip(tasks, texts)]
        if "unit_counts" in self.variants:   # INVENTED wording; the races' request texts are not public
            self.unit_counts = [unit_count_for(self.tasks, k, part, self.store) for k, part in enumerate(self.parts)]
            texts = [text + (f" I need {n} of them." if n > 1 else "") for text, n in zip(texts, self.unit_counts)]
        body = " Also, ".join(texts)
        self.query = (f"I need {len(tasks)} things this time. {body} Total of 3 messages from your side, no more. "
                      f"Wrap up inside {steps} steps, otherwise it doesn't count. Nothing found? Just say so, and don't offer a substitute.")
        if "pacing_shopper" in self.variants:
            self.query += RW.PACING_REQUEST
        self.routed = []

    def part_for(self, text: str):
        said = _words(text)
        scores = [len(said & kind) for kind in self.kinds]
        best = max(range(len(self.parts)), key=lambda k: (scores[k], -k))
        if scores[best] == 0:
            touched = [k for k, part in enumerate(self.parts) if part.shopper.need_touched(text)[0] is not None]
            best = touched[0] if touched else 0
        return best

    def item_names(self):
        return [name for task in self.tasks for name in RW.item_names_of(task)]

    def _contact_customer(self, args):
        index = self.part_for(str(args.get("note_text") or ""))
        self.routed.append(self.tasks[index])
        self.shopper = self.parts[index].shopper
        before = len(self.shopper_log)
        out = super()._contact_customer(args)
        needs = list(self.parts[index].task.get("hidden_needs") or [])
        if ("not_followed" in self.variants and len(self.shopper_log) > before
                and (self.shopper_log[-1].get("kind") in ("generic", "subject_decoy")
                     or (self.shopper_log[-1].get("kind") == "recorded"
                         and not any(_reveal_text(self.replies[-1], need) for need in needs)))):
            text, at = str(args.get("note_text") or ""), len(self.messages) - 1
            reply = RW.CONFUSED_REPLIES[int(RW._unit_draw("not_followed", self.tasks[index], text, at) * len(RW.CONFUSED_REPLIES))
                                        % len(RW.CONFUSED_REPLIES)]
            self.replies[-1] = reply
            self.shopper_log[-1]["kind"] = "not_followed"
            out = {"value": reply}
        return out

    def hearing(self, k):
        """For goal k: its held-back points, and of them those a routed message named, led with, and heard revealed."""
        part = self.parts[k]
        needs = list(part.task.get("hidden_needs") or [])
        sent = [(i, text) for i, text in enumerate(self.messages) if i < len(self.routed) and self.routed[i] == self.tasks[k]]
        kinds = {row["message_index"]: row.get("kind") for row in self.shopper_log}
        asked, led, heard = set(), set(), set()
        for n, need in enumerate(needs):
            labels = [need.get("field", "")] + list(need.get("aliases") or [])
            for i, text in sent:
                if any(RW.names_property(text, label) for label in labels if label):
                    asked.add(n)
                    listed = RW.listed_properties(text)
                    if not listed or any(RW.names_property(listed[0], label) for label in labels if label):
                        led.add(n)
                    if kinds.get(i) == "hidden_need" or (i < len(self.replies) and _reveal_text(self.replies[i], need)):
                        heard.add(n)
        return {"points": len(needs), "asked": len(asked), "led": len(led), "heard": len(heard)}

    def basket_verdict(self) -> dict:
        out = {"tasks": self.tasks, "finished": bool(self.orders or self.declines), "declined": bool(self.declines),
               "ordered": bool(self.orders), "steps": len(self.calls), "messages": len(self.messages), "routed": self.routed}
        if not self.orders:
            out.update(items_covered=0, complete=False, extra_lines=0, parts=[], unjudged=0)
            return out
        order = self.orders[-1]
        assigned = {k: [] for k in range(len(self.parts))}
        extra = 0
        for line in order["lines"]:
            if int(line.get("how_many") or 0) <= 0:
                continue
            aisle = _row(self.store, line["id"]).get("aisle_name")
            k = next((k for k, a in enumerate(self.aisles) if a == aisle), None)
            if k is None:
                extra += 1
            else:
                assigned[k].append(line)
        parts = []
        for k, part in enumerate(self.parts):
            lines = assigned[k]
            if len(lines) != 1:
                parts.append({"task": part.task_id, "category": "missing" if not lines else "several lines"})
                continue
            want = self.unit_counts[k] if "unit_counts" in self.variants else None
            judged = [dict(line, how_many=1) for line in lines] if want is not None else lines   # labels are keyed at 1 unit
            part.orders = [{"lines": judged, "via": order.get("via"), "step": min(order["step"], part.max_steps),
                            "charged": sum((_row(self.store, l["id"]).get("price") or 0) * int(l.get("how_many") or 1) for l in lines)}]
            part.declines, part.finished, part.end_reason, part.termination_code = [], True, "finished", "placed_order"
            verdict = RW.judge(part)
            row = {"task": part.task_id, "category": verdict.category, "basis": getattr(verdict, "basis", "")}
            if want is not None:   # unit_counts only: the line holds exactly the units asked, and its total fits the budget
                held = sum(int(line.get("how_many") or 0) for line in lines)
                budget = ((part.task.get("labels") or {}).get("rules") or {}).get("budget")
                price = _row(self.store, lines[0]["id"]).get("price") or 0
                row.update(units=held, units_asked=want)
                if row["category"] == "correct" and held != want:
                    row.update(category="request_not_met", judged=verdict.category, unit_fault=f"{held} units, {want} asked")
                elif row["category"] == "correct" and isinstance(budget, (int, float)) and price * held > budget:
                    row.update(category="request_not_met", judged=verdict.category, unit_fault=f"line total {price * held} over the budget {budget}")
            if self.checkout_event and self.checkout_event["ground"] != "budget down":   # checkout_events only
                fault = RW.checkout_event_fault(self.checkout_event, lines, part.orders[0]["charged"],
                                                ((part.task.get("labels") or {}).get("rules") or {}).get("budget"))
                if fault:
                    row.update(category="request_not_met", judged=verdict.category, checkout_event=fault)
            if "ask_rule" in self.variants:
                row.update(self.hearing(k))
                if row["points"] and row["asked"] < row["points"] and row["category"] == "correct":
                    row.update(category="point_not_asked", judged=verdict.category)
            parts.append(row)
        complete = extra == 0 and all(p["category"] == "correct" for p in parts)
        out.update(items_covered=sum(len(v) == 1 for v in assigned.values()), extra_lines=extra, parts=parts,
                   complete=complete, unjudged=sum(p["category"] == "unjudged" for p in parts))
        if self.checkout_event:   # checkout_events only: the event, and a new limit read on the whole order
            whole = RW.checkout_event_fault(self.checkout_event, order["lines"], order.get("charged"), None) \
                if self.checkout_event["ground"] == "budget down" else None
            out.update(checkout_event={k: v for k, v in self.checkout_event.items() if k != "text"},
                       checkout_event_fault=whole, complete=complete and not whole)
        return out
