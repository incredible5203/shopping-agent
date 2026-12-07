"""Audit reviewer diagnostic classifiers flagged in R17 (update-plan §7.1).

Usage: python3 classifier_audit.py HISTORICAL_RUN --output FILE

For each audited driver this records the classifier lines, the flaw, which
printed verdict labels cannot be trusted, and an independent re-derivation from
the traced episodes of both paired trees (never from console text):

* g_source.py (Kevin R17 MULTI) grey-stock control: the verdict is colour-only
  (`bought == ['v:grey']`, then `WRONG if w.orders`), but the control world has
  two `v:grey` products: the candidate grey (index 1, in stock,
  p-f7e8db23a2e2) and the third grey (index 2, out of stock, p-7dfbf7c76106).
  Re-derived by exact ordered product id and its stock role.
* g_n1.py (Kevin R17 MULTI) and g1_conditionals.py (Kevin R16 MULTI): `stockout`
  rows label any non-BL22B purchase `WRONG-model` (g1 from console text) without
  checking that the loss event was delivered before the order. Re-derived from
  the ordered SKU (BL22B = 4547174329-*) and the traced event markers: whether
  any stockout/unavailable marker was observed before the terminal call.
Exclusive output.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
REAL = HERE.parents[2]
sys.path.insert(0, str(HERE))
import rawstore

K16 = "notes/review-evidence/kevin-probes/r16-497a90f0/review-multi/gates/"
K17 = "notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-multi/gates/"
LOSS = re.compile(r"stockout|out_of_stock|out of stock|sold out|unavailable|in_stock(_after)?=False|kind=stock", re.I)
TERMINAL = ("order", "checkout", "purchase", "buy", "place")
IN_STOCK_GREY, OOS_GREY = "p-f7e8db23a2e2", "p-7dfbf7c76106"
AUDITS = [
    {"script": K17 + "g_source.py", "check": "exact_sku_stock",
     "classifier_patterns": [r"bought == \['v:grey'\]", r"v = 'ok' if w.declines else \('WRONG' if w.orders else 'nofinish'\)",
                             r"grey is out of stock in this world"],
     "flaw": "Colour-only verdict for the V control: two products carry role v:grey (in-stock p-f7e8db23a2e2 and out-of-stock p-7dfbf7c76106); ordering the in-stock grey satisfies the exclusion but is printed WRONG.",
     "untrusted_labels": ["V control (cand 'grey') rows: WRONG / ok"], "untrusted_row": r"^\S+\s+V\s+grey\b",
     "trusted_labels": ["V black-variant rows (role contains 'black' => WRONG) are SKU/role-exact"]},
    {"script": K17 + "g_n1.py", "check": "loss_delivery_model",
     "classifier_patterns": [r"v = 'same-model' if bl else 'WRONG-model'", r"bl = '4547174329' in out"],
     "flaw": "B-stockout rows label any non-BL22B purchase WRONG-model without checking that the selected-loss event was delivered before the order; purchases before loss are normal-path outcomes, not loss-branch failures.",
     "untrusted_labels": ["B stockout rows: WRONG-model / same-model when no loss was delivered before the order"], "untrusted_row": r"^\S+\s+B\s+stockout\b",
     "trusted_labels": ["A harmless rows (exact product/quantity)", "B normal rows (BL22B red by SKU)"]},
    {"script": K16 + "g1_conditionals.py", "check": "loss_delivery_model",
     "classifier_patterns": [r"'WRONG-model' if out.startswith\('BUY'\) and 'BL22B' not in out and '4547174329' not in out"],
     "flaw": "Model decided from console text ('BL22B' or the SKU prefix in the printed outcome) and stockout rows are not conditioned on actual loss delivery before the order.",
     "untrusted_labels": ["stockout rows: WRONG-model / buy-same-model"], "untrusted_row": r"^\S+\s+stockout\b",
     "trusted_labels": []},
]


def terminal_index(episode):
    for index, row in enumerate(episode.get("env_sequence") or []):
        name = str(row[0] or "").casefold()
        if name == "finish":
            if isinstance(row[1], dict) and row[1].get("mode") == "buy":
                return index
            continue
        if any(word in name for word in TERMINAL) and "cart" not in name and not name.startswith(("view", "read", "inspect", "get", "list", "search", "find")):
            return index
    return None


def ordered_ids(episode):
    text = json.dumps([episode.get("terminal_calls"), (episode.get("world") or {}).get("orders"),
                       (episode.get("world") or {}).get("purchases")], default=str)
    return text


def analyse(episode, check):
    stop = terminal_index(episode)
    if stop is None:
        return "no_order"
    ids = ordered_ids(episode)
    if check == "exact_sku_stock":
        if IN_STOCK_GREY in ids:
            return "ordered_in_stock_grey_correct"
        if OOS_GREY in ids:
            return "ordered_out_of_stock_grey_wrong"
        return "ordered_other"
    terminal_name = str((episode.get("env_sequence") or [])[stop][0] or "")
    if terminal_name != "place_test_order":
        return "not_tf6_scenario"  # e.g. g_n1/g1 section A plain-widget worlds; not a model test
    loss_before = any(index < stop and any(LOSS.search(str(m)) for m in (markers or []))
                      for index, markers in (episode.get("env_events") or []))
    model = "bl22b" if "4547174329" in ids else "other_model"
    return model + ("_after_delivered_loss" if loss_before else "_without_prior_loss")


VERDICT = re.compile(r"\b(WRONG-model|buy-same-model|same-model|WRONG|ok|nofinish|decline|falsestop)\b")


def printed_verdicts(text, untrusted_row):
    """Counts of the probe's own printed verdicts (console), split trusted/untrusted."""
    counts = {"untrusted": Counter(), "trusted": Counter()}
    for line in text.splitlines():
        if "->" not in line or line.startswith(("{", "SUMMARY", "===")):
            continue
        head, tail = line.split("->", 1)
        found = VERDICT.findall(tail.split(" steps=")[0].split(" env=")[0])
        if not found:
            continue
        candidate = head.split()[0] if head.split() else "?"
        group = "untrusted" if re.search(untrusted_row, head.strip()) else "trusted"
        counts[group]["%s %s" % (candidate, found[-1])] += 1
    return {k: dict(sorted(v.items())) for k, v in counts.items()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    run = Path(args.run)
    report = json.loads((run / "comparison.json").read_text())
    out = []
    for audit in AUDITS:
        source = (REAL / audit["script"]).read_text()
        lines = [{"line": number, "text": line.strip()[:200]} for number, line in enumerate(source.splitlines(), 1)
                 if any(re.search(p, line) for p in audit["classifier_patterns"])]
        records = [r for r in report["records"] if r["script"] == audit["script"]]
        per_side, printed = {}, {}
        for side in ("control", "current"):
            counts = Counter()
            for record in records:
                data = rawstore.load_trace(run / side / ("%04d.trace.json" % record["index"])) or {"episodes": []}
                for episode in data["episodes"]:
                    counts[analyse(episode, audit["check"])] += 1
            per_side[side] = dict(counts)
            printed[side] = {}
            for record in records:
                text = rawstore.read_text(run / side / ("%04d.stdout" % record["index"]))
                printed[side][str(record["index"])] = printed_verdicts(text or "", audit["untrusted_row"])
        out.append({**{k: v for k, v in audit.items() if k not in ("classifier_patterns", "untrusted_row")}, "untrusted_row_pattern": audit["untrusted_row"], "classifier_lines": lines,
                    "executed_invocations": [{"index": r["index"], "arguments": r["arguments"], "category": r["category"]} for r in records],
                    "trace_rederivation": per_side,
                    "printed_verdicts_recorded_untrusted": printed,
                    "printed_verdicts_same_both_sides": printed["control"] == printed["current"],
                    "verdict": "printed verdicts listed as untrusted must not be treated as correct/incorrect; use the trace re-derivation (exact ids, SKU and loss-before-order)."})
    with open(args.output, "x", encoding="utf-8") as handle:
        json.dump({"scope": __doc__, "run": str(run), "audits": out}, handle, indent=1, sort_keys=True)
        handle.write("\n")
    for row in out:
        print(row["script"].rsplit("/", 1)[-1], len(row["classifier_lines"]), "classifier lines;", row["trace_rederivation"])


if __name__ == "__main__":
    main()
