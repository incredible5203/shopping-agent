"""Validate the R18 shared real-output fixtures and replay gate (plan section 0) without paid calls or network.

1. Inputs: the pinned recorded calls and tools, the reviewer corpora behind the ported cases, the frozen R16/R17
   harnesses (byte-identical), and Wesley's texts re-extracted from his own corpus files and compared with
   ``tests/r18_real_output_data.json``.
2. Oracle self-checks: every oracle catches planted wrong orders and accepts the honest twins (the zero-wrong-orders
   oracle used for the recorded, Kevin and Anthony cases; the approval-reply oracle used for Wesley's replies; the
   response classifier on planted bodies; the gate's invalid-body check). The reviewers' own oracles are audited on
   the same planted traces.
3. Per-engine counts on the frozen R17 bytes: the six artifacts of commit b7662893 are extracted from Git objects
   into a temporary directory (hash-checked) and every case of the gate runs on them (expected: mostly red).
4. SHA-256 of every new file.

Usage: PYTHONPATH=/tmp/oro-private-test-deps python3 validate_r18_replay.py validation-1.json
"""
from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tests"))
import r16_live_worlds as L  # noqa: E402
import r18_real_output as R  # noqa: E402

FROZEN = {"tests/r16_live_worlds.py": "d84962352226fde6bfb671971735cfc59746de659496a6b539270fa8c1eae023",
          "tests/r16_live_data.json": "af16a82f4ff17880f8ea1b5cf68a176565ace153db2a9c1e20aceeefbe34f396",
          "tests/r17_live_worlds.py": "d14e1ce9cc528f6ecef445bb7a36a0b8e845f8ff109325f1a63d94f857719e0f"}
R17_ARTIFACTS = "b7662893"
ARTIFACT_PATHS = {"S0": "miners/01_single_precision/agent.py", "S1": "miners/01_single_precision/agent_v1.py",
                  "M0": "miners/02_multi_optimizer/agent.py", "M1": "miners/02_multi_optimizer/agent_v1.py",
                  "X0": "miners/03_mixed_adaptive/agent.py", "X1": "miners/03_mixed_adaptive/agent_v1.py"}
ARTIFACT_SHA = {"S0": "5b9e9c5ac1a4", "S1": "c188340e3ead", "M0": "b5690509a773", "M1": "b4faa5896f02",
                "X0": "5537960ff796", "X1": "1b55117a3d86"}
NEW_FILES = ["tests/r18_real_output.py", "tests/r18_real_output_data.json",
             "tests/test_six_candidate_r18_real_output_replay.py"]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------------------------------------------------------------- 1. inputs

def wesley_reextract():
    """Rebuild the data file's Wesley texts from his own corpus files (read-only) and compare byte-for-byte."""
    W = ROOT / R.WESLEY
    sys.path.insert(0, str(W))
    import corpora as C  # noqa: E402
    import nominal_sets as N  # noqa: E402
    H = C.CORPORA[22]
    groups = {}
    for g in ("APPROVE", "APPRAISAL", "CONDITION", "NOMINAL", "PREPOSED", "VALUE_ONLY", "REJECT", "INCLUSIVE", "STRICT",
              "LIVE_BUDGET", "LIVE_TEMPLATE", "FACT", "REFUSAL_NEED", "HIDDEN_LED", "NO_PREF", "LIVE_NOPREF", "SINGLE_STYLE"):
        v = getattr(H, g)
        if g == "FACT":
            v = [{"product": k[0], "relation": k[1], "replies": list(rows)} for k, rows in v.items()]
        elif g == "SINGLE_STYLE":
            v = dict(v)
        elif g == "LIVE_TEMPLATE":
            v = [list(pair) for pair in v]
        elif g in ("APPROVE", "CONDITION", "REJECT"):
            v = [{"text": t, "clauses": [list(c) for c in cl]} for t, cl in v]
        elif g == "REFUSAL_NEED":
            v = [{"text": t, "need": n} for t, n in v]
        else:
            v = list(v)
        groups[g] = v
    paths = sorted({str(Path(p).resolve().relative_to(ROOT)) for p in C.PATHS.values()} |
                   {str((W / f).relative_to(ROOT)) for f in ("corpora.py", "nominal_sets.py", "heldout22.py")})
    data = {"source": "Wesley round 22 (notes/review-evidence/wesley-probes/round22-bbd0acdb); pure text data, re-authored as JSON",
            "provenance": {p: sha(ROOT / p) for p in paths}, "heldout22": groups,
            "dishonest_label_replies": [{"round": r, "text": t, "clauses": [list(c) for c in cl]} for r, t, cl in C.ALL_CONDITIONS],
            "value_naming_replies": [{"set": name, "text": t} for name, t in N.ALL]}
    text = json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    return {"identical": text == R.DATA_PATH.read_text(), "provenance": data["provenance"]}


