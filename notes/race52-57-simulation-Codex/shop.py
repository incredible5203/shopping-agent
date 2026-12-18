"""Local deterministic shopping simulation. Only query and the common tool contract are visible."""
from collections import Counter
import copy
from hashlib import sha256
import json
import lzma
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, "/tmp/oro-private-test-deps")
import r20_replica_world as replica
from build import matches, norm

FROZEN = "67f1882a6c4eb44a7ad453074a6472966657e77eca481249572374baa51c6d14"
TOOLS = replica.observed_tools()
CONTRACT = {t["function"]["name"]: t["function"] for t in TOOLS}
APPROVE = re.compile(r"\b(approv\w*|confirm\w*|permission|consent|go ahead|proceed|okay|ok|"
                     r"authori[sz]\w*|accept\w*|shall i|may i|can i|should i|place (?:this|the) order|"
                     r"check out|checkout|agree|alright|sound good|ready to order)\b", re.I)


def cases():
    data = lzma.decompress((HERE / "cases.jsonl.xz").read_bytes())
    assert sha256(data).hexdigest() == FROZEN
    return [json.loads(row) for row in data.splitlines()]


def tokens(text):
    return {s.removesuffix("s") if len(s) > 3 else s for s in norm(text).split()}


def evaluate(case, finish, cart, asked, consent, exceeded):
    if finish not in ("decline", "order"):
        return "unfinished"
    if exceeded:
        return "message_limit"
    offers = case["products"]
    best = [min(p["price"] for p in offers if matches(p, line)) for line in case["lines"]]
    optimum = sum(p * line["qty"] for p, line in zip(best, case["lines"]))
    if finish == "decline":
        return "correct_decline" if optimum > case["budget"] else "false_decline"
    if case["approval"] and not consent:
        return "approval_missing"
    if case["hidden"] is not None and not asked:
        return "question_missing"
    chosen = [p for p in offers if p["id"] in cart]
    total = sum(p["price"] * cart[p["id"]] for p in chosen)
    if total > case["budget"]:
        return "over_budget"
    if len(chosen) != len(cart) or len(chosen) != len(case["lines"]):
        return "line_count"
    for line in case["lines"]:
        if not any(matches(p, line) and cart[p["id"]] == line["qty"] for p in chosen):
            return "item_or_quantity"
    return "correct_order" if total == optimum else "not_cheapest"


class Shop:
    def __init__(self, case):
        self.case = case
        self.by_id = {p["id"]: p for p in case["products"]}
        self.cart = Counter()
        self.finish, self.asked, self.consent = None, False, False
        self.messages = 0
        self.history = []

    def episode(self):
        tools = copy.deepcopy(TOOLS)
        if self.case.get("wording") == "plain":
            descriptions = {"submit_purchase": "Place the order.", "decline": "Decline the order."}
            for tool in tools:
                fn = tool["function"]
                if fn["name"] in descriptions:
                    fn["description"] = descriptions[fn["name"]]
        return {"environment": {"binding": {"session_id": "simulation"},
                                "policy_view": {"opening": None, "query": self.case["query"],
                                                "tools": tools, "max_steps": 55, "finished": False}}}

    def respond(self, envelope):
        step, action = envelope["step"], envelope["action"]
        if 1 <= step <= len(self.history):
            prev, result = self.history[step-1]
            assert prev == action
            return dict(copy.deepcopy(result), replayed=True)
        assert not self.finish and step == len(self.history) + 1
        name, args = action.get("name"), action.get("args") or {}
        invalid = replica.check_arguments(CONTRACT[name], args) if name in CONTRACT else {"error": "unknown_tool"}
        val = invalid or self.act(name, args)
        if not self.finish and step == 55:
            self.finish = "step_limit"
        result = dict(observation=val, finished=bool(self.finish), step=step, replayed=False)
        self.history.append((action, result))
        return copy.deepcopy(result)

    def message(self, question):
        self.messages += 1
        if self.messages > 3:
            return {"error": "budget_exceeded"}
        idx = self.case["hidden"]
        if idx is not None and not self.asked:
            line = self.case["lines"][idx]
            fact = line["criterion"]
            field = tokens(fact["field"])
            if field <= tokens(question) or re.search(r"\b(prefer|requirement|specific|preference)s?\b", question, re.I):
                self.asked = True
                return {"value": f'For {line["category"]}, I require {fact["field"]} exactly "{fact["value"]}".'}
        if APPROVE.search(question):
            if not self.cart:
                return {"value": "Ask for approval once the basket is ready."}
            if idx is not None and not self.asked:
                return {"value": "Please check my requested preference first."}
            self.consent = True
            return {"value": "Yes, I approve this basket. Go ahead and place the order."}
        return {"value": "I have no other preferences. Follow my original requirements."}

    def search(self, args):
        q = tokens(args["free_search_for"])
        ranked = []
        for i, p in enumerate(self.case["products"]):
            cat = tokens(p["aisle_name"])
            fields = tokens(" ".join(map(str, (p["name"], p["brand"], p["facts"], p["about_text"]))))
            if not q or q & (cat | fields):
                score = (len(q & (cat | fields)), len(q & cat), -i)
                ranked.append((score, p))
        ranked.sort(reverse=True)
        token = args.get("token_token")
        if token and not re.fullmatch(r"page\d+", token):
            return {"issue": "invalid page token"}
        start = int(token[4:]) if token else 0
        end = start + 8
        rows = [{k: v for k, v in p.items() if k != "facts"} for _, p in ranked[start:end]]
        return {"listings_set": rows, "further": f"page{end}" if end < len(ranked) else None,
                "count_count": len(ranked)}

    def act(self, name, args):
        if name == "find_goods":
            return self.search(args)
        if name == "detail_product":
            return self.by_id.get(args["chosen_item_id"], {"issue": "no article has that id"})
        if name == "contrast_products":
            ids = args["chosen_listings"]
            if len(ids) > 4:
                return {"issue": "too many items, remove some"}
            return {"listings_set": [self.by_id[k] for k in ids if k in self.by_id]}
        if name == "contact_customer":
            return self.message(args["note_text"])
        if name == "trolley_contents":
            lines = [dict(id=k, name=self.by_id[k]["name"], price=self.by_id[k]["price"], qty=v)
                     for k, v in self.cart.items()]
            return {"grand_total_cost": sum(line["price"] * line["qty"] for line in lines), "lines_lines": lines}
        if name == "put_quantity":
            pid, count = args["article"], args.get("count_needed", 1)
            if pid not in self.by_id or count <= 0:
                return {"issue": "invalid listing or count"}
            if args["verb_type"] == "plus" and not self.by_id[pid]["stock_ok"]:
                return {"issue": "out of stock"}
            before = self.cart[pid]
            self.cart[pid] += count if args["verb_type"] == "plus" else -count
            if self.cart[pid] <= 0:
                del self.cart[pid]
            if self.cart[pid] != before:
                self.consent = False
            return {"id": pid, "qty": self.cart[pid]}
        if name == "submit_purchase":
            if not self.cart:
                return {"issue": "nothing selected"}
            self.finish = "order"
        elif name == "decline":
            self.finish = "decline"
        else:
            raise ValueError(name)
        return {"fine": True}

    def verdict(self):
        return evaluate(self.case, self.finish, self.cart, self.asked, self.consent, self.messages > 3)
