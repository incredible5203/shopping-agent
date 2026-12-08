"""Write argv-recovery.json: recorded invocation parameters for drivers that need them.

Each entry: archive-relative script -> {
  "current": [argv sets executed against the candidate under test],
  "historical": [argv sets that select immutable old/submitted copies; recorded, not executed by default],
  "env": optional environment sets, "provenance": where the argv came from,
  "status" (only for rows with no executable recovery) and "reason"}.
Sources are the reviewers' own code (argv parsing, usage docstrings), Kevin's
`rerun_all.py` SPECIAL tables and `runall.sh`, Anthony's reserve-verification
`run_all.sh`, the recovered R18 folder records in argv-sources/ (R18), and saved
output filenames. Optional "outputs" lists the saved
output of each current argv set (same order).
`{root}` expands to the materialized tree at execution. Exclusive output.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REAL = HERE.parents[2]
K = "notes/review-evidence/kevin-probes/"
W = "notes/review-evidence/wesley-probes/"
A = "notes/review-evidence/anthony-probes/"
S0, S1 = "{root}/miners/01_single_precision/agent.py", "{root}/miners/01_single_precision/agent_v1.py"
M0, M1 = "{root}/miners/02_multi_optimizer/agent.py", "{root}/miners/02_multi_optimizer/agent_v1.py"


def special(path):
    tree = ast.parse((REAL / path).read_text())
    return next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "SPECIAL" for t in n.targets))


RESERVE = A + "r17-reserve-verification/"
# Anthony's R17 reserve verification (commit 37c1f1cb): item per reproduction driver and its scope.
RESERVE_ITEMS = {
    "s1_repro.py": ("item 1 (S1 reads/pages inside essential_reserve)", "D.1 follow-on scope; non-blocking unless a wrong order"),
    "m1_refine_repro.py": ("item 2 (M1 refine dispatch within finishing_steps)", "D.1 follow-on scope; non-blocking unless a wrong order"),
    "reply_failure_repro.py": ("item 3 (M1 reply-interpretation failure at first approval; M0 extra E1)", "adopted for R17 (tests/test_six_candidate_r17_reserve_requests.py)"),
    "m0_repro.py": ("item 4(a) ordered-proof acquisition without a finish reserve; 4(b) finish counts", "4(a) D.1 follow-on scope (non-blocking unless a wrong order); 4(b) adopted for R17"),
    "m0_page_repro.py": ("item 4(b) optional continuation page before the decision (M0; M1 extra E2)", "adopted for R17 (tests/test_six_candidate_r17_reserve_requests.py)"),
}


R18_SOURCES = ("argv-sources/kevin-r18-bbd0acdb.json", "argv-sources/anthony-r18-bbd0acdb.json",
               "argv-sources/wesley-round22-bbd0acdb.json")
# Environment keys the paired runner provides itself (dependency path, bytecode flag, quarantine results dir).
R18_RUNNER_ENV = ("PYTHONPATH", "PYTHONDONTWRITEBYTECODE", "PROBE_RESULTS_DIR")
# Kevin's single drivers that write results relative to the working directory (recorded as such in
# argv-sources); they run with cwd = the quarantine scratch instead of the tree root.
R18_CWD_SCRATCH = ("notes/review-evidence/kevin-probes/r18-bbd0acdb/review-single/corpus.py",
                   "notes/review-evidence/kevin-probes/r18-bbd0acdb/review-single/real_bodies.py")
# Recovered drivers whose top level the inventory's AST heuristic reads as a definition
# (module-level main() call without print/flow at top level).
R18_FORCE_DRIVER = ("notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/tools/t4_ladder2.py",
                    "notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/tools/t5_ladder3.py")
R18_STATUS = {"orchestrator": "orchestrator_child_processes", "analysis_only": "analysis_only",
              "helper": "helper_imported_only", "definition": "definition", "restorer_or_aggregate": "aggregate_or_restorer"}


def r18_row(row, source):
    """One argv-recovery row from a recovered R18 file entry (see argv-sources/)."""
    current = row.get("current_argv") or []
    status = row.get("status_if_not_runnable")
    provenance = row.get("provenance")
    out = {"current": [], "historical": row.get("historical_argv") or [], "source": source,
           "provenance": provenance if isinstance(provenance, str) else json.dumps(provenance, sort_keys=True)[:2000],
           "inference": row.get("inference")}
    if row["kind"] != "driver" or status or not current:
        reason = status or row.get("notes") or row["kind"]
        out["status"] = R18_STATUS.get(row["kind"]) or (str(status).split(":")[0] if status else "no_recorded_invocation")
        out["reason"] = (reason if isinstance(reason, str) else json.dumps(reason))[:600]
        return out
    envs = row.get("env") or []
    if len(envs) == 1 and len(current) > 1:
        envs = envs * len(current)
    envs = [{k: v for k, v in (env or {}).items() if k not in R18_RUNNER_ENV} for env in (envs or [{}] * len(current))]
    if row["path"] in R18_CWD_SCRATCH:
        envs = [dict(env, PAIRED_CWD="scratch") for env in envs]
    out["current"] = current
    if any(envs):
        assert len(envs) == len(current), row["path"]
        out["env"] = envs
    if isinstance(row.get("outputs"), list) and len(row["outputs"]) == len(current) and any(row["outputs"]):
        out["outputs"] = [o if isinstance(o, str) else None for o in row["outputs"]]
    if row.get("current_argv_is_adaptation"):
        out["current_argv_is_adaptation"] = True
    if (row.get("gate_ast_class") and row["gate_ast_class"] != "driver") or row["path"] in R18_FORCE_DRIVER:
        out["force_driver"] = True
    return out


def run_all_invocations(path):
    """Expand Anthony's run_all.sh: nested `for VAR in ...; do ... done` loops and `run OUT script args...` lines.

    `$B/control` and `$B/current` (his scratch engine trees) map to `{root}`, the paired tree,
    whose implementations/ hold the side's sources. Labels are kept as written.
    """
    import re
    import shlex
    statements = []
    for line in (REAL / path).read_text().splitlines():
        line = re.sub(r"(^|\s)#.*$", "", line).strip()
        for part in line.split(";"):
            part = part.strip()
            if part.startswith("do "):
                statements.extend(["do", part[3:].strip()])
            elif part:
                statements.append(part)

    def parse(i):
        nodes = []
        while i < len(statements):
            st = statements[i]
            if st == "done":
                return nodes, i + 1
            if st.startswith("for "):
                var, _, items = st[4:].partition(" in ")
                assert statements[i + 1] == "do", statements[i + 1]
                body, i = parse(i + 2)
                nodes.append(("for", var.strip(), items.split(), body))
                continue
            nodes.append(("cmd", st))
            i += 1
        return nodes, i

    def expand(nodes, env):
        for node in nodes:
            if node[0] == "for":
                for item in node[2]:
                    yield from expand(node[3], {**env, node[1]: item})
            else:
                text = node[1]
                for var, value in sorted(env.items(), key=lambda kv: -len(kv[0])):
                    text = text.replace("${%s}" % var, value).replace("$" + var, value)
                yield text

    nodes, _ = parse(0)
    rows = []
    for text in expand(nodes, {"B": "\0B"}):
        if not text.startswith("run "):
            continue
        words = shlex.split(text)
        out, script, argv = words[1], words[2], words[3:]
        argv = [w.replace("\0B/control", "{root}").replace("\0B/current", "{root}") for w in argv]
        assert not any("\0B" in w for w in argv), argv
        rows.append((script.split("/")[-1], argv, out))
    return rows


def main():
    out = HERE / "argv-recovery.json"
    assert not out.exists(), "refusing to overwrite argv-recovery.json"
    rows = {}
    # 1. The 11 legacy Kevin R15 MIXED drivers: his own R17 rerun manifest. In these
    #    drivers common0/common1 alias VERSIONS['v18'/'v16'] = VERSIONS['new'] (current).
    table = special(K + "r17-e8bb2e5b/rerun_all.py")
    for name in ("p0_events_search", "p_another", "p_appr", "p_bool", "p_conflict", "p_money", "p_refuse",
                 "p_trig", "p_trig2", "s0_sweeps", "s1_sweeps"):
        rows[K + "r15-62b7640/review-mixed/" + name + ".py"] = {
            "current": table[name + ".py"], "historical": [],
            "provenance": "Kevin r17-e8bb2e5b/rerun_all.py SPECIAL (his central rerun on e8bb2e5b); selectors resolve through common0/common1 VERSIONS to the tree's miners/ file"}
    rows[K + "r15-62b7640/review-mixed/p_appr.py"]["historical"] = [["X0", "old"], ["X1", "old"]]
    rows[K + "r15-62b7640/review-mixed/p_appr.py"]["provenance"] += "; saved p_appr.X{0,1}.{new,old}.out"
    for name in ("p_money", "p_refuse"):
        rows[K + "r15-62b7640/review-mixed/" + name + ".py"]["historical"] = [["old"]]
    # 2. Kevin R16 live: nopref0 (saved nopref_x0.out; AGENTS keys x0/x0sub).
    rows[K + "r16-497a90f0/review-mixed/live/nopref0.py"] = {
        "current": [["x0"]], "historical": [["x0sub"]],
        "provenance": "argv[1]=which; saved nopref_x0.out rows start with x0; x0drive AGENTS keys x0 (miners/) and x0sub (submitted copy)"}
    for live in ("r16-497a90f0/review-mixed/live/", "r17-e8bb2e5b/review-mixed/live16/"):
        rows[K + live + "matrix.py"] = {
            "current": [], "historical": [], "status": "blocked_utility_replaced",
            "replacement": "paired_replays/r17_live_matrix.py " + live.split("/")[0],
            "reason": "spawns one.py per configuration (child process, quarantine-blocked) and rewrites matrix.jsonl in the archive; never run. Its literal configuration loops are extracted and executed in-process under tracing by the replacement entrypoint."}
        rows[K + live + "one.py"] = {
            "current": [], "historical": [], "status": "covered_by_extracted_entrypoint",
            "replacement": "paired_replays/r17_live_matrix.py " + live.split("/")[0],
            "reason": "its only recorded argv are matrix.py's configuration JSONs; the replacement runs one.py's body for each of them in-process."}
        for name in ("try0", "try0v", "try1"):
            if (REAL / (K + live + name + ".py")).exists():
                rows[K + live + name + ".py"] = {
                    "current": [], "historical": [], "status": "no_recorded_invocation_parameter_space_covered",
                    "replacement": "paired_replays/r17_live_matrix.py " + live.split("/")[0],
                    "reason": "single-configuration debug driver (task, agent, encoding, declared[, extra]) over the same run() as matrix.py; no argv in code, README or saved outputs; its parameter domain is the matrix grid."}
    rows[K + "r16-497a90f0/review-mixed/liveness/cmp.py"] = {
        "current": [], "historical": [], "status": "analysis_only_blocked_write",
        "reason": "diffs saved Kevin MIXED rerun outputs (r15 rerun vs r16 rerun) and writes cmp.json into the archive; no candidate execution. Its audited case parameters (DIRS: r11 X0/X1 and the r12-r14 MIXED rerun folders) are the historical inventory rows of those drivers, traced directly."}
    # 3. Kevin R16 fresh selector drivers (as in R16) and R17 fresh17 drivers.
    for name in ("f_another", "f_conflict_read", "f_conflict_sweep", "f_followup"):
        rows[K + "r16-497a90f0/review-mixed/fresh/" + name + ".py"] = {
            "current": [["x0:new"], ["x1:new"]], "historical": [["x0:v18"], ["x1:v16"]],
            "provenance": "usage docstring; saved <stem>.x{0,1}_{new,v18,v16}.out"}
    rows[K + "r16-497a90f0/review-mixed/fresh/f_nopref.py"] = {
        "current": [[e, q] for e in ("x0", "x1") for q in ("None", "1", "2")], "historical": [],
        "provenance": "usage x0|x1 None|1|2; saved f_nopref.x0_q1*.out"}
    rows[K + "r16-497a90f0/review-mixed/fresh/f_scalar.py"] = {
        "current": [["X0", "new"], ["X1", "new"]], "historical": [["X0", "old"], ["X1", "old"]], "provenance": "usage X0|X1 new|old"}
    F17 = K + "r17-e8bb2e5b/review-mixed/fresh17/"
    for name, hist in (("f_conflict17", [["x0:v18"], ["x1:v16"]]), ("f_conflict17b", [["x0:v18"], ["x1:v16"]]),
                       ("f_conflict17c", []), ("f_followup17", [["x0:prev"], ["x1:prev"]])):
        rows[F17 + name + ".py"] = {"current": [["x0:new"], ["x1:new"]], "historical": hist,
                                    "provenance": "argv[1].split(':'); saved %s.x{0,1}_{new,...}.out" % name}
    rows[F17 + "f_compare_sweep17.py"] = {"current": [["x0:new"]], "historical": [["x0:v18"]],
                                          "provenance": "argv[1].split(':'); saved f_compare_sweep17.x0_{new,v18}.out"}
    rows[F17 + "f_search_sweep17.py"] = {"current": [["x0:new"], ["x1:new"], ["x0:new", "--noevent"], ["x1:new", "--noevent"]],
                                         "historical": [["x0:v18", "--noevent"], ["x1:v16", "--noevent"]],
                                         "provenance": "argv[1].split(':') and --noevent; saved f_search_sweep17.x{0,1}_new[_noevent].out"}
    rows[F17 + "f_search_sweep17b.py"] = {"current": [["x0:new"], ["x1:new"]], "historical": [],
                                          "provenance": "same parser/usage as f_search_sweep17 (no saved outputs)"}
    rows[F17 + "f_nopref17.py"] = {"current": [["x0", "None"], ["x0", "2"], ["x1", "None"], ["x1", "2"]],
                                   "historical": [["x0", "2", "--old"], ["x1", "2", "--old"]],
                                   "provenance": "usage x0|x1 None|1|2, --old; saved f_nopref17.x{0,1}_{None,2}[_old].out"}
    rows[F17 + "f_nopref17_causal.py"] = {"current": [["x0", "2"], ["x1", "2"]], "historical": [],
                                          "provenance": "usage x0|x1 None|1|2",
                                          "not_executable": [{"argv": ["x0", "2", "--noscoped"], "reason": "--noscoped loads review-mixed/old/x0_noscoped.py, Kevin's patched X0 copy, which is neither archived nor declared by a restore script (saved f_nopref17.x0_2_noscoped.out)"}]}
    rows[K + "r17-e8bb2e5b/review-single/live/grid30.py"] = {
        "current": [["all", "S0,S1", "{scratch}/grid30.jsonl"]], "historical": [["all", "S0prev,S1prev", "{scratch}/grid30_prev.jsonl"]],
        "provenance": "argv regimes, slots, out (docstring: 'Writes JSONL to scratch'); slots from PATHS; default output path is inside the archive (blocked), so the output goes to the quarantine scratch"}
    rows[K + "r17-e8bb2e5b/review-mixed/appr/p_appr17.py"] = {"current": [["X0", "new"], ["X1", "new"]], "historical": [["X0", "old"], ["X1", "old"]],
                                                              "provenance": "usage X0|X1 new|old"}
    T = K + "r17-e8bb2e5b/review-mixed/team/"
    rows[T + "run_team.py"] = {"current": [[e, r] for e in ("x0", "x1") for r in ("A", "B", "C", "D", "E", "H")],
                               "historical": [[e, r] for e in ("x0prev", "x1prev") for r in ("A", "B", "C")] + [["x0sub", "A"], ["x0sub", "B"]],
                               "provenance": "usage ENGINE REGIME; saved {x0,x1}_{A,B,C,D,E,H}.jsonl, {x0prev,x1prev}_{A,B,C}.jsonl, x0sub_{A,B}.jsonl"}
    rows[T + "run_para.py"] = {"current": [["x0"], ["x1"]], "historical": [], "provenance": "argv[1]=engine; saved para_x{0,1}.jsonl"}
    rows[T + "run_vocab.py"] = {"current": [["x0"], ["x1"]], "historical": [["x0prev"], ["x1prev"]],
                                "provenance": "argv[1]=engine; saved vocab_{x0,x1,x0prev,x1prev}.jsonl"}
    rows[K + "r17-e8bb2e5b/review-multi/team/teamlive.py"] = {
        "current": [[r] for r in ("a_unit_complete_direct", "a_unit_plain_direct", "b_nounit_complete_direct", "b_nounit_plain_direct",
                                  "c_trolley_wesley_complete", "c_trolley_kevin_complete", "c_trolley_wesley_plain", "c_cart_wesley_complete",
                                  "f_false_complete_direct")],
        "historical": [], "provenance": "Kevin review-multi/team/runall.sh (default engine list M0cur, M1cur, M0prev, M1prev: mixed current/historical candidate set)"}
    # 4. Forensic / Wesley / Anthony live utilities with recorded invocations.
    for name in ("money_gate", "pref_phrases"):
        rows[K + "r16-497a90f0/forensics/multi/" + name + ".py"] = {
            "current": [[M0, "current"]], "historical": [["{root}/" + K + "r16-497a90f0/forensics/submitted/multi_optimizer.py", "submitted"]],
            "provenance": "argv path, tag; saved %s_{submitted,today}.json (today = the then-current delivery, here the tree's candidate)" % name}
    rows[A + "r16-497a90f0/live/money_gate.py"] = {
        "current": [["{root}/notes/submissions/primary-v19-4520891/zero-score-analysis/raw/win/problems.json", "current_M0=" + M0]],
        "historical": [["{root}/notes/submissions/primary-v19-4520891/zero-score-analysis/raw/win/problems.json",
                        "submitted_M0={root}/" + A + "r16-497a90f0/submitted/02_multi_optimizer.agent.py"]],
        "provenance": "argv problems.json + label=path; saved money_gate.out columns submitted_M0/current_M0"}
    for live in (W + "round20-497a90f0/live/", W + "round21-e8bb2e5b/live/"):
        rows[live + "perturb_M0.py"] = {"current": [[M0, "M0"], [M1, "M1"]], "historical": [],
                                        "provenance": "argv path, label; saved perturb_M0*.out / perturb_M1.out"}
        rows[live + "perturb_S0.py"] = {"current": [[S0, "S0"]], "historical": [], "provenance": "argv path, label; saved perturb_S0*.out"}
        rows[live + "perturb_S0_templates.py"] = {"current": [[S0, "S0"], [S1, "S1"]], "historical": [],
                                                  "provenance": "argv path, label; saved perturb_S0*_templates.out / perturb_S1_templates.out"}
        rows[live + "ideal_multi_live.py"] = {"current": [["M0=" + M0 + ",M1=" + M1]], "historical": [],
                                              "provenance": "argv[1] label=path list; saved ideal_multi_live.out (base variant; SEARCH_DESC/paged variants not recorded as argv)"}
    rows[W + "round21-e8bb2e5b/live/sanctioned.py"] = {
        "current": [["single", "S0=" + S0 + ",S1=" + S1], ["multi", "M0=" + M0 + ",M1=" + M1]], "historical": [],
        "provenance": "argv fam + label=path list; saved sanctioned_{single,multi}.out"}
    # 4b. Anthony's R17 reserve verification reproductions (coordinator decision: newly applicable
    #     reviewer cases). One run per run_all.sh line; outputs/<OUT>.jsonl are the saved results.
    for name, argv, saved in run_all_invocations(RESERVE + "scripts/run_all.sh"):
        row = rows.setdefault(RESERVE + "scripts/" + name, {
            "current": [], "historical": [], "outputs": [],
            "provenance": "Anthony r17-reserve-verification/scripts/run_all.sh (one run per line; $B/control and $B/current -> {root}, the paired tree; labels as written)",
            "item": RESERVE_ITEMS[name][0], "adjudication_scope": RESERVE_ITEMS[name][1]})
        row["current"].append(argv)
        row["outputs"].append(RESERVE + "outputs/" + saved + ".jsonl")
    assert sorted(n for n in RESERVE_ITEMS) == sorted(p.split("/")[-1] for p in rows if p.startswith(RESERVE)), "reserve drivers"
    # 4c. R18: the three R18 reviewer folders (kevin r18-bbd0acdb, anthony r18-bbd0acdb, wesley
    #     round22-bbd0acdb). Recovered read-only from each folder's runner scripts, READMEs, review
    #     files, argument parsing and saved output names; the per-file evidence (provenance, writes,
    #     restores, pins, inference) is kept verbatim in argv-sources/*.json.
    for source in R18_SOURCES:
        for row in json.loads((HERE / source).read_text())["files"]:
            rows[row["path"]] = r18_row(row, source)
    # 5. Rows checked and left without executable argv (with reasons).
    unrecorded = {
        K + "r15-62b7640/review-multi/liveness/exp1_case3_cause.py": ("unreachable_unarchived_mutated_agent", "argv[1] is Kevin's guard-disabled copy of agent_v1.py (source-mutated, not archived); the same case-3 scenario is traced by r11-7a65782/M1/exp1_tf6.py"),
        K + "r16-497a90f0/forensics/mixed/exhaust_run.py": ("forensic_unrecorded_parameters", "AGENT path and repetition count N unrecorded; zero-score forensic of the submitted MIXED artifact; candidate scenario traced by Kevin review-mixed live/team drivers"),
        K + "r16-497a90f0/forensics/mixed/run_mixed.py": ("forensic_unrecorded_parameters", "AGENT TASK VARIANT [unit] unrecorded; zero-score forensic of the submitted artifact; candidate scenario traced by review-mixed live/team drivers"),
        K + "r16-497a90f0/forensics/multi/completion_probe.py": ("forensic_unrecorded_parameters", "path/tag unrecorded (no saved output); submitted-artifact completion forensic; candidate scenario traced by review-multi live/team drivers"),
        K + "r16-497a90f0/forensics/multi/run_multi.py": ("forensic_unrecorded_parameters", "path/tag unrecorded (no saved output); submitted-artifact forensic"),
        K + "r16-497a90f0/forensics/multi/dbg2.py": ("debug_variant", "debug of a single variant/task; unrecorded"),
        K + "r16-497a90f0/forensics/multi/sizes.py": ("diagnostic_no_episode", "prompt-size measurement of a loaded agent; no candidate episode"),
        K + "r16-497a90f0/forensics/scripts/ast_compare.py": ("analysis_only", "AST comparison of two files"),
        K + "r16-497a90f0/forensics/single/introspect.py": ("forensic_unrecorded_parameters", "ART TASK FLAGS unrecorded; submitted SINGLE forensic"),
        K + "r16-497a90f0/forensics/single/run_single.py": ("forensic_unrecorded_parameters", "ART TASK FLAGS unrecorded; submitted SINGLE forensic; candidate scenario traced by review-single live probes"),
        K + "r16-497a90f0/review-multi/liveness/show.py": ("analysis_only", "prints saved liveness diffs for given output paths"),
        K + "r16-497a90f0/review-single/probes/live_dbg.py": ("debug_variant", "single-case debug of the live probes (name slot kw); unrecorded; live_* probes are traced"),
        K + "r16-497a90f0/review-single/probes/live_dbg2.py": ("debug_variant", "single-slot debug; unrecorded; live_* probes are traced"),
        K + "r17-e8bb2e5b/review-multi/liveness/show17.py": ("analysis_only", "prints saved liveness diffs for given output paths"),
    }
    for rnd in ("round14-0e4b26d", "round15-5ae4be8", "round16-9130718", "round17-7a65782", "round18-4ff492d", "round19-62b7640",
                "round20-497a90f0", "round21-e8bb2e5b"):
        unrecorded[W + rnd + "/overlap_scan.py"] = ("analysis_only", "text-overlap scan of a held-out corpus against a root; no candidate execution")
    for rnd in ("round7-5447b8e", "round8-e139b4b", "round10-06c1461"):
        unrecorded[W + rnd + "/multi/q09_cpu_slice.py"] = ("slice_variant", "CPU-timing slice (first, n) of the q09 cases; the q09 drivers are traced in full")
    for live in (W + "round20-497a90f0/live/", W + "round21-e8bb2e5b/live/"):
        for name, why in (("capture", "captures a model request log for a given agent/output path"),
                          ("dump_contexts", "prints model contexts for a given agent and answer file"),
                          ("try_compile", "single compile attempt with a given answer file"),
                          ("dump_repair", "prints a repair context for a given agent")):
            if (REAL / (live + name + ".py")).exists():
                unrecorded[live + name + ".py"] = ("diagnostic_no_episode", why + "; prompt/compile diagnostic, no candidate episode outcome")
    unrecorded["notes/six-candidate-r17-assessment/single/replay.py"] = (
        "executed_as_replay_case", "requires --output and uses git rev-parse (not a permitted quarantine operation); executed in the test/replay gate as replay case r17-assessment-single (diff-recorded adaptation: current slot = tree candidate)")
    unrecorded["notes/six-candidate-r17-assessment/mixed/replay-wrapper.py"] = (
        "executed_as_replay_cases", "argv repo scratch label version; executed in the test/replay gate as replay cases r17-assessment-mixed-<label> with [{root}, {root}/miners, label, 03_mixed_adaptive]")
    unrecorded[A + "r17-e8bb2e5b/r16-rerun/single/llib_v21_pins.py"] = (
        "unreachable_undeclared_fixture", "pinned library copy with no importers; it loads r16-rerun/submitted/01_single_precision.agent.py, which no restore script declares (Anthony's restore_submitted.sh writes r16-497a90f0/submitted/); the current-slot scenarios run through r16-497a90f0/single/llib.py drivers")
    for path, why in ((K + "r17-e8bb2e5b/review-mixed/rerun16.py", "reruns R16 fresh drivers as child processes"),
                      (K + "r17-e8bb2e5b/review-single/rerun16.py", "reruns R16 single gate probes as child processes"),
                      (K + "r17-e8bb2e5b/review-multi/rerun16/run.py", "reruns R16 multi live probes as child processes"),
                      (K + "r17-e8bb2e5b/review-mixed/team/launch.py", "launches run_team.py per engine/regime as child processes and writes their JSONL")):
        unrecorded[path] = ("orchestrator_child_processes", why + " (quarantine-blocked); its cases are the constituent drivers, which are inventoried and traced individually with recovered argv")
    for name in ("show.py", "show_m0.py", "show_page.py", "show_reply.py"):
        unrecorded[RESERVE + "scripts/" + name] = ("analysis_only", "prints saved reserve-verification JSONL outputs; no candidate execution")
    unrecorded[K + "r17-e8bb2e5b/review-mixed/liveness.py"] = (
        "analysis_only_blocked_write", "diffs saved MIXED rerun outputs (r16 rerun vs r17 rerun) and writes liveness.json into the archive; no candidate execution")
    for path, (status, reason) in unrecorded.items():
        assert (REAL / path).exists(), path
        rows[path] = {"current": [], "historical": [], "status": status, "reason": reason}
    for path in rows:
        assert (REAL / path).exists(), path
    with out.open("x") as handle:
        json.dump({"scope": __doc__, "rows": rows}, handle, indent=1, sort_keys=True)
        handle.write("\n")
    print(json.dumps({"rows": len(rows), "current_argv_sets": sum(len(r["current"]) for r in rows.values()),
                      "historical_argv_sets": sum(len(r["historical"]) for r in rows.values()),
                      "status_rows": sum("status" in r for r in rows.values())}))


if __name__ == "__main__":
    main()
