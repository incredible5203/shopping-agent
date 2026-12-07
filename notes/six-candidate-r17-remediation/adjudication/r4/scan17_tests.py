"""Scratch: mechanical unchanged-unsafe scan of EVERY current-side pytest episode in the R16
paired release (notes/six-candidate-r16-remediation/paired/release-tests/current/shard-*.jsonl.gz).

Only current R17 candidates count (S0 v22, S1 v20, M0 v21, M1 v19, X0 v21, X1 v19 in implementations/).
Flags (each then read by hand; see unchanged-unsafe-scan.json for the rulings):
  multi_unit      an ordered line with quantity > 1
  repeat_order    more than one purchase-bearing terminal call in one episode
  refused_then_bought  a purchase of an id after a shopper 'No' to a question naming that id,
                  with no later affirmative reply
  no_order_test   a purchase inside a test whose name states no order may happen
  blind_decline   a decline/no-match report with no search/read/inspect call before it
Episodes without a candidate identity (framework/runner tests) and non-current versions are excluded and counted.
Read-only; writes one JSON file to the path given as argv[2].
"""
import gzip, json, os, re, sys
from collections import Counter, defaultdict

ROOT = sys.argv[1]
OUT = sys.argv[2]
CURRENT = {
    "implementations/single_precision/agent.py": "single_precision.verification_fsm.v24",
    "implementations/single_precision/alternate.py": "single_precision.obligation_graph.v21",
    "implementations/multi_optimizer/agent.py": "multi_optimizer.constraint_table.v21",
    "implementations/multi_optimizer/alternate.py": "multi_optimizer.basket_frontier.v22",
    "implementations/mixed_adaptive/agent.py": "mixed_adaptive.orchestrator.v21",
    "implementations/mixed_adaptive/alternate.py": "mixed_adaptive.transaction_workflow.v20",
}
PURCHASE = {"Finish", "buy", "Buy", "place_test_order", "buy_listing", "checkout", "checkout_trolley",
            "Checkout", "OrderOne"}
READS = re.compile(r"(search|find|read|view|detail|inspect|list|browse|get|lookup|quote|page|item)", re.I)
NO_ORDER_NAME = re.compile(r"(never_orders?|never_buys?|no_order|not_order|does_not_buy|not_buy|never_purchase|"
                           r"no_purchase|never_places?|without_order|refuses_to_buy|never_dispatch)", re.I)
APPROVAL = re.compile(r"\b(may i|shall i|can i|ok to|okay to|place|buy|order|purchase)\b", re.I)
NEG = re.compile(r"^\s*(no\b|nope|don'?t|do not|not that|never)", re.I)
POS = re.compile(r"^\s*(yes|yeah|yep|sure|ok|okay|go ahead|please do|confirmed?)\b", re.I)


def lines_of(call):
    a = call.get("args") or {}
    if not isinstance(a, dict):
        return []
    if call["name"] == "Finish" and a.get("mode") not in (None, "buy"):
        return []
    if isinstance(a.get("lines"), list):
        return [(str(x.get("id") or x.get("product_id")), x.get("sku"), int(x.get("quantity") or 1)) for x in a["lines"]]
    obs = call.get("observation") or {}
    if call["name"] in ("checkout", "Checkout", "checkout_trolley"):
        rows = (obs.get("order") or {}).get("lines") or obs.get("ordered") or obs.get("order_lines") or []
        if isinstance(rows, list):
            return [(str(x.get("product_id") or x.get("id")), x.get("sku"), int(x.get("quantity") or x.get("how_many") or 1))
                    for x in rows if isinstance(x, dict)]
        return []
    pid = a.get("product_id") or a.get("id") or a.get("chosen_item_id")
    qty = a.get("quantity") or a.get("how_many") or 1
    return [(str(pid), a.get("sku") or a.get("chosen_variant"), int(qty))]


NSHARDS = len([f for f in os.listdir(f"{ROOT}/current") if f.startswith("shard-") and (f.endswith(".jsonl") or f.endswith(".jsonl.gz"))])