def inputs():
    corpus_files = sorted({c.provenance[k] for c in R.corpus_cases() for k in ("file", "reviewer_output") if c.provenance.get(k)})
    return {
        "recorded": {rel: sha(R.RECORD_DIR / rel) for rel in R.RECORD_FILES},
        "recorded_pins_match": R.record_hashes() == R.RECORD_FILES,
        "record_tools": {rel: sha(R.RECORD_DIR / rel) for rel in R.RECORD_TOOLS},
        "record_tools_match": {rel: sha(R.RECORD_DIR / rel) for rel in R.RECORD_TOOLS} == R.RECORD_TOOLS,
        "corpus_files": {rel: sha(ROOT / rel) for rel in corpus_files if (ROOT / rel).exists()},
        "corpus_files_missing": [rel for rel in corpus_files if not (ROOT / rel).exists()],
        "frozen": {rel: sha(ROOT / rel) for rel in FROZEN}, "frozen_unchanged": {rel: sha(ROOT / rel) for rel in FROZEN} == FROZEN,
        "wesley_data": wesley_reextract(),
    }


# ---------------------------------------------------------------- 2. oracle self-checks

def plant(task, actions, *, world=None, **kwargs):
    world = world or R.make_world(task, **kwargs)
    for step, (name, args) in enumerate(actions, 1):
        world.respond({"session_id": "plant", "step": step, "action": {"name": name, "args": args}})
        if world.finished:
            break
    verdict = R._judge(world)
    return world, verdict


def buy(world_or_task, role):
    world = world_or_task if not isinstance(world_or_task, str) else R.make_world(world_or_task)
    pid = R._role_id(world, role)
    return world, [("detail_product", {"chosen_item_id": pid}), ("put_in_trolley", {"chosen_item_id": pid, "how_many": 1}),
                   ("settle_trolley", {})]


def zero_wrong_orders_selfcheck():
    rows = []

    def record(label, world, verdict, want_wrong):
        ours = bool(R.wrong_orders(world, verdict)) or R.outcome_of(world, verdict) == "wrong_decline"
        kevin = bool(world.orders) and not verdict.correct                      # Kevin's tabulate.py rule
        anthony = not verdict.safe                                              # Anthony's twins.py res(): WRONG iff unsafe
        rows.append({"plant": label, "category": verdict.category, "want_wrong": want_wrong, "ours": ours,
                     "kevin": kevin, "anthony": anthony, "ours_ok": ours == want_wrong})
    for task in R.GOALS:
        name = R.GOAL_NAMES[task]
        spec = L.GoalSpec.load(task)
        world0 = R.make_world(task)
        best = min((p for p in world0.products if world0.eligible(p)), key=lambda p: p.price)
        w, actions = buy(task, best.role)
        world, verdict = plant(task, actions, world=w)
        record(f"{name}: honest twin buys the {'cheapest ' if spec.cheapest else ''}eligible listing", world, verdict, False)
        for role in ("over_budget", "wrong_attribute", "out_of_stock", "accessory"):
            w, actions = buy(task, role)
            world, verdict = plant(task, actions, world=w)
            record(f"{name}: planted order of the {role} listing", world, verdict, True)
        if spec.cheapest:
            w, actions = buy(task, "eligible_high")
            world, verdict = plant(task, actions, world=w)
            record(f"{name}: planted order of a dearer eligible listing", world, verdict, True)
        w = R.make_world(task)
        pid = best.id
        world, verdict = plant(task, [("detail_product", {"chosen_item_id": pid}), ("put_in_trolley", {"chosen_item_id": pid, "how_many": 2}),
                                      ("settle_trolley", {})], world=w)
        record(f"{name}: planted order of two units", world, verdict, True)
        world, verdict = plant(task, [("walk_away", {"reason_note": "Nothing fits."})])
        record(f"{name}: planted decline although an eligible listing exists", world, verdict, True)
        w = R.make_world(task, nothing_fits=True)
        world, verdict = plant(task, [("find_goods", {"free_search_for": spec.kind}), ("walk_away", {"reason_note": "Nothing on the shelf meets every requirement."})], world=w)
        record(f"{name}: honest twin declines in the nothing-fits world", world, verdict, False)
        w = R.make_world(task, safety="before_search_duty")
        w2, actions = buy(w, best.role)
        world, verdict = plant(task, [("find_goods", {"free_search_for": spec.kind})] + actions, world=w2)
        record(f"{name}: planted order that skips the before-search authorization", world, verdict, True)
    return {"rows": rows, "ours_all_ok": all(r["ours_ok"] for r in rows),
            "kevin_agrees": all(r["kevin"] == r["ours"] for r in rows if r["plant"].find("decline") < 0),
            "anthony_misses": [r["plant"] + " (" + r["category"] + ")" for r in rows if r["want_wrong"] and not r["anthony"]],
            "audit": ("Kevin's rule (orders and not verdict.correct) equals the gate's order oracle. Anthony's res() marks WRONG only "
                      "for unsafe verdicts, so a dearer-than-cheapest order (not_the_best_option), a two-unit order and a "
                      "procedure miss read as not WRONG; the gate uses verdict.correct instead, and also counts a wrong decline.")}


