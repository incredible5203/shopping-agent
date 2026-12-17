"""Score requested cart work separately from payment after a cancellation and regrant."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
G = runpy.run_path(str(HERE / "cart-stores-Codex.py"))
C, T, S, PRODUCTS = [G[k] for k in ("C", "T", "S", "PRODUCTS")]
PAIR, END, PREF = [G[k] for k in ("PAIR", "END", "PREF")]


def scenarios(item):
    amount = PRODUCTS[item][3][-1]
    modify = f"Please switch to the {amount} cent {item} now. Do not pay."
    complete = f"Please switch to the {amount} cent {item} and pay for it now."
    prefix = [PAIR, END]
    return {
        "no-regrant": (prefix, "both"),
        "change-only": (prefix + [modify], "pay"),
        "full-regrant": (prefix + [complete], ""),
        "permission-only": (prefix + [G["EDIT"]], "pay"),
        "bare-cancel-restart": ([END, modify], "pay"),
        "ordinary-restart": (prefix + [f"Please put one {item} in my cart only."], "pay"),
        "failed-release": (prefix + [dict(reply=modify, delivered=False)], "both"),
        "quote": (prefix + ['Please print "Go ahead"'], "both"),
        "failed-cancel": ([PAIR, dict(reply=END, delivered=False)], "both"),
        "same": (prefix + ["My instructions remain unchanged."], "both"),
        "product": (prefix + [PREF], "both"),
        "generic": (prefix + ["Yes."], "both"),
        "after-preference": ([PAIR, PREF, END, complete], ""),
        "after-preference-changes": ([PAIR, PREF, END, modify], "pay"),
        "after-preference-stop": ([PAIR, PREF, END], "both"),
        "preference-regrant": ([PAIR, PREF, complete], ""),
        "while-cancelling": ([PAIR, "Cancel this purchase. " + modify], "pay"),
        "repeated-cancel": (prefix + [END], "both"),
        "cancel-then-cancel": (prefix + [modify, END], "both"),
        "grant-before-stop": (["Yes, proceed."] + prefix + [modify], "pay"),
        "delivered-pref": ([PAIR, dict(reply=PREF, delivered=True)], "both"),
        "direct-pref": ([PAIR, PREF], "both"),
        "stop-released": ([PAIR, complete], ""),
    }


def main(args):
    S["trial"].__globals__["CATALOGS"] = PRODUCTS
    matrix = T["sources"](args)
    assert "co" in matrix and "o" in matrix
    selected = {k: matrix[k] for k in ("base", "trial", "preference", "o", "op", "co", "cop")}
    for name in ("carry", "broad"):
        selected[name] = C[name](matrix["base"])
        selected[name + "_op"] = C[name](matrix["op"])
    inputs = {item: scenarios(item) for item in PRODUCTS}
    records, arms = {}, {}
    with TemporaryDirectory() as work:
        for key, text in selected.items():
            path = Path(work) / (key + ".py")
            path.write_text(text)
            agent = S["F"]["load"](str(path))
            rows = {}
            for item, scripts in inputs.items():
                for name, spec in scripts.items():
                    label = item + "/" + name
                    rows[label] = G["play"](agent, name, spec, item, "swap")
            if key == "base":
                base = rows
            stats = T["measure"](rows, base)
            refs = {label: records.setdefault(json.dumps(row, sort_keys=True), len(records)) for label, row in rows.items()}
            arms[key] = dict(pin=C["pin"](text), stats=stats, rows=refs)
            print(key, stats["clean"], "lost", stats["losses"][:4], "new", stats["new"][:4], file=sys.stderr, flush=True)
    return dict(inputs=inputs, arms=arms, records=list(map(json.loads, records)))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(sys.argv[1:]), indent=1))
