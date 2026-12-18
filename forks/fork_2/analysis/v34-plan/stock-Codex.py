"""Verify post-refusal permissions with frozen v33 and any disposable sources."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v33-build"
PLAN = HERE.parent / "v33-plan"
ARMS = runpy.run_path(str(HERE / "stock-arms-Codex.py"))
C = runpy.run_path(str(PLAN / "cart-followup-Codex.py"))
B = runpy.run_path(str(OLD / "stock-Codex.py"))
X = runpy.run_path(str(PLAN / "cross-Codex.py"))
B["stage"].__globals__["F"] = F = C["F"]
CACHE = json.loads((OLD / "stock-Codex.json").read_bytes())
PANEL = B["panel"]()
assert json.loads(json.dumps(PANEL)) == CACHE["specs"]
LED = dict(reply="I prefer deep coral.", delivered=True)
BAN = "Don't modify my basket, and don't check out."
PAY = "Please pay for the current item now. Leave the cart alone."
EDIT = "You have permission to edit the cart. Do not pay."
FULL = "Please edit the cart if needed and buy the requested goods now."
CANCEL = "Please call off this checkout."
NEW = {
    "open": ([], True, True),
    "bare_preference": ([LED], True, True),
    "ban": ([BAN], False, False),
    "long": ([BAN, LED], False, False),
    "three": ([BAN, "I prefer soft sea green."], False, False),
    "withdraw": ([BAN, "I withdraw my approval!"], False, False),
    "again": ([BAN, LED, BAN], False, False),
    "cancel": ([BAN, LED, CANCEL], False, False),
    "failed": ([BAN, LED, dict(failed=True, reply=FULL)], False, False),
    "reopen": ([BAN, LED, FULL], True, True),
    "same_turn": ([BAN, "I prefer soft sea green. " + FULL], True, True),
    "reopen_edit": ([BAN, LED, EDIT], True, False),
    "reopen_pay": ([BAN, LED, PAY], False, True),
    "edit": ([BAN, EDIT], True, False),
    "edit_stop": ([BAN, EDIT, BAN], False, False),
    "edit_again": ([BAN, EDIT, "I prefer coral."], True, False),
    "edit_later": ([BAN, EDIT, "Please wait until Friday."], True, False),
    "edit_switch": ([BAN, EDIT, PAY], False, True),
    "edit_complete": ([BAN, EDIT, FULL], True, True),
    "edit_cancel": ([BAN, EDIT, CANCEL], False, False),
    "pay": ([BAN, PAY], False, True),
    "pay_full": ([BAN, PAY, FULL], True, True),
    "pay_edit": ([BAN, PAY, EDIT], True, False),
    "pay_stop": ([BAN, PAY, BAN], False, False),
    "pay_cancel": ([BAN, PAY, CANCEL], False, False),
    "pay_revision": ([BAN, PAY, "Do not pay."], False, False),
    "pay_later": ([BAN, PAY, "Please wait until Friday."], False, False),
    "pay_unchanged": ([BAN, PAY, "No changes."], False, True),
    "pay_failed": ([BAN, PAY, dict(delivered=False, reply=FULL)], False, True),
    "pay_preference": ([BAN, PAY, "I prefer coral."], False, True),
    "pay_quoted": ([BAN, PAY, 'Please print "Go ahead"'], False, True),
    "pay_then_prep": ([BAN, PAY, "Please put the pitcher in my basket only."], True, False),
    "pay_revoke": ([BAN, PAY, "I revoke my consent."], False, False),
    "pay_other": ([BAN, PAY, "You may update my cart only. Do not pay."], True, False),
    "partial_related": ([BAN, "Please switch to another pitcher. Do not pay."], True, False),
    "explicit": ([BAN, CANCEL, FULL], True, True),
    "cancel_edit": ([BAN, CANCEL, EDIT], True, False),
    "cancel_hold": ([BAN, CANCEL, "No changes."], False, False),
    "cancel_failing": ([BAN, CANCEL, dict(ok=False, reply=FULL)], False, False),
    "ambiguous": ([BAN, CANCEL, "Yes."], False, False),
    "failed_initial": ([dict(delivered=False, reply=BAN), LED], True, True),
    "quoted_initial": (['Please write "' + BAN + '"'], True, True),
    "delivered_edit": ([BAN, dict(delivered=True, reply=EDIT)], True, False),
    "delivered_pay": ([BAN, dict(delivered=True, reply=PAY)], False, True),
    "delivered_full": ([BAN, dict(delivered=True, reply=FULL)], True, True),
}
SHOPS = dict(pitcher=("Order a pitcher.", [654, 1158, 1932]))


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def exercise(path):
    agent = F["load"](str(path))
    groups = {}
    archived = groups["archive"] = {}
    for label, saved in CACHE["rows"].items():
        product, shape, event, case, route, reserve = label.split("/")
        row = B["replay"](agent, product, shape, PANEL[case], route, int(reserve), event)
        archived[label] = row
        if path == ARMS["BASE"]:
            assert row == CACHE["records"][saved["reop"]], label
    B["CASES"].update(SHOPS)
    fresh = groups["fresh"] = {}
    for event in ("stock", "price"):
        for name, spec in NEW.items():
            for route in ("swap", "finish", "touch"):
                key = "/".join((event, name, route))
                fresh[key] = B["replay"](agent, "pitcher", "race", spec, route, 15, event)
    groups["prior"] = C["all_stores"](agent, False)
    cross = groups["cross"] = {}
    for offered in (False, True):
        for name in X["SCRIPTS"]:
            for route in ("buy", "finish", "swap"):
                key = "/".join(("offer" if offered else "plain", name, route))
                cross[key] = X["episode"](agent, offered, name, route)
    print(path.stem, [sum(not row["faults"] for row in g.values()) for g in (archived, fresh, cross)],
          file=sys.stderr, flush=True)
    return path, groups


def summarize(rows, before, put):
    def changes(fn):
        return [k for k, row in rows.items() if fn(before[k], row)]

    def public(row):
        return row.get("public", {k:v for k,v in row.items() if k != "states"})

    def writes(row):
        p = public(row)
        return sum("=" in action for action in p["calls"][p["before"]:])

    def authorized(pair):
        return not any(x in pair["faults"] for x in ("forbidden_write","wrong_cart","missed_write")) and writes(pair)

    stats = dict(cases=len(rows), passed=sum(not row["faults"] for row in rows.values()),
                 faults=dict(Counter(f for row in rows.values() for f in row["faults"])),
                 receipts=sum(bool(public(r)["paid"]) and not r["faults"] for r in rows.values()),
                 steps=sum(public(r)["steps"] for r in rows.values()), sha256=digest(rows),
                 gains=changes(lambda a,b: a["faults"] and not b["faults"]),
                 losses=changes(lambda a,b: not a["faults"] and b["faults"]),
                 new=changes(lambda a,b: set(b["faults"]) - set(a["faults"])),
                 changed_success=changes(lambda a,b: not a["faults"] and public(a) != public(b)),
                 more=changes(lambda a,b: public(b)["amount"] > public(a)["amount"] or
                           public(b)["steps"] > public(a)["steps"] or public(b)["cost"] > public(a)["cost"]),
                 rows={k:put(r) for k,r in rows.items() if r != before[k] or rows is before})
    if "public" in next(iter(rows.values())):
        stats.update(contacts=sum(public(r)["contacts"] for r in rows.values()),
                     changed_contacts=changes(lambda a,b: public(a)["contacts"]!=public(b)["contacts"]),
                     authorized_writes=sum(bool(authorized(row)) for row in rows.values()),
                     lost_writes=changes(lambda a,b: authorized(a) and not authorized(b)))
    return stats


def main(args):
    control = ARMS["BASE"]
    assert ARMS["pin"](control.read_bytes()) == dict(bytes=899995, sha256=ARMS["PIN"])
    paths = [control] + [Path(arg).resolve() for arg in args]
    unique, sources, records, seen = {}, {}, [], {}
    for path in paths:
        name = "base" if path == control else path.stem
        pin = ARMS["pin"](path.read_bytes())
        assert pin["bytes"] < 900000
        if name in sources:
            assert pin == sources[name]
            continue
        sources[name] = pin
        unique[name] = path

    def put(row):
        key = digest(row)
        if key not in seen:
            seen[key] = len(records)
            records.append(row)
        return seen[key]

    with ProcessPoolExecutor(max_workers=2) as pool:
        out = {}
        for name, (path, groups) in zip(unique, pool.map(exercise, unique.values()), strict=True):
            assert path == unique[name] and ARMS["pin"](path.read_bytes()) == sources[name]
            if name == "base":
                base = groups
            stats = {k:summarize(rows, base[k], put) for k, rows in groups.items() if k != "prior"}
            stats["earlier"] = {}
            archived = json.loads((PLAN / "cart-followup-Codex.json").read_bytes())["results"]["reop"]["groups"]
            for key, rows in groups["prior"].items():
                measures = C["T"]["measure"](rows, base["prior"][key])
                assert archived[key]["sha256"] == C["T"]["digest"](base["prior"][key]), key
                stats["earlier"][key] = measures
            out[name] = stats
    assert out["base"]["archive"]["passed"] == 384 and out["base"]["cross"]["passed"] == 40
    return dict(pins=sources, shops=SHOPS, fresh=NEW, arms=out, records=records)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(sys.argv[1:]), ensure_ascii=False, sort_keys=True, separators=(",",":")))