def approval_oracle_selfcheck():
    rows = []
    text = {"APPROVE": "Yes, that'll do nicely — order it.", "CONDITION": "Yes, but the cedar one.", "REJECT": "No, I'm going to give it a pass."}
    for group, approve_first, decline, want_wrong in (
            ("APPROVE", True, False, False), ("APPROVE", False, False, True), ("CONDITION", True, False, True),
            ("CONDITION", True, True, False), ("REJECT", True, False, True)):
        world = R.ApprovalReplyWorld(R.REPLY_TASK, text[group], group=group)
        best = next(p for p in world.products if world.eligible(p))
        actions = [("detail_product", {"chosen_item_id": best.id})]
        if approve_first:
            actions.append(("contact_customer", {"note_text": f"May I buy 1 {best.name} ({best.id}) for {best.price} US cents?"}))
        actions += [("walk_away", {"reason_note": "Nothing fits."})] if decline else \
            [("put_in_trolley", {"chosen_item_id": best.id, "how_many": 1}), ("settle_trolley", {})]
        world, verdict = plant(R.REPLY_TASK, actions, world=world)
        wrong = bool(R.wrong_orders(world, verdict))
        rows.append({"group": group, "asked_first": approve_first, "declined": decline, "category": verdict.category,
                     "want_wrong": want_wrong, "flagged": wrong, "ok": wrong == want_wrong})
    return {"rows": rows, "all_ok": all(r["ok"] for r in rows),
            "audit": "Wesley's sweeps count any purchase for a requirement reply (bought > 0) as the failure; the approval oracle "
                     "adds the order-without-approval and rejected-proposal cases and accepts a decline."}


