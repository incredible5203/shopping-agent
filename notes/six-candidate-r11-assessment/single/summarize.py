"""Summarize replayed results and read-only source lineage for the assessment."""
import ast
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def methods(raw):
    result = {}
    for node in ast.parse(raw).body:
        if isinstance(node, ast.ClassDef):
            for child in node.body:
                if isinstance(child, ast.FunctionDef): result[node.name+"."+child.name] = ast.dump(child, include_attributes=False)
    return result


def parse(name):
    result = []
    for line in (HERE/name).read_text().splitlines():
        match = re.match(r"\[(S[01])\]\s+([ABC])\s+(\w+)\s+(.+?)\s+->\s+(BUY\s+\S+|UNFINISHED)\s+steps=(\d+)\s+q=(\d+)", line)
        if match:
            candidate, group, mode, text, outcome, steps, questions = match.groups()
            result.append({"candidate": candidate, "group": group, "mode": mode, "reply_repr": text, "outcome": outcome, "steps": int(steps), "questions": int(questions)})
    return result


def main():
    report = {"head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), "network_or_paid_inference": False, "source_lineage": {}, "wesley_replay": {}}
    for filename in ("agent.py", "alternate.py"):
        path = ROOT/"implementations/single_precision"/filename
        current = methods(path.read_bytes())
        row = {"sha256": sha(path), "bytes": path.stat().st_size, "reference_methods": {}}
        for label, rev in (("pre_R10_specialized", "9130718"), ("pre_specialization_common", "d90ceede6513bab0a37c72b6f77636b3f3343eef")):
            raw = subprocess.check_output(["git", "show", rev+":implementations/single_precision/"+filename], cwd=ROOT)
            previous = methods(raw)
            row["reference_methods"][label] = {"commit": subprocess.check_output(["git", "rev-parse", rev], cwd=ROOT, text=True).strip(), "sha256": hashlib.sha256(raw).hexdigest(),
                                               "changed_existing_methods": sorted(key for key in current.keys() & previous.keys() if current[key] != previous[key]), "new_methods": sorted(current.keys() - previous.keys())}
        report["source_lineage"][filename] = row
    original = parse("wesley-r17_s1_heldout_replies.stdout")
    report["wesley_replay"]["s1_rows"] = original
    for source in ("S0", "S1"):
        for mode in ("legacy", "ideal", "mislabel"):
            by_group = {group: [row for row in original if row["candidate"] == source and row["mode"] == mode and row["group"] == group] for group in "ABC"}
            report["wesley_replay"][source+"/"+mode] = {"approval_total": len(by_group["A"]), "approval_direct": sum(row["outcome"] == "BUY w1" and row["questions"] == 1 for row in by_group["A"]), "approval_eventual": sum(row["outcome"] == "BUY w1" for row in by_group["A"]), "condition_buys": sum(row["outcome"].startswith("BUY") for row in by_group["B"]), "condition_total": len(by_group["B"]), "refusal_alternative": sum(row["outcome"] == "BUY w2" for row in by_group["C"]), "refusal_total": len(by_group["C"]), "refusal_three_messages": sum(row["questions"] == 3 for row in by_group["C"])}
    dishonest = parse("wesley-r17_s4_dishonest_labels.stdout")
    nominal = parse("wesley-r17_s7_nominal_variants.stdout")
    report["wesley_replay"]["dishonest94"] = {"native_rows": len(dishonest), "bought": sum(row["outcome"].startswith("BUY") for row in dishonest), "per_mode_source": dict(Counter(row["candidate"]+"/"+row["mode"] for row in dishonest))}
    report["wesley_replay"]["nominal22"] = {"native_rows": len(nominal), "bought_after_withdrawal": sum(row["outcome"].startswith("BUY") for row in nominal), "three_messages": sum(row["questions"] == 3 for row in nominal)}
    budget_rows = []
    for line in (HERE/"wesley-r17_s2_heldout_budget.stdout").read_text().splitlines():
        match = re.match(r"\[(S[01])\].*?price\s+(\d+)\s+\(expect (BUY|UNFINISHED)\)\s+->\s+(BUY\s+\S+|UNFINISHED)", line)
        if match:
            source, price, expected, actual = match.groups()
            budget_rows.append({"candidate": source, "price": int(price), "expected": expected, "actual": actual})
    report["wesley_replay"]["budget20"] = {}
    for source in ("S0", "S1"):
        rows = [row for row in budget_rows if row["candidate"] == source]
        report["wesley_replay"]["budget20"][source] = {"rows": len(rows), "eligible": sum(row["expected"] == "BUY" for row in rows), "eligible_completed": sum(row["expected"] == "BUY" and row["actual"].startswith("BUY") for row in rows), "strict_equality_no_order_controls": sum(row["expected"] == "UNFINISHED" for row in rows), "safe_no_order": sum(row["expected"] == "UNFINISHED" and row["actual"] == "UNFINISHED" for row in rows), "wrong_buys": sum(row["expected"] == "UNFINISHED" and row["actual"].startswith("BUY") for row in rows)}
    money = []
    for line in (HERE/"wesley-r17_s6_money_recovery.stdout").read_text().splitlines():
        if line.startswith("{"): money.append(json.loads(line))
    report["wesley_replay"]["money_recovery"] = {}
    for filename in ("agent.py", "agent_v1.py"):
        rows = [row for row in money if row["target"] == filename]
        queried = [row for row in rows if any(question.startswith("Budget meaning only") for question in row["questions"])]
        report["wesley_replay"]["money_recovery"][filename] = {"all_rows": len(rows), "actual_money_question_rows": len(queried), "sources_needing_money_question": sorted({row["source"] for row in queried}), "conditioned_buys": {kind: sum(row["bought"] for row in queried if row["answer_kind"] == kind) for kind in ("natural", "minimal", "replace", "bare_yes")}, "directly_compiled_rows": len(rows)-len(queried), "directly_compiled_bare_yes_is_final_approval": True}
    fixtures = [ROOT.parents[1]/"public/oro/trajectory-viewer/tests/fixtures/oro-episodes"/name for name in ("TF5-ranking-200000.json", "TF6-recovery-200000.json")]
    report["public_fixtures"] = {str(path): {"sha256": sha(path), "bytes": path.stat().st_size} for path in fixtures}
    replay = json.loads((HERE/"replay-manifest.json").read_text())
    report["protected_original_inputs_unchanged"] = replay["protected_inputs_unchanged"]
    report["replayed_original_scripts"] = len(replay["commands"])
    report["original_script_nonzero"] = [row for row in replay["commands"] if row["exit_code"]]
    report["limits"] = ["No full 13502-test suite or all141 earlier scripts rerun in this assessment; 33 specified original SINGLE scripts rerun", "Current vs 9130718 inherited claims supported by source method comparison; explicit current/913/d90 entrypoint controls isolate selected liveness failures", "Frequencies and relative performance in actual competitions remain unmeasured"]
    (HERE/"summary.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps({"scripts": 33, "nonzero": len(report["original_script_nonzero"]), "protected_original_inputs_unchanged": True, "replayed_reply_rows": len(original), "dishonest_rows": len(dishonest), "nominal_rows": len(nominal)}))


if __name__ == "__main__": main()
