"""Build the R18 invocation and reachability ledger (R17 tool copied; update-plan §7.1).

Usage: python3 build_ledger.py HISTORICAL_RUN [--tests TESTS_RUN] [--review ledger-review.json] --output FILE

One row per historical inventory entry that is not a driver (helper,
definition, restorer/aggregate, excluded, extracted entrypoint), per executed
historical invocation, per recovered-but-unexecuted argv set (immutable
historical selectors) or recorded non-executable status, and per replay case of
the test/replay gate. Each invocation row records:

  intended   saved reviewer outputs matched to the invocation (paths, sizes,
             result-line counts, explicit case ids when the output is JSON
             lines with id-like keys) -- evidence, not a guaranteed case list
  candidates expected candidate references found statically in the driver and
             its local imports (heuristic, labelled as such) and observed
             candidate files per side
  invocation argv/env, argv source and provenance (argv-recovery.json)
  expected   expected traced reachability: candidate_traced | analysis_only |
             immutable_historical_only | a recorded non-executable status
  observed   per side: process outcome, timeout, trace status, episodes split
             into current-candidate episodes (tree implementations/ or miners/
             files) and historical-candidate episodes (any other file)
  coverage   covered | covered_static_miss | immutable_historical_only |
             diagnostic_zero_episode | analysis_only | unreachable:<outcome> |
             timeout_context | not_executed:<status>
Zero-episode and analysis-only rows never enter episode denominators and are
never counted as safe behaviour. ledger-review.json adds reviewed reasons for
specific scripts. Exclusive output.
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

EXEC = re.compile(r"run_episode|agent_main|\bProxyClient\b")
CURRENT_REF = re.compile(r"miners/0[123]_[a-z_]+/agent|implementations/[a-z_]+/(agent|alternate)\.py|VERSIONS\[['\"]new|"
                         r"TARGETS\[['\"]artifact|['\"](cur|current|new|today)['\"]|S0cur|M0cur|x0:new")
HIST_REF = re.compile(r"/old/|old/|submitted|_v1[0-9]\.py|prev_|git['\"]?, ?['\"]show|4520891|497a90f0|62b7640|5963aa9")
IMPORT = re.compile(r"^\s*(?:from\s+([A-Za-z_]\w*)\s+import|import\s+([A-Za-z_][\w, ]*))", re.M)
PATH_LITERAL = re.compile(r"['\"](/work/_tensor/oro/private/oro/[^'\"]+)['\"]")
EXTRACTED_ORIGINS = {"r16-497a90f0": "notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/live/matrix.py",
                     "r17-e8bb2e5b": "notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-mixed/live16/matrix.py"}
RESULT_LINE = re.compile(r"->|\| |BUY|ORDER|NO-FINISH|UNFINISHED|DECLINE|nofinish|\bok\b|WRONG|CORRECT", re.I)
ID_KEYS = ("case", "label", "task", "scenario", "variant", "reply", "id", "name", "target")


def local_sources(path: Path, depth=2, seen=None):
    """Driver text plus locally imported modules (same folder, parent, literal sys.path folders)."""
    seen = set() if seen is None else seen
    if path in seen or not path.exists():
        return ""
    seen.add(path)
    text = path.read_text(errors="replace")
    if depth == 0:
        return text
    folders = [path.parent, path.parent.parent] + [Path(p) for p in PATH_LITERAL.findall(text) if Path(p).is_dir()]
    names = set()
    for match in IMPORT.finditer(text):
        names.update([match.group(1)] if match.group(1) else [n.strip().split(" as ")[0] for n in match.group(2).split(",")])
    parts = [text]
    for name in names:
        for folder in folders:
            candidate = folder / (name + ".py")
            if candidate.exists():
                parts.append(local_sources(candidate, depth - 1, seen))
                break
    return "\n".join(parts)


def reviewer_outputs(recovered: dict, arguments):
    """Saved output recorded for this exact argv set in argv-recovery.json (e.g. Anthony's run_all.sh outputs)."""
    rows = []
    for values, relative in zip(recovered["current"], recovered["outputs"]):
        if values != arguments or not relative:
            continue
        path = REAL / relative
        lines = [line for line in path.read_text(errors="replace").splitlines() if line.strip()] if path.exists() else []
        ids = []
        for line in lines[:2000]:
            if line.startswith("{"):
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                key = next((k for k in ID_KEYS if k in row and isinstance(row[k], (str, int))), None)
                if key:
                    ids.append(f"{key}={row[key]}"[:80])
        rows.append({"path": relative, "exists": path.exists(), "lines": len(lines), "case_ids": ids[:200]})
    return rows


def saved_outputs(script: Path, arguments):
    tokens = [re.sub(r"[^A-Za-z0-9]+", "_", a).strip("_") for a in arguments if "/" not in a and len(a) < 40]
    rows = []
    for path in sorted(script.parent.iterdir()):
        name = path.name
        if path == script or not name.startswith((script.stem + ".", script.stem + "_")) or path.suffix not in (".out", ".jsonl", ".json"):
            continue
        if tokens and not all(token in name for token in tokens):
            continue
        text = path.read_text(errors="replace")
        lines = [line for line in text.splitlines() if line.strip()]
        ids = []
        for line in lines[:2000]:
            if line.startswith("{"):
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                key = next((k for k in ID_KEYS if k in row and isinstance(row[k], (str, int))), None)
                if key:
                    ids.append(f"{key}={row[key]}"[:80])
        rows.append({"path": str(path.relative_to(REAL)), "bytes": path.stat().st_size, "lines": len(lines),
                     "result_lines": sum(bool(RESULT_LINE.search(line)) for line in lines),
                     "case_ids": ids[:200], "case_id_count": len(ids)})
    return rows


def episode_split(episodes, current_hashes=frozenset()):
    """Current = a tree implementations/ or miners/ slot, or an external copy whose bytes equal one of the side's six sources."""
    current = historical = 0
    files = Counter()
    for episode in episodes or []:
        candidate = episode.get("candidate") or {}
        file = candidate.get("file") or "unknown"
        files[file] += 1
        if file.startswith(("implementations/", "miners/")) or candidate.get("external_sha256") in current_hashes:
            current += 1
        else:
            historical += 1
    return current, historical, dict(files)


def trace(run: Path, side: str, index: int):
    return rawstore.load_trace(run / side / ("%04d.trace.json" % index))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("historical")
    parser.add_argument("--tests")
    parser.add_argument("--review", default=str(HERE / "ledger-review.json"))
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    run = Path(args.historical)
    manifest = json.loads((run / "manifest.json").read_text())
    report = json.loads((run / "comparison.json").read_text())
    recovery = json.loads((HERE / "argv-recovery.json").read_text())["rows"]
    review = json.loads(Path(args.review).read_text())["scripts"] if Path(args.review).exists() else {}
    hashes = {side: frozenset(row["sha256"] for row in manifest["trees"][side]["sources"].values()) for side in ("control", "current")}
    executed = {}
    for record in report["records"]:
        executed.setdefault(record["script"], []).append(record)
    rows = []
    for entry in manifest["inventory"]:
        script = entry["path"]
        extracted = entry["kind"] == "extracted_entrypoint"
        if entry["kind"] != "driver" and not (extracted and executed.get(script)):
            rows.append({"row": "inventory:" + script, "script": script, "kind": entry["kind"], "reason": entry.get("reason"),
                         "coverage": "not_executed:" + entry["kind"]})
            continue
        path = HERE / "replays" / Path(script).name if extracted else REAL / script
        source = local_sources(path)
        static = {"executes_candidates": extracted or bool(EXEC.search(source)), "current_refs": bool(CURRENT_REF.search(source)),
                  "historical_refs": bool(HIST_REF.search(source)), "heuristic": not extracted}
        recovered = recovery.get(script, {})
        status = recovered.get("status")
        note = review.get(script)
        for record in executed.get(script, []):
            sides = {}
            # R17: control-only runs (--control-only) carry only the control side.
            for side in [name for name in ("control", "current") if name in record["sides"]]:
                data = record["sides"][side]
                loaded = trace(run, side, record["index"])
                current, historical, files = episode_split(loaded["episodes"] if loaded else [], hashes[side])
                sides[side] = {"process_outcome": data["process_outcome"], "timed_out": data["timed_out"],
                               "trace_status": data["trace_status"], "episodes": data["episodes"],
                               "current_candidate_episodes": current, "historical_candidate_episodes": historical,
                               "candidate_files": files}
            expected = ("candidate_traced" if static["executes_candidates"] else "analysis_only")
            if record.get("selector_class") == "historical":
                expected = "immutable_historical_only"
            control = sides["control"]
            current_side = sides.get("current", control)
            if control["timed_out"] or current_side["timed_out"]:
                coverage = "timeout_context"
            elif control["current_candidate_episodes"] and current_side["current_candidate_episodes"]:
                coverage = "covered" if expected == "candidate_traced" else "covered_static_miss"
            elif control["historical_candidate_episodes"]:
                coverage = "immutable_historical_only"
            elif control["process_outcome"] != "process_completed":
                coverage = "unreachable:" + control["process_outcome"]
            elif expected == "candidate_traced":
                coverage = "diagnostic_zero_episode"
            else:
                coverage = "analysis_only"
            origin = REAL / EXTRACTED_ORIGINS[record["arguments"][0]] if extracted else path
            rows.append({"row": "historical:%04d" % record["index"], "script": script, "kind": entry["kind"],
                         "invocation": {"argv": record["arguments"], "env": record.get("environment", {}),
                                        "argv_source": record.get("argv_source", "inventory"),
                                        "argv_provenance": recovered.get("provenance")},
                         "intended": (reviewer_outputs(recovered, record["arguments"]) if recovered.get("outputs")
                                      else saved_outputs(origin, [] if extracted else record["arguments"]) if origin.exists() else []),
                         "item": recovered.get("item"), "adjudication_scope": recovered.get("adjudication_scope"),
                         "intended_scope": ("whole matrix of %s; this invocation runs chunk %s of %s" % (EXTRACTED_ORIGINS[record["arguments"][0]], *record["arguments"][1:]))
                                           if extracted else "saved outputs matched to argv",
                         "candidates_expected": static, "expected": expected, "observed": sides,
                         "category": record["category"], "coverage": coverage, "tags": record.get("tags", []),
                         "review": note,
                         "denominator_episodes": control["current_candidate_episodes"] if coverage in ("covered", "covered_static_miss") else 0})
        if not executed.get(script):
            if status:
                rows.append({"row": "status:" + script, "script": script, "kind": "driver", "expected": status,
                             "reason": recovered.get("reason"), "replacement": recovered.get("replacement"),
                             "coverage": "not_executed:" + status, "review": note})
        for values in recovered.get("historical", []):
            if not any(r["arguments"] == values for r in executed.get(script, [])):
                rows.append({"row": "historical-selector:%s:%s" % (script, " ".join(values)), "script": script, "kind": "driver",
                             "invocation": {"argv": values, "argv_source": "recovered", "argv_provenance": recovered.get("provenance")},
                             "intended": saved_outputs(path, values) if path.exists() else [],
                             "expected": "immutable_historical_only", "coverage": "not_executed:immutable_historical_only"})
    if args.tests:
        tests = Path(args.tests)
        t_manifest = json.loads((tests / "manifest.json").read_text())
        t_hashes = {side: frozenset(row["sha256"] for row in t_manifest["trees"][side]["sources"].values()) for side in ("control", "current")}
        for case in t_manifest["selection"]["replays"]:
            per = {}
            for side in ("control", "current"):
                data = json.loads(rawstore.read_text(tests / side / (case + ".json"), errors="strict"))
                episodes = [e for c in data["cases"] for e in c["episodes"]]
                current, historical, files = episode_split(episodes, t_hashes[side])
                per[side] = {"labels": len(data["cases"]), "episodes": len(episodes), "current_candidate_episodes": current,
                             "historical_candidate_episodes": historical, "candidate_files": files,
                             "error": data.get("error")}
            coverage = ("covered" if per["control"]["current_candidate_episodes"] and per["current"]["current_candidate_episodes"]
                        else "immutable_historical_only" if per["control"]["historical_candidate_episodes"]
                        else "diagnostic_zero_episode")
            rows.append({"row": "replay:" + case, "script": "paired_replays/cases.py:" + case, "kind": "replay_case",
                         "observed": per, "coverage": coverage, "review": review.get("paired_replays/cases.py:" + case),
                         "denominator_episodes": per["control"]["current_candidate_episodes"] if coverage == "covered" else 0})
    summary = {"rows": len(rows), "coverage": dict(Counter(r["coverage"] for r in rows)),
               "executed_invocations": sum(r["row"].startswith("historical:") for r in rows),
               "replay_cases": sum(r["row"].startswith("replay:") for r in rows),
               "episode_denominator": sum(r.get("denominator_episodes", 0) for r in rows),
               "zero_episode_rows_excluded_from_denominator": sum(r["coverage"] in ("diagnostic_zero_episode", "analysis_only") for r in rows),
               "recovered_invocations_executed": sum(r.get("invocation", {}).get("argv_source") in ("recovered", "extracted") and r["row"].startswith("historical:") for r in rows),
               "unreviewed_zero_or_unreachable": sum(r["coverage"].startswith(("diagnostic_zero_episode", "unreachable")) and not r.get("review") for r in rows)}
    with open(args.output, "x", encoding="utf-8") as handle:
        json.dump({"scope": __doc__, "historical_run": str(run), "tests_run": args.tests, "summary": summary, "rows": rows},
                  handle, indent=1, sort_keys=True)
        handle.write("\n")
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