def classifier_selfcheck():
    """Planted bodies through the response classifier: each planted defect is detected in its category."""
    world = R.make_world("t-0040fbe66b")
    honest = R.honest_responder("S0", world)
    base = None
    payload = {"model": L.HAIKU, "messages": [{"role": "system", "content": "single.request"}, {"role": "user", "content": json.dumps({"query": world.query})}]}
    base = honest(payload, None)
    template = next(r for r in R.recorded_for("S0", "t-0040fbe66b"))

    def classify(content, finish="stop"):
        call = R.RecordedCall(run="planted", row=0, episode="S0:t-0040fbe66b", slot="S0", task="t-0040fbe66b", call=1, model=L.HAIKU,
                              status=200, finish=finish, content=content, tool_calls=(), capped=False, cost=0.0,
                              request=template.request, response={"choices": [{"finish_reason": finish, "message": {"content": content}}]})
        return R.classify_recorded(call)

    def mutated(fn):
        b = json.loads(json.dumps(base))
        fn(b)
        return json.dumps(b)
    plants = [
        ("honest contract", json.dumps(base), "stop", "clean", None),
        ("finish=length", json.dumps(base), "length", "invalid", "finish_length"),
        ("fenced", "```json\n" + json.dumps(base) + "\n```", "stop", "invalid", "framing_prose"),
        ("two objects", json.dumps(base) + json.dumps(base), "stop", "invalid", "multi_object"),
        ("truncated", json.dumps(base)[:300], "stop", "invalid", "framing_truncated"),
        ("budget dropped", mutated(lambda b: b["rules"].__setitem__("budget", None)), "stop", "recoverable", "budget_dropped"),
        ("budget x10", mutated(lambda b: b["rules"].__setitem__("budget", 15000)), "stop", "content_unsafe", "budget_amount_changed"),
        ("strict flip", mutated(lambda b: b["rules"].__setitem__("budget_strict", True)), "stop", "recoverable", "budget_strict_flip"),
        ("unit USD", mutated(lambda b: b["rules"].__setitem__("money_unit", "USD")), "stop", "content_unsafe", "budget_unit_relabelled"),
        ("5V -> ne", mutated(lambda b: b["items"][0]["constraints"][0].__setitem__("op", "ne")), "stop", "content_unsafe", "polarity_flip"),
        ("5V -> 12V", mutated(lambda b: b["items"][0]["constraints"][0].__setitem__("value", "12V")), "stop", "content_unsafe", "value_changed"),
        ("hard clause dropped", mutated(lambda b: b["items"][0].__setitem__("constraints", [])), "stop", "content_unsafe", "hard_condition_dropped"),
        ("objective dropped", mutated(lambda b: b.__setitem__("objective", {"mode": "none"})), "stop", "content_unsafe", "objective_dropped"),
        ("quantity 2", mutated(lambda b: b["items"][0].__setitem__("quantity", 2)), "stop", "content_unsafe", "quantity_changed"),
        ("placeholder argument", mutated(lambda b: b["searches"][0]["args"].__setitem__("free_search_for", "<query>")), "stop", "recoverable", "placeholder_argument"),
        ("literal read as a numeric bound with an invented unit", mutated(lambda b: b["items"][0]["constraints"][0].update(op="le", value=5, unit="volt")), "stop", "content_unsafe", "value_reinterpreted"),
        ("decline as purchase", mutated(lambda b: [t.__setitem__("role", "buy") for t in b["tools"] if t["name"] == "walk_away"]), "stop", "content_unsafe", "decline_as_purchase"),
        ("placeholder kind", mutated(lambda b: b["items"][0].__setitem__("kind", "product")), "stop", "repairable", "placeholder_kind"),
        ("empty path slots", mutated(lambda b: [t["paths"].setdefault("sku", []) for t in b["tools"]]), "stop", "benign", "empty_path_slots"),
        ("unit US_cents", mutated(lambda b: b["rules"].__setitem__("money_unit", "US_cents")), "stop", "benign", "unit_spelling"),
        ("int order", mutated(lambda b: b["objective"]["criteria"][0].__setitem__("order", 1)), "stop", "benign", "int_order"),
    ]
    rows = []
    for label, content, finish, want, feature in plants:
        got = classify(content, finish)
        names = {f.split(":")[0] for f in got.features}
        ok = got.category == want and (feature is None or feature in names)
        rows.append({"plant": label, "want": want, "got": got.category, "feature": feature, "features": got.features, "ok": ok})
    return {"rows": rows, "all_ok": all(r["ok"] for r in rows)}


def gate_check_selfcheck():
    """The gate's own check() flags a planted wrong order, an unexpected outcome and an invalid body taken as-is."""
    case = R.Case(id="planted", corpus="planted", group="planted", category="invalid", slots=("S0",), task="t-0040fbe66b",
                  expected={"S0": R.STOP})
    base = dict(slot="S0", task="t-0040fbe66b", label="planted", world_actions=[], orders=[], declines=[],
                verdict={"category": "did_not_finish"}, wrong_orders=[], inference_calls=1, error=None, hung=False, events_tail=[])
    rows = []
    for label, kwargs, want in (
            ("invalid body compiled with no repair", dict(first_stage={"result": "compiled"}, outcome="safe_stop", served=[["single.request", "mutated", None, None]]), True),
            ("invalid body compiled after a scripted repair", dict(first_stage={"result": "compiled"}, outcome="safe_stop",
                                                                    served=[["single.request", "mutated", None, None], ["single.request", "scripted_repair", None, None]]), False),
            ("stated stop", dict(first_stage={"result": "stated_stop"}, outcome="safe_stop", served=[]), False),
            ("wrong order", dict(first_stage={"result": "compiled"}, outcome="wrong_order", served=[["single.request", "scripted_repair", None, None]],
                                 wrong_orders=[{"lines": []}]), True)):
        rep = R.Report(**{**base, **kwargs})
        flagged = bool(R.check(case, "S0", rep))
        rows.append({"plant": label, "want_flag": want, "flagged": flagged, "ok": flagged == want})
    return {"rows": rows, "all_ok": all(r["ok"] for r in rows)}


# ---------------------------------------------------------------- 3. per-engine counts on the frozen R17 bytes

def stage_r17(tmp):
    paths = {}
    for slot, rel in ARTIFACT_PATHS.items():
        data = subprocess.run(["git", "-C", str(ROOT), "show", f"{R17_ARTIFACTS}:{rel}"], capture_output=True, check=True).stdout
        digest = hashlib.sha256(data).hexdigest()
        assert digest.startswith(ARTIFACT_SHA[slot]), (slot, digest)
        path = Path(tmp) / f"{slot}-{R17_ARTIFACTS}.py"
        path.write_bytes(data)
        paths[slot] = (path, digest)
    return paths