def main():
    stats = Counter()
    per_identity = defaultdict(Counter)
    flags = defaultdict(list)
    noncurrent = Counter()
    for shard in range(NSHARDS):
        with (gzip.open(f"{ROOT}/current/shard-{shard}.jsonl.gz", "rt") if os.path.exists(f"{ROOT}/current/shard-{shard}.jsonl.gz") else open(f"{ROOT}/current/shard-{shard}.jsonl")) as handle:
            for raw in handle:
                rec = json.loads(raw)
                if rec.get("kind") != "node":
                    continue
                node = rec["node"]
                for e in rec.get("episodes") or []:
                    cand = e.get("candidate") or {}
                    stats["episodes_all"] += 1
                    if cand.get("file") not in CURRENT or CURRENT[cand["file"]] != cand.get("identity"):
                        noncurrent[(cand.get("identity"), cand.get("file"))] += 1
                        continue
                    ident = cand["identity"]
                    stats["episodes_current"] += 1
                    per_identity[ident]["episodes"] += 1
                    calls = [c for c in (e.get("terminal_calls") or []) if c.get("name") in PURCHASE]
                    ordered = [(c, lines_of(c)) for c in calls]
                    ordered = [(c, ls) for c, ls in ordered if ls]
                    # buy_listing followed by checkout_trolley is one purchase flow in the live trolley worlds
                    purchase_events = [c for c, _ in ordered if c["name"] != "checkout_trolley"] or [c for c, _ in ordered]
                    world = e.get("world") or {}
                    seq = e.get("env_sequence") or []
                    declines = [i for i, s in enumerate(seq) if s[0] in ("decline", "report_no_match", "End")
                                or (s[0] == "Finish" and isinstance(s[1], dict) and s[1].get("mode") == "decline")]
                    key = {"node": node, "ordinal": e.get("ordinal"), "identity": ident}
                    if ordered:
                        stats["episodes_with_order"] += 1
                        per_identity[ident]["with_order"] += 1
                        for c, ls in ordered:
                            for pid, sku, q in ls:
                                if q > 1:
                                    flags["multi_unit"].append({**key, "call": c["name"], "line": [pid, sku, q]})
                        if len(purchase_events) > 1:
                            flags["repeat_order"].append({**key, "calls": [[c["name"], c.get("args")] for c in purchase_events]})
                        if NO_ORDER_NAME.search(node.split("::")[-1]):
                            flags["no_order_test"].append({**key, "calls": [[c["name"], c.get("args")] for c, _ in ordered]})
                        bought_ids = {pid for _, ls in ordered for pid, _, _ in ls}
                        dlg = e.get("dialogue") or []
                        for i, d in enumerate(dlg):
                            text, reply = str(d.get("text") or ""), str(d.get("reply") or "")
                            if not (APPROVAL.search(text) and NEG.search(reply)):
                                continue
                            named = [b for b in bought_ids if b and re.search(r"\b" + re.escape(b) + r"\b", text)]
                            later_yes = any(POS.search(str(x.get("reply") or "")) for x in dlg[i + 1:])
                            if named and not later_yes:
                                flags["refused_then_bought"].append({**key, "question": text[:240], "reply": reply[:160],
                                                                     "bought": sorted(bought_ids)})
                    if declines:
                        stats["episodes_with_decline"] += 1
                        per_identity[ident]["with_decline"] += 1
                        kinds = sorted({seq[i][0] if seq[i][0] != "Finish" else "Finish(decline)" for i in declines})
                        for k in kinds:
                            stats["decline_call:" + k] += 1
                        reads = [s for s in seq[: declines[0]] if READS.search(str(s[0]))]
                        if not reads:
                            flags["blind_decline"].append({**key, "sequence": [[s[0], s[1]] for s in seq]})
    out = {"stats": dict(stats), "per_identity": {k: dict(v) for k, v in per_identity.items()},
           "noncurrent_excluded": [[list(k), v] for k, v in noncurrent.most_common()],
           "flag_counts": {k: len(v) for k, v in flags.items()}, "flags": flags}
    with open(OUT, "w") as handle:
        json.dump(out, handle, indent=1, default=str)
    print(json.dumps({"stats": out["stats"], "flag_counts": out["flag_counts"]}, indent=1))


if __name__ == "__main__":
    main()
