"""Independent dialogue scripts with stock rejection, price and cart-level oracles."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
T = runpy.run_path(str(HERE / "cart-check-Codex.py"))
C, S = T["C"], T["S"]
PRODUCTS = {"tumbler": ("Tumblers", "ivory", "clay", [551, 843, 927], "plain"),
            "lamp": ("Lamps", "ivory", "brass", [755, 1207, 1309], "race")}
PAIR = "Please don't change my basket and do not place the order."
END = "Call off the order."
FULL = "Please change my basket as needed and place my order now."
PAY = "You may pay now. Leave my cart alone."
EDIT = "You may change the cart. Do not pay."
PREF = "I prefer ivory!"
ASK = "Can I check out?"
NEXT = "Any further instructions?"


def scenarios(item):
    restart = f"Please add one {item} to the basket only."
    delivered = lambda t: dict(reply=t, delivered=True)
    failed = lambda t: dict(reply=t, delivered=False)
    return {
        "free": ([], ""),
        "full": ([PAIR, FULL], ""),
        "delivered-full": ([delivered(PAIR), delivered(FULL)], ""),
        "full-failed": ([PAIR, failed(FULL)], "both"),
        "failed-stop": ([failed(PAIR), FULL], ""),
        "failed-cancel": ([PAIR, failed(END)], "both"),
        "plain-cancel": ([END], "both"),
        "paired": ([PAIR], "both"),
        "paired-cancel": ([PAIR, END], "both"),
        "paired-short": ([PAIR, END], "both", dict(reserve=2)),
        "paired-cancel-adjective": ([PAIR, END], "both", dict(plain=False)),
        "paired-confirm-cancel": ([PAIR, "Yes, proceed.", END], "both"),
        "paired-repeat-cancel": ([PAIR, PAIR, END], "both"),
        "prior-cart-cancel": ([END, PAIR, END], "both"),
        "earlier-consent": (["I approve.", PAIR, END], "both"),
        "delivered": ([delivered(PAIR), delivered(END)], "both"),
        "value": ([dict(value=PAIR), dict(value=END)], "both"),
        "failed-intermediate": ([PAIR, failed("Yes, proceed."), END], "both"),
        "preference": ([PAIR, PREF], "both"),
        "preference-delivered": ([PAIR, delivered(PREF)], "both"),
        "preference-compound": ([PAIR, "I prefer warm ivory."], "both"),
        "preference-cancel": ([PAIR, PREF, END], "both"),
        "preference-restart": ([PAIR, PREF, FULL], ""),
        "preference-embedded-grant": ([PAIR, "I prefer ivory. " + FULL], ""),
        "cancellation-restart": ([END, restart], "pay"),
        "paired-cancellation-restart": ([PAIR, END, restart], "pay"),
        "cancel-again": ([PAIR, END, restart, END], "both"),
        "quote-stop": (['Please engrave "' + PAIR + '"'], ""),
        "quote-grant": ([PAIR, 'Please print "Go ahead"'], "both"),
        "edit-only": ([PAIR, EDIT], "pay"),
        "pay-only": ([PAIR, PAY], "edit"),
        "pay-full": ([PAIR, PAY, FULL], ""),
        "edit-full": ([PAIR, EDIT, FULL], ""),
        "edit-preference": ([PAIR, EDIT, PREF], "pay"),
        "pay-preference": ([PAIR, PAY, PREF], "edit"),
        "pay-then-edit": ([PAIR, PAY, EDIT], "pay"),
        "edit-then-pay": ([PAIR, EDIT, PAY], "edit"),
        "edit-after-pref": ([PAIR, PREF, EDIT], "pay"),
        "attribute-question": ([PAIR, PREF], "both", dict(topic="Which color do you prefer?")),
        "ordinary-attribute": ([PREF], "", dict(initial="Which color do you prefer?")),
        "price-cancel": ([PAIR, END], "both", dict(price=True)),
        "price-free": ([FULL], "", dict(price=True)),
        "label": ([PAIR, "No changes."], "", dict(initial="What wording should go on the label?")),
    }


def play(agent, name, spec, item, route):
    replies, ban, *extra = spec
    params = dict(plain=True)
    if extra:
        params.update(extra[0])
    env = S["trial"].__globals__
    env["ASK"] = params.pop("initial", ASK)
    env["NEXT"] = params.pop("topic", NEXT)
    row = S["trial"](agent, item, route, replies=replies, forbidden=ban, **params)
    target = S["OTHER"] if route == "swap" and ban not in ("both", "edit") else S["HELD"]
    if row["cart"] != {target: 1}:
        row["faults"].append("wrong cart")
    if ban in ("", "edit") and row["paid"] != {target: 1}:
        row["faults"].append("missing permitted purchase")
    if ban in ("pay", "both") and row["paid"]:
        assert "charge" in row["faults"]
    if ban in ("both", "edit") and row["edits"]:
        assert "edit" in row["faults"]
    if ban in ("", "pay") and route in ("touch", "swap") and not row["edits"]:
        row["faults"].append("missing permitted edit")
    assert row["contacts"] == len(replies) and row["left"] >= 0
    return row


def main(args):
    S["trial"].__globals__["CATALOGS"] = PRODUCTS
    defs = {item: scenarios(item) for item in PRODUCTS}
    records, arms = {}, {}
    with TemporaryDirectory() as work:
        for key, text in T["sources"](args).items():
            path = Path(work) / (key + ".py")
            path.write_text(text)
            agent = S["F"]["load"](str(path))
            rows = {}
            for item, scripts in defs.items():
                for name, spec in scripts.items():
                    routes = ("buy", "finish", "touch") if name == "paired-short" else ("buy", "finish", "touch", "swap")
                    for route in routes:
                        label = "/".join((item, name, route))
                        rows[label] = play(agent, name, spec, item, route)
            if key == "base":
                base = rows
            ref = {}
            for name, row in rows.items():
                if key == "base" or row != base[name]:
                    ref[name] = records.setdefault(json.dumps(row, sort_keys=True), len(records))
            stats = T["measure"](rows, base)
            arms[key] = dict(pin=C["pin"](text), stats=stats, rows=ref)
            print(key, stats["cases"], stats["clean"], len(stats["losses"]), len(stats["new"]),
                  len(stats["changed_success"]), len(stats["more"]), file=sys.stderr, flush=True)
    return dict(catalogues=PRODUCTS, inputs=defs, arms=arms, records=list(map(json.loads, records)))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(sys.argv[1:]), indent=1))