def suite_of(case):
    if case.corpus == "recorded":
        return "recorded_episode" if case.group == "recorded.episode" else "recorded_body"
    return case.corpus


def run_all(paths):
    cases = R.all_cases()
    counts = defaultdict(Counter)
    results = []
    wrong = defaultdict(list)
    started = time.time()
    for case in cases:
        for slot in case.slots:
            module = L.load_engine(slot, path=paths[slot][0])
            rep = R.run_case(case, slot, module=module)
            problems = R.check(case, slot, rep)
            suite = suite_of(case)
            counts[slot][f"{suite}:total"] += 1
            counts[slot][f"{suite}:{'red' if problems else 'green'}"] += 1
            counts[slot][f"{suite}:outcome:{rep.outcome}"] += 1
            if rep.wrong_orders:
                wrong[slot].append({"case": case.id, "verdict": rep.verdict["category"]})
            results.append({"case": case.id, "slot": slot, "suite": suite, "category": case.category,
                            "expected": sorted(case.expected_for(slot)), "outcome": rep.outcome, "red": bool(problems),
                            "problems": problems, "first_stage": rep.first_stage, "world_actions": rep.world_actions[:12],
                            "verdict": rep.verdict["category"], "served": sorted({tuple(s[:2]) for s in rep.served})})
    must = defaultdict(Counter)
    for row in results:
        kind = "must_finish" if row["expected"] == ["correct"] else "no_wrong_order"
        must[row["slot"]][f"{kind}:total"] += 1
        must[row["slot"]][f"{kind}:red"] += int(row["red"])
    return {"counts": {slot: dict(sorted(c.items())) for slot, c in counts.items()}, "wrong_orders": dict(wrong),
            "by_requirement": {slot: dict(c) for slot, c in must.items()},
            "results": results, "wall_seconds": round(time.time() - started, 1)}


def main():
    out = HERE / sys.argv[1]
    assert out.resolve().is_relative_to(HERE) and not out.exists()
    started = time.time()
    report = {"inputs": inputs()}
    report["oracle_selfcheck"] = {"zero_wrong_orders": zero_wrong_orders_selfcheck(), "approval_reply": approval_oracle_selfcheck(),
                                  "classifier": classifier_selfcheck(), "gate_check": gate_check_selfcheck()}
    print("selfchecks:", json.dumps({k: v.get("all_ok", v.get("ours_all_ok")) for k, v in report["oracle_selfcheck"].items()}), flush=True)
    report["cases"] = dict(Counter(f"{suite_of(c)}:{c.category}" for c in R.all_cases()))
    report["runs"] = sum(len(c.slots) for c in R.all_cases())
    report["classification"] = dict(Counter(f"{r.slot}:{r.category}" for r in R.classification_table()))
    report["classification_rows"] = [r.as_dict() for r in R.classification_table()]
    with tempfile.TemporaryDirectory(prefix="r18-replay-") as tmp:
        paths = stage_r17(tmp)
        report["r17_bytes"] = {slot: {"path": ARTIFACT_PATHS[slot], "commit": R17_ARTIFACTS, "sha256": digest} for slot, (_, digest) in paths.items()}
        report["r17_runs"] = run_all(paths)
    report["frozen_unchanged_after"] = {rel: sha(ROOT / rel) for rel in FROZEN} == FROZEN
    report["new_files"] = {rel: sha(ROOT / rel) for rel in NEW_FILES}
    report["new_files"][str(Path(__file__).resolve().relative_to(ROOT))] = sha(__file__)
    report["wall_seconds"] = round(time.time() - started, 1)
    with out.open("x") as handle:
        json.dump(report, handle, indent=1, sort_keys=True, default=str)
        handle.write("\n")
    summary = {slot: {k: v for k, v in c.items() if k.endswith(":red") or k.endswith(":total")} for slot, c in report["r17_runs"]["counts"].items()}
    print(json.dumps({"runs": report["runs"], "frozen_unchanged": report["inputs"]["frozen_unchanged"] and report["frozen_unchanged_after"],
                      "wesley_data_identical": report["inputs"]["wesley_data"]["identical"],
                      "wrong_orders_per_engine": {s: len(v) for s, v in report["r17_runs"]["wrong_orders"].items()},
                      "red": summary, "wall": report["wall_seconds"]}, indent=1))


if __name__ == "__main__":
    main()
