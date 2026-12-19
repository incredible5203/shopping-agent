"""Independent event ordering and human dialogue annotations. Offline only."""
import csv
import hashlib
import json
import re
import runpy
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
Z = HERE.parents[3] / "winners/research/race58-2026-12-19"
archive = runpy.run_path(str(Z / "analyze.py"))
FILES = {
    "summary.json": "0f674975ee656201333e7caa7d04068152dcc7bb4d557f850763ced50371b5b6",
    "tasks.csv": "2927ef656a25d0675fa1ba6e15cde44a5dd8232375dfa60a45f2bcb5a2a0fc6e",
    "episodes.csv": "85ea6461b48741ee7d5c80d10ff2efc2a43b8e29eea44ec834363b179aba6a5e",
}

# Human coding, by frequency and archive order on ties. The digest covers
# the ordered strings AND their multiplicities. Never used by the agent.
UNCLEAR = {0, 1, 2, 3, 4, 6, 7, 8, 10, 12, 14, 15, 16, 17, 19, 20, 22, 32, 34, 38,
           42, 44, 47, 49, 51, 54, 69, 71}
SPLIT = {5, 23, 29, 33, 35, 37, 40, 41, 45, 48, 50, 52, 56, 62, 63, 65, 66, 67, 70,
         72, 83, 87, 89, 92, 100, 102, 115, 120}
SPECIFIC = {73, 74, 79, 85, 88, 90, 91, 93, 94, 95, 96, 97, 98, 101, 103, 104, 105,
            106, 107, 109, 110, 111, 112, 114, 116, 117, 118, 121, 122, 123, 125, 126, 127, 129}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def data():
    assert __debug__
    for name, sha in FILES.items():
        assert digest((Z / name).read_bytes()) == sha
    by_id = {i["url"].split("/")[-2]: i for i in csv.DictReader((Z / "episodes.csv").read_text().splitlines())}
    tasks = {i["task"]: i for i in csv.DictReader((Z / "tasks.csv").read_text().splitlines())}
    runs = [(by_id[b["episode_result_id"]], b) for b in archive["read"]("feedback")]
    assert len(by_id) == len(runs) == 792 and len(tasks) == 90
    return tasks, [(i, b) for i, b in runs if i["agent"] == "train"], list(by_id.values())


def unpack(c):
    obj = c["observation"]
    return next((obj[k] for k in ("nigeva", "gedo", "novu") if isinstance(obj, dict) and k in obj), obj)


def key(i):
    return i["world"], i["task"], i["validator"]


def annotate(runs):
    messages = Counter(st["shopper_message"] for _, b in runs for st in b["interaction"] if st["shopper_message"])
    ordered = messages.most_common()
    assert digest(json.dumps(ordered).encode()) == "f70761c3054f7108cc3189b7e64cae2b3d6a0d5ba6316c2e03d23e7a6e521bf8"
    assert len(SPLIT | UNCLEAR | SPECIFIC) == len(SPLIT) + len(UNCLEAR) + len(SPECIFIC)
    return {msg: "S" if x in SPLIT else "U" if x in UNCLEAR else "N" if x in SPECIFIC else "."
            for x, (msg, _) in enumerate(ordered)}


def next_question(b, labels):
    # Observable text pattern only. The internal list of attributes is private.
    msgs = [st for st in b["interaction"] if st["message"]]
    result = []
    for j, st in enumerate(msgs):
        tag = labels[st["shopper_message"]]
        src = re.fullmatch(r"What (.+?) would you like for the .+\?", st["message"])
        if tag not in ("S", "U") or not src or " or " not in src[1]:
            continue
        category = "last"
        if j + 1 < len(msgs):
            nxt = msgs[j + 1]
            form = re.fullmatch(r"What (.+?) would you like for the .+\?", nxt["message"])
            category = "total" if "order total is" in nxt["message"] else "other"
            if form:
                category = "list" if " or " in form[1] else "one"
                if form[1] == re.split(", | or ", src[1])[0]:
                    category = "first"
                category += "/" + labels[nxt["shopper_message"]]
        result.append(tag + "/" + category)
    return " ".join(result)


