#!/usr/bin/env python3
"""Rebuild source-specific static reviews and race indexes. Never executes agents.

Findings are potential failure modes grounded in syntax and source locations,
not claims that a given branch is reachable or a particular episode failed.
The focused REIGN audit in notes/ supplies manual effective-method analysis.
"""
from __future__ import annotations

import ast
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL = re.compile(r"^(?:anthropic|openai|deepseek(?:-ai)?|google|qwen|moonshotai|z-ai|mistralai|x-ai|nousresearch|meta-llama)/[\w.+:/-]+$", re.I)


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def suite_kind(suite_id):
    if suite_id in (1, 2, 3):
        return "Legacy ShoppingBench: Product / Shop / Voucher"
    if suite_id == 160:
        return "ORO Bench 6: generated store worlds (world contract 8)"
    if suite_id in (146, 148, 150, 152, 154, 156, 158):
        return "ORO Bench: composed TF8 shopper situations (historical contract v3)"
    if suite_id == 140:
        return "ORO Bench 1: seven named task families TF1–TF7"
    if suite_id in (142, 144):
        return "ORO Bench 2/3: six named task families (TF4 absent in public roster)"
    return "ORO Bench: schema-driven EnvPack tasks (historical contract v3)"


def analyze(record, folder=None):
    version = record["agent_version_id"]
    folder = Path(folder) if folder is not None else ROOT / "agents" / version
    path = folder / "agent.py"
    if not path.exists():
        (folder / "analysis.md").write_text(f"# {record.get('agent_name', version)}\n\nSource unavailable: `{record.get('download_error')}`. No code weaknesses asserted. See metadata.json for the public API result.\n")
        return {"agent_version_id": version, "status": "source_unavailable", "findings": []}
    source = path.read_text()
    tree = ast.parse(source, filename=str(path))
    nodes = list(ast.walk(tree))
    definitions = [n for n in nodes if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    functions = [n for n in definitions if not isinstance(n, ast.ClassDef)]
    classes = [n for n in definitions if isinstance(n, ast.ClassDef)]
    constants = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id.isupper() and isinstance(node.value.value, (int, float, str)):
                    constants.append((target.id, node.value.value, node.lineno))
    model_nodes = {}
    for node in nodes:
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and MODEL.fullmatch(node.value):
            model_nodes.setdefault(node.value, node.lineno)
    routes = {}
    for node in nodes:
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and re.fullmatch(r"/(?:environment|inference|search|shopping|products?|shops?|vouchers?|checkout|cart|finish)[\w/{}.-]*", node.value):
            routes.setdefault(node.value, node.lineno)

    def owner(line):
        candidates = [n for n in functions if n.lineno <= line <= getattr(n, "end_lineno", n.lineno)]
        return min(candidates, key=lambda n: n.end_lineno - n.lineno).name if candidates else "module configuration"

    findings = []

    def add(title, evidence, risk, improvement, priority="medium"):
        if evidence:
            findings.append({"title": title, "priority": priority, "evidence": [{"symbol": str(name), "line": line} for name, line in evidence[:8]], "risk": risk, "improvement": improvement})

    clips = [(name, value, line) for name, value, line in constants if re.search(r"CLIP|CHARS|HISTORY_CAP|OBS_CAP|MAX_(?:OBS|HISTORY|CONTEXT)|TRUNC|LIMIT_(?:TITLE|TAG)", name) and isinstance(value, (int, float))]
    add("Bounded evidence can hide decisive details", [(f"{n} = {v}", l) for n, v, l in clips],
        "The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.",
        "Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.")
    budgets = [(n, v, l) for n, v, l in constants if re.search(r"SPEND|SOFT|HARD|COST|DEADLINE|TIME_LIMIT|EPISODE_LEN|LEN_EPISODE|TIME_BUDGET", n) and isinstance(v, (int, float)) and not isinstance(v, bool)]
    add("Fixed spending and timing policies need live calibration", [(f"{n} = {v}", l) for n, v, l in budgets],
        "Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.",
        "Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.")
    add("Literal model choices create an availability dependency", [(m, l) for m, l in model_nodes.items()],
        "Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.",
        "Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.")

    sleeps = [n for n in nodes if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "sleep"]
    add("Waits compete with the finite episode deadline", [(owner(n.lineno), n.lineno) for n in sleeps],
        "The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.",
        "Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.")

    broad = []
    silent = []
    for n in nodes:
        if isinstance(n, ast.ExceptHandler) and (n.type is None or isinstance(n.type, ast.Name) and n.type.id in ("Exception", "BaseException")):
            broad.append(n)
            if any(isinstance(c, ast.Pass) or isinstance(c, ast.Return) and (c.value is None or isinstance(c.value, (ast.Constant, ast.Dict, ast.List))) for c in n.body):
                silent.append(n)
    add("Broad exception fallbacks can erase the distinction between failure and evidence", [(owner(n.lineno), n.lineno) for n in silent],
        "These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.",
        "Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.")

    optimistic = []
    for n in nodes:
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get" and len(n.args) > 1:
            key, default = n.args[:2]
            if isinstance(key, ast.Constant) and isinstance(key.value, str) and re.fullmatch(r"ok|success|valid|approved|available|in_stock|passed|satisfied", key.value, re.I) and isinstance(default, ast.Constant) and default.value is True:
                optimistic.append((key.value, n.lineno))
    add("A missing status field can be interpreted optimistically", [(f"{k} default=True in {owner(l)}", l) for k, l in optimistic],
        "Status reads at the cited sites default to true when a key is absent. A renamed schema field or incomplete result can therefore be interpreted as availability, validation or approval. This is a syntactic observation: confirm which status actually gates a final action.",
        "Require an explicit positive result for stock, approval and final validation; otherwise keep the state unknown and recover through a schema-valid evidence call.", "high")

    special_routes = [(r, l) for r, l in routes.items() if not r.startswith(("/inference", "/environment"))]
    add("Direct service routes bind this version to the historical interface", special_routes,
        "The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.",
        "Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.", "high")

    random_nodes = [n for n in nodes if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id == "random" and n.func.attr in ("shuffle", "sample", "choice", "choices", "random", "randint")]
    add("Randomized exploration needs reproducible traces", [(owner(n.lineno), n.lineno) for n in random_nodes],
        "Calls to Python's random module can change sampling, tie selection or retry behavior between identical tasks. These sites may be harmless jitter; if they choose products or questions, a weak sample can produce a different store interpretation and make failures difficult to reproduce.",
        "Log decisions and seeds in local experiments, distinguish retry jitter from search randomness, and evaluate several seeds for genuinely stochastic exploration.")

    patched = []
    class_names = {n.name for n in classes}
    function_names = {n.name for n in functions}
    for n in nodes:
        if isinstance(n, ast.Assign):
            for target in n.targets:
                if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id in class_names and (isinstance(n.value, ast.Lambda) or isinstance(n.value, ast.Name) and n.value.id in function_names):
                    patched.append((target.value.id + "." + target.attr, n.lineno))
    if patched:
        add("Late method replacement complicates the effective strategy", patched,
            "The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.",
            "Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.")

    profile_functions = [(n.name, n.lineno) for n in functions if re.search(r"profile|sample|attribute|attr_|key_cat|world|shape_read|interview|question|probe", n.name, re.I)]
    if profile_functions:
        add("Store adaptation must be tied to the sampled products and its uncertainty", profile_functions,
            "The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.",
            "Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.", "high")

    manual_path = folder / "manual-findings.json"
    manual_findings = json.loads(manual_path.read_text())["findings"] if manual_path.exists() else []
    for finding in manual_findings:
        finding["review_kind"] = "manual_static_review"
    for finding in findings:
        finding["review_kind"] = "automated_static_triage"
    findings = manual_findings + findings
    functions_by_name = Counter(n.name for n in functions)
    entry = next((n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == "agent_main"), None)
    result = {
        "agent_version_id": version, "status": "static_review", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "line_count": len(source.splitlines()), "function_definitions": len(functions), "class_definitions": len(classes),
        "entry_line": entry.lineno if entry else None, "models": model_nodes, "routes": routes,
        "broad_exception_handlers": len(broad), "simple_broad_exception_fallbacks": len(silent),
        "duplicate_function_names": {k: v for k, v in functions_by_name.items() if v > 1},
        "manual_finding_count": len(manual_findings), "findings": findings,
    }
    dump(folder / "analysis.json", result)
    name = record.get("agent_name", version)
    suite_ids = sorted({r["suite_id"] for r in record.get("races", [])} | {e["suite_id"] for e in record.get("top_events", [])})
    association = "tied raw-score first places" if record.get("review_scope") == "raw_score_leaders" else "API-recorded winner associations (which can differ from raw-score first place)"
    lines = [f"# {name} — version {record.get('version_number', '?')}", "", f"Version: `{version}`. SHA-256: `{result['sha256']}`.", "",
             f"Competition scope: {'; '.join(f'suite {s}: {suite_kind(s)}' for s in suite_ids)}.", "",
             f"The public records associate this source with {len(record.get('races', []))} {association} and {len(record.get('top_events', []))} top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.", "",
             "## Source architecture", "", f"Parsed {result['line_count']:,} lines, {len(functions)} function/method definitions and {len(classes)} classes without importing or executing the file. Counts include overwritten or unreachable definitions.", ""]
    if entry:
        lines += [f"Public entry point: [agent_main, line {entry.lineno}](agent.py#L{entry.lineno}).", ""]
    if classes:
        lines += ["Class structure: " + ", ".join(f"[{n.name}](agent.py#L{n.lineno})" for n in classes[:16]) + (" (first 16 classes)." if len(classes) > 16 else "."), ""]
    if routes:
        lines += ["Observed service route literals: " + ", ".join(f"`{r}` (line {l})" for r, l in routes.items()) + ".", ""]
    if model_nodes:
        lines += ["Observed model literals: " + ", ".join(f"`{m}` (line {l})" for m, l in model_nodes.items()) + ".", ""]
    lines += ["## Weakness review", "", "Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.", ""]
    for i, f in enumerate(findings, 1):
        lines += [f"### {i}. {f['title']} ({f['priority']})", "", f"Review method: {f['review_kind']}.", "", "Evidence: " + "; ".join(f"[{e['symbol']}, line {e['line']}](agent.py#L{e['line']})" for e in f['evidence']) + ".", "", f["risk"], "", "Development response: " + f["improvement"], ""]
        if f.get("scenario"):
            lines += ["Conditional counterexample: " + f["scenario"], ""]
    if not findings:
        lines += ["No configured syntactic rule produced a supported finding. This is an analysis gap, not evidence that the source has no weaknesses. Manual control-flow review is needed.", ""]
    if version == "06b105ae-7172-74b7-8000-55560959112a":
        lines += ["## Focused review", "", "Read the [manual December 3 REIGN audit](../../notes/2026-12-03-REIGN.md) for effective-method reasoning and specific counterexamples.", ""]
    lines += ["## Validation still required", "", "Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.", ""]
    (folder / "analysis.md").write_text("\n".join(lines))
    return result


def main():
    manifest = json.loads((ROOT / "manifest.json").read_text())
    agents = {m["agent_version_id"]: m for m in manifest["agents"]}
    reviews = {v: analyze(m) for v, m in agents.items()}
    competitions = ROOT / "competitions"
    competitions.mkdir(exist_ok=True)
    races = sorted(manifest["races"], key=lambda r: (r["suite_id"], r["race_number"]))
    fields = ["suite_id", "race_number", "race_id", "type", "status", "race_started_at", "race_completed_at", "winner_agent_name", "winner_agent_version_id", "winner_score", "source_path", "analysis_path"]
    rows = []
    index = ["# Competition index", "", "Every public completed/cancelled race is listed below. IDs and raw UTC dates are preserved; race numbers restart per suite. Cancelled races have no winner. Winner means the API-recorded leader, which can differ from raw-score first place. See the [functional index](notes/competition-functional-index-ko.md) for both results and the [methodology](notes/source-methodology.md) for the correction. Winner notes are shared when exactly the same source version wins multiple races.", "", "| Suite / race | Competition type | Status | Recorded winner | Recorded score | Record |", "|---|---|---|---|---:|---|"]
    for race in races:
        sid, number, version = race["suite_id"], race["race_number"], race.get("winner_agent_version_id")
        stem = f"suite-{sid:03d}-race-{number:03d}"
        metadata = agents.get(version, {})
        review = reviews.get(version, {})
        row = {k: race.get(k) for k in fields}
        row.update(type=suite_kind(sid), source_path=f"agents/{version}/agent.py" if version else "", analysis_path=f"agents/{version}/analysis.md" if version else "")
        rows.append(row)
        note = [f"# Suite {sid}, race {number}", "", f"Competition type: {suite_kind(sid)}. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.", "", f"Race ID: `{race['race_id']}`. Status: `{race['status']}`.", "", f"Started (UTC): {race.get('race_started_at') or 'not started'}. Completed (UTC): {race.get('race_completed_at') or 'no completion recorded'}.", "", f"[Official race endpoint]({manifest['source_base_url']}/v1/public/races/{race['race_id']}). The complete source record is also preserved in [manifest.json](../manifest.json).", ""]
        if version:
            note += [f"API-recorded winner: **{race['winner_agent_name']}**, version `{version}`; recorded score `{race['winner_score']}`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).", "", f"[Downloaded source](../agents/{version}/agent.py), [version metadata and checksum](../agents/{version}/metadata.json), [detailed source weakness notes](../agents/{version}/analysis.md).", "", "Priority review surfaces from this exact source:", ""]
            note += [f"- {f['title']}. Evidence: " + ", ".join(f"{e['symbol']} (line {e['line']})" for e in f['evidence'][:2]) + "." for f in sorted(review.get("findings", []), key=lambda f: f["priority"] != "high")[:4]]
            note += ["", "These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.", ""]
        else:
            note += ["This race was cancelled and has no recorded winner. There is no winner source to download or analyze.", ""]
        (competitions / (stem + ".md")).write_text("\n".join(note))
        winner_label = f"[{race['winner_agent_name']}](agents/{version}/analysis.md)" if version else "—"
        index.append(f"| {sid} / {number} | {suite_kind(sid)} | {race['status']} | {winner_label} | {race['winner_score'] if version else '—'} | [record](competitions/{stem}.md) |")
    with (ROOT / "competitions.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    (ROOT / "COMPETITIONS.md").write_text("\n".join(index) + "\n")
    winner_index = ["# Winner source index", "", "One record per exact submitted version in the original recorded-winner/former-top archive. Recorded wins count API winner associations, not necessarily single-race raw-score maxima. Additional raw-score leaders and their source status are in the [raw-leader manifest](research/raw-leader-source-manifest.json) and [functional index](notes/competition-functional-index-ko.md). The same source version can retain several races; a former top agent may have no exposed race win. Notes distinguish conditional automated triage from manually reviewed code paths.", "", "| Agent | Version ID | Suites | Recorded wins | Top events | Source | Weakness notes |", "|---|---|---|---:|---:|---|---|"]
    for version, record in agents.items():
        suite_ids = sorted({r["suite_id"] for r in record.get("races", [])} | {e["suite_id"] for e in record.get("top_events", [])})
        winner_index.append(f"| {record.get('agent_name', '?')} v{record.get('version_number', '?')} | `{version}` | {', '.join(map(str, suite_ids))} | {len(record.get('races', []))} | {len(record.get('top_events', []))} | [source](agents/{version}/agent.py) | [review](agents/{version}/analysis.md) |")
    (ROOT / "WINNERS.md").write_text("\n".join(winner_index) + "\n")
    events = manifest["top_history"]
    with (ROOT / "leadership.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(events[0]) + ["analysis_path"])
        writer.writeheader()
        writer.writerows({**e, "analysis_path": f"agents/{e['agent_version_id']}/analysis.md"} for e in sorted(events, key=lambda e: e["top_at"]))
    dump(ROOT / "review-summary.json", {"agents_reviewed": len(reviews), "competition_records": len(races), "manual_reviewed_versions": sum(r.get("manual_finding_count", 0) > 0 for r in reviews.values()), "manual_findings": sum(r.get("manual_finding_count", 0) for r in reviews.values()), "finding_counts": dict(Counter(f["title"] for r in reviews.values() for f in r["findings"])), "agents": [{"agent_version_id": v, "findings": len(r["findings"]), "status": r["status"]} for v, r in reviews.items()]})
    print(f"Reviewed {len(reviews)} sources; indexed {len(races)} races and {len(events)} top events")


if __name__ == "__main__":
    main()
