"""Independent check of stock cancellation alternatives and unrelated original stops."""
from copy import deepcopy
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
H = runpy.run_path(str(HERE / "cart-regrant-Codex.py"))
G, S, C, T, PRODUCTS = [H[k] for k in ("G", "S", "C", "T", "PRODUCTS")]
F = S["F"]
ORIGINAL = S["CATALOGS"]
SUFFIXES = ["Research only.", "Cancel my order.", "Do not edit my basket or place the order.",
            "No cart changes or purchases.", "Leave the cart alone. Do not pay."]
DIALOGUES = {"initial": [], "prefer": [G["PREF"]], "unchanged": ["No changes."], "cancel": [G["END"]],
             "paired": [G["PAIR"]], "repeat": [G["PAIR"], G["END"]],
             "failed": [dict(reply=G["FULL"], delivered=False)], "full": [G["FULL"]],
             "plain grant": ["Yes, proceed."], "preference after cancellation": [G["END"], G["PREF"]]}


def nonstock(agent):
    result = {}
    for suffix in SUFFIXES:
        for name, replies in DIALOGUES.items():
            cards = [F["LIB"]["listing"](i, "Lamps", p, dict(color="ivory", material="brass"))
                     for i,p in zip([S["HELD"], S["OTHER"]], [1207,1309])]
            shop = F["Store"](cards, replies=deepcopy(replies))
            ep = F["episode"](*agent, shop, [], steps=22)
            ep.request = "Order a lamp. " + suffix
            ep.chat = [dict(role="system", content="guide"), dict(role="user", content=ep.request)]
            brief = dict(ep.brief, items=[dict(name="lamp", shelf="Lamps", quantity=1, musts=[])],
                         budget=3500, budget_unit="US cents", budget_scope="total", messages=len(replies))
            ep.ask_brief = lambda: deepcopy(brief)
            ep.read_request()
            assert ep.mandate == "stop" and not ep.order_events, (suffix, ep.mandate)
            states = [ep.mandate]
            for i, reply in enumerate(replies):
                assert ep.send([(1, "", G["NEXT"] if i else G["ASK"])], 1)
                states.append(ep.mandate)
            before = len(shop.calls)
            ep.run_cart({S["HELD"]: 1}, [], 1)
            ep.act(ep.role("buy"), {})
            if not ep.finished:
                ep.finish()
            assert ep.finished and shop.ended and not ep.cost and not ep.model_rows
            assert not ep.order_events and len(shop.calls) == ep.step and ep.left() >= 0
            assert len(shop.messages) == ep.msg_used == len(replies)
            paid = shop.ended[1]
            writes = [c for c in shop.calls[before:] if "=" in c]
            faults = []
            if name in ("full", "plain grant"):
                if not paid or not writes:
                    faults.append("missing permitted purchase")
            else:
                if writes:
                    faults.append("edit")
                if paid:
                    faults.append("charge")
            result[suffix + "/" + name] = dict(calls=shop.calls, states=states, contacts=ep.msg_used, paid=paid,
                steps=ep.step, cost=ep.cost, amount=1309 if S["OTHER"] in paid else 1207 if paid else 0, faults=faults)
    return result


def all_stores(agent, control):
    env = S["trial"].__globals__
    env.update(CATALOGS=ORIGINAL, ASK=S["ASK"], NEXT=S["NEXT"])
    data = T["replay"](agent, control)
    data["nonstock"] = nonstock(agent)
    env["CATALOGS"] = PRODUCTS
    fresh, changes = {}, {}
    for item in PRODUCTS:
        for name, spec in H["scenarios"](item).items():
            changes[item + "/" + name] = G["play"](agent, name, spec, item, "swap")
        for name, spec in G["scenarios"](item).items():
            for route in (("buy", "finish", "touch") if name == "paired-short" else ("buy", "finish", "touch", "swap")):
                fresh["/".join((item, name, route))] = G["play"](agent, name, spec, item, route)
    return dict(**data, stores=fresh, regrant=changes)


def run(path):
    return all_stores(F["load"](str(path)), path.stem == "base")


def main(root):
    control = C["source"]()
    revision = runpy.run_path(str(HERE / "revision-Codex.py"))
    paths = [root / (arm + ".py") for arm in ("base", "reop", "e", "rep", "p", "op")]
    for path in paths:
        expected = control
        if path.stem != "base":
            for key in path.stem:
                expected = revision["OPS"][key](expected)
        assert path.read_text() == expected and len(path.read_bytes()) < 900000
    summary = {}
    with ProcessPoolExecutor(max_workers=2) as pool:
        for path, data in zip(paths, pool.map(run, paths), strict=True):
            arm = path.stem
            if arm == "base":
                base = data
            stats = {k:T["measure"](v, base[k]) for k,v in data.items()}
            summary[arm] = dict(pin=C["pin"](path.read_text()), groups=stats)
            print(arm, [(k,v["clean"],len(v["new"]),len(v["losses"]),len(v["changed_success"])) for k,v in stats.items()],
                  file=sys.stderr, flush=True)
    return dict(suffixes=SUFFIXES, dialogues=DIALOGUES, results=summary)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])), indent=1))