def trace(i, b, labels):
    assert b["query"] is None and b["termination_code"] == i["result"]
    basket, series, occasions = {}, "", []
    mark = archive["signature"]
    for st in b["interaction"]:
        step = st["step_index"]
        if st["message"]:
            msg = st["message"]
            if "order total is" in msg.lower():
                amount = int(re.fullmatch(r"The order total is (\d+) (?:usd-cents|US cents|cents)\.", msg)[1])
                occasions.append((step, "tell", mark(basket), amount))
                series += "T"
            else:
                series += labels[st["shopper_message"]]
        for c in st["calls"]:
            tool, o = c["tool_name"], unpack(c)
            if tool == "holdItem":
                basket[o["catalog_pid"]] = o["qty_total"]
            elif tool == "stash_selection":
                basket = {x["product_id_code"]: x["qty_total"] for x in o["current_selection"]}
            elif tool in ("addItem", "bagList"):
                basket = {x.get("ref", x.get("catalog_pid")): x.get("line_count", x.get("qty_total"))
                          for x in o["selection_items"]}
            else:
                continue
            occasions.append((step, "read" if tool == "bagList" else "write", mark(basket),
                              o.get("cart_amount_due", o.get("subtotal_total"))))
    assert json.dumps(mark(basket), separators=(",", ":")) == i["cart"]
    assert len(series) == int(i["messages"])
    assert series.count("T") <= 1
    tells = [j for j, a in enumerate(occasions) if a[1] == "tell"]
    chronology = "no disclosure"
    if tells:
        j, = tells
        _, _, before, value = occasions[j]
        later = occasions[j + 1:]
        earlier = occasions[:j]
        if any(a[1] == "write" for a in later):
            chronology = "later edit"
        elif later:
            last = later[-1]
            chronology = "different lines" if last[2] != before else "same" if last[3] == value else "changed"
        else:
            chronology = "no later read"
        if earlier and earlier[-1][2] == before and earlier[-1][3] is not None:
            prior = "same" if earlier[-1][3] == value else "different"
        else:
            prior = "no current observation"
    else:
        prior = "-"
    return dict(chat=series, after_list=next_question(b, labels), prior=prior, later=chronology, lines=len(mark(basket)),
                events=" ".join(f"{step}{kind[0]}{amount if amount is not None else '-'}"
                                for step, kind, _, amount in occasions))


def summarize(rows):
    declines = [r for r in rows if r["outcome"] == "declined"]
    return dict(n=len(rows), outcomes=Counter(r["outcome"] for r in rows),
                outcomes_by_lines={group: Counter(r["outcome"] for r in rows if test(r["lines"]))
                                   for group, test in [("empty", lambda v: not v), ("one", lambda v: v == 1),
                                                       ("several", lambda v: v > 1)]},
                declines_ever_nonempty=sum(r["seen"] for r in declines),
                declines_witness_match=sum(r["match"] for r in declines),
                prior=Counter(r["prior"] for r in rows),
                later=Counter(r["later"] for r in rows),
                later_declines=Counter(r["later"] for r in declines),
                messages=Counter("".join(r["chat"] for r in rows)),
                after_list=Counter(tag for r in rows for tag in r["after_list"].split()),
                dialogue={name: Counter(r["outcome"] for r in rows if test(r["chat"])) for name, test in [
                    ("any_split", lambda c: "S" in c), ("any_unclear", lambda c: "U" in c),
                    ("two_or_more_unclear", lambda c: c.count("U") >= 2),
                    ("any_specific", lambda c: "N" in c),
                    ("specific_after_difficulty", lambda c: re.search("[US].*N", c)),
                    ("no_questions", lambda c: not c.strip("T"))]},
                spain_win=Counter(r["outcome"] for r in rows if r["spain"] == "passed"),
                same_spain_win=Counter(r["outcome"] for r in rows if r["same_spain_win"]))


def main():
    for name, text in archive["analyze"]().items():
        assert digest(text.encode()) == FILES[name]
    tasks, runs, all_rows = data()
    labels = annotate(runs)
    other = {key(v): v for v in all_rows if v["agent"] == "SPAIN"}
    assert len(other) == len(runs) == len({key(i) for i, _ in runs}) == 180
    rows = []
    for i, b in runs:
        opp = other[key(i)]
        count = int(tasks[i["task"]]["field_passes"])
        rows.append(dict(world=i["world"][2:6], task=i["task"], episode=b["episode_result_id"],
                         field=count, outcome="declined" if i["result"] == "declined" else i["verdict"],
                         spain=opp["verdict"] if opp["result"] != "declined" else "declined",
                         same_spain_win=opp["verdict"] == "passed" and opp["cart"] == i["cart"],
                         seen=bool(json.loads(i["seen"])), match=i["same_last"] == "True",
                         **trace(i, b, labels)))
    rows.sort(key=lambda r: (r["task"], r["episode"]))
    with Path(sys.argv[1]).open("x") as out:
        writer = csv.DictWriter(out, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    groups = {w: [r for r in rows if r["world"] == w] for w in ("1db6", "8526", "e516")}
    groups.update(all=rows, field_positive=[r for r in rows if r["field"]],
                  frequent=[r for r in rows if r["field"] >= 284 * .60])
    stats = {}
    for group, subset in groups.items():
        panel = [tasks[k] for k in sorted({r["task"] for r in subset})]
        assert len(panel) * 2 == len(subset)
        stats[group] = dict(summarize(subset), tasks=len(panel),
                            spain_declined=sum(r["spain"] == "declined" for r in subset),
                            field_totals={k: sum(int(p[k]) for p in panel) for k in
                                          ("field_passes", "survivor_passes", "SPAIN", "train", "baby-v4", "Sonata")})
    print(json.dumps(stats, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
