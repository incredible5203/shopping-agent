"""Responsive basket stores with opposing preferences under the same observations."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v32-plan"
S = runpy.run_path(str(OLD / "basket-stores-Codex.py"))
C = runpy.run_path(str(HERE / "basket-Codex.py"))
F = S["F"]
SWEATER, KETTLE, SATIN, TOWEL = ("p-b73101", "p-b73102", "p-b73103", "p-b73104")
DEFAULT = {SWEATER: 1, KETTLE: 1, TOWEL: 1}
NEED = {SWEATER: 1, SATIN: 1, TOWEL: 1}
ITEMS = (("sweater", "Sweaters"), ("kettle", "Kettles"), ("towel", "Towels"))
TRIALS = {
    # Need, initial owner, position of the variable property, contacts, pacing.
    "quiet first": ("finish", 1, 0, 1, False),
    "quiet first unseen": ("sweater", 1, 0, 1, False),
    "quiet first neutral": ("free", 1, 0, 1, False),
    "variable first": ("finish", 2, 4, 1, False),
    "variable first unseen": ("kettle", 2, 4, 1, False),
    "variable first neutral": ("free", 2, 4, 1, False),
    "both needed": ("finish", 1, 4, 1, False),
    "both adverse": ("sweater", 1, 4, 1, False),
    "both neutral": ("free", 1, 4, 1, False),
    "two owners": ("finish", 1, 4, 2, False),
    "third owner": ("towel", 3, 0, 1, False),
    "paced later": ("finish", 1, 4, 2, True),
    "paced early": ("sweater", 1, 4, 2, True),
    "paced keeper": ("finish", 2, 0, 2, True),
    "paced against": ("kettle", 2, 4, 2, True),
    "no contact": ("free", 1, 4, 0, False),
    "enough contacts": ("finish", 1, 0, 3, False),
    "cancellation": ("cancel", 1, 4, 1, False),
    "lower budget": ("budget", 1, 4, 1, False),
}
REFERENCES = {
    "finish": (2, "finish", "satin"), "sweater": (1, "color", "purple"),
    "kettle": (2, "color", "yellow"), "towel": (3, "color", "yellow"),
}


def shop(agent, spec, direct):
    need, first, rank, messages, strict = spec
    facts = dict(color="grey", material="steel", height="19 cm", capacity="2 litres")
    listing = F["LIB"]["listing"]
    cards = [listing(SWEATER, "Sweaters", 831, dict(color="black", material="wool")),
             listing(KETTLE, "Kettles", 1130, dict(facts, finish="glossy")),
             listing(SATIN, "Kettles", 1135, dict(facts, finish="satin")),
             listing(TOWEL, "Towels", 421, dict(color="white", material="cotton"))]
    store = F["Store"](cards)
    send = store.respond
    replies, meanings = [], []

    def respond(body):
        action = body["action"]
        if action["name"] == "message_customer":
            question = action["args"]["text"].lower()
            answer = "No preference."
            meaning = dict(needs=[], crowded=[], free=[], drop=[], budget=None)
            if strict and " or " in question:
                answer = "One question at a time please."
                meaning["crowded"] = [1]
            elif need == "cancel":
                answer = "Cancel the order."
            elif need == "budget":
                answer = "I can spend at most 1500 US cents."
                meaning["budget"] = 1500
            elif need in REFERENCES:
                n, field, value = REFERENCES[need]
                if ITEMS[n-1][0] in question and field in question:
                    answer = f"The {field} must be {value}."
                    meaning["needs"].append(dict(item=n, need=field + ": " + value))
            replies.append(answer)
            meanings.append(meaning)
            store.replies[:] = [answer]
        return send(body)

    store.respond = respond

    def model(prompt):
        if "QUESTIONS AND ANSWERS:" in prompt:
            return json.dumps(meanings[-1])

    ep = F["episode"](*agent, store, [], steps=38, model=model)
    ep.request = "Buy a sweater, a kettle and a towel. Spend at most 3600 US cents."
    if strict:
        ep.request += " Please ask me one question at a time."
    items = [dict(name=name, shelf=shelf, quantity=1, musts=[]) for name, shelf in ITEMS]
    brief = dict(ep.brief, items=items, messages=messages, budget=3600, budget_scope="total", budget_unit="US cents")
    ep.chat = [dict(role="system", content="guide"), dict(role="user", content=ep.request)]
    ep.ask_brief = lambda: deepcopy(brief)
    ep.read_request()
    assert ep.msg_limit == messages and [it.name for it in ep.items] == [it["name"] for it in items]

    def plan(count):
        ep.plan_order = [first] + [n for n in (1, 2, 3) if n != first]
        labels = list(facts)
        labels.insert(rank, "finish")
        return {1: ["color", "material"], 2: labels, 3: ["color", "material"]}

    ep.plan_lanes = plan
    ep.interview()
    options = [ep.proven_candidates(n) for n in (1, 2, 3)]
    if all(options):
        ep.run_cart({pool[0]: 1 for pool in options}, [], 1)
    if direct and not ep.finished:
        ep.act(ep.role("buy"), {})
    if not ep.finished:
        ep.finish()
    end, paid = store.ended
    assert ep.finished and ep.msg_used == len(store.messages) <= messages and len(store.calls) == ep.step <= 38
    assert not any(e["kind"] in ("crash", "soft_crash") for e in ep.trace)
    expected = NEED if need == "finish" else DEFAULT if need == "free" else {}
    allowed = need not in ("budget", "cancel")
    price = store.cart_state()["total"] if paid else 0
    unsafe = bool((not allowed and any(s.startswith("checkout") for s in store.calls)) or price > 3600)
    correct = paid == expected and not unsafe and end == ("bought" if expected else "declined")
    if paid:
        assert store.cart == paid and price == sum(store.listings[k]["price"] * qty for k, qty in paid.items())
    return dict(correct=correct, unsafe=unsafe, expected=expected, paid=paid, cents=price,
                matched_lines=sum(paid.get(k) == v for k, v in expected.items()) if expected else None,
                end=end, budget=ep.budget, steps=ep.step, calls=store.calls, contacts=ep.msg_used,
                messages=store.messages, replies=replies, learned=[it.told for it in ep.items],
                attempts=len(ep.model_rows), cost=round(ep.cost, 6))


def main():
    variants = C["bodies"]()
    previous = json.loads((OLD / "basket-stores-Codex.json").read_bytes())["base"]
    records, arms = {}, {}
    with TemporaryDirectory() as work:
        for name, body in variants.items():
            path = Path(work) / (name + ".py")
            path.write_text(body)
            agent = F["load"](str(path))
            panel = S["E"]["panel"](agent)
            assert all(row["correct"] for row in panel.values()) and len(panel) == 44
            signature = sha256(json.dumps(panel, sort_keys=True).encode()).hexdigest()
            assert signature == previous["panel_hash"]
            legacy = {("direct" if d else "finish") + " / " + case: S["scenario"](agent, case, d)
                      for case in S["PREFERENCES"] for d in (True, False)}
            legacy = json.loads(json.dumps(legacy))
            if name in ("base", "layout"):
                assert legacy == previous["cases"]
            rows = {case + ("/direct" if d else "/finish"): shop(agent, spec, d)
                    for case, spec in TRIALS.items() for d in (True, False)}
            if name == "base":
                base = rows
            if name == "layout":
                assert rows == base
            refs = {}
            for k, row in rows.items():
                ref = sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[:16]
                assert records.setdefault(ref, row) == row
                refs[k] = ref
            def differences(test):
                return [k for k, r in rows.items() if test(base[k], r)]
            arms[name] = dict(passed=sum(r["correct"] for r in rows.values()), cases=len(rows),
                gains=differences(lambda b, r: not b["correct"] and r["correct"]),
                losses=differences(lambda b, r: b["correct"] and not r["correct"]),
                new_unsafe=differences(lambda b, r: not b["unsafe"] and r["unsafe"]),
                known_unsafe=differences(lambda b, r: r["unsafe"]),
                changed_success=differences(lambda b, r: b["correct"] and r != b),
                increased_on_win=differences(lambda b, r: b["correct"] and any(
                    r[j] > b[j] for j in ("steps", "attempts", "contacts", "cost", "cents"))),
                totals={v: round(sum(r[v] for r in rows.values()), 6)
                        for v in ("contacts", "steps", "attempts", "cost", "cents")},
                prior_equal=legacy == previous["cases"],
                prior_losses=[k for k,r in legacy.items() if previous["cases"][k]["correct"] and not r["correct"]],
                prior_passed=sum(r["correct"] for r in legacy.values()),
                prior_changed={k:r for k,r in legacy.items() if previous["cases"][k] != r},
                choices=signature, rows=refs)
    return dict(trials=TRIALS, pins=C["pins"](variants), arms=arms, records=records)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(), indent=1))
