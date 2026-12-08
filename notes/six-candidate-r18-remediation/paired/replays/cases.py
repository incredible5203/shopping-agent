"""Registry of the R15 assessment's newly confirmed focused cases, in paired form.

Each entry runs inside a materialized tree. `script` is tree-relative. Adapted
drivers live in paired_replays/; unmodified reviewer scripts run from the
tree's adapted copy of notes/review-evidence (absolute root routed, recorded
pins relaxed). Kevin's MIXED selectors `x0:v18`/`x1:v16`/`new` resolve through
his harness `VERSIONS['new']` to this tree's miners/ filename, which holds the
tree's own source bytes; they mean "candidate under test", not a pinned version.
Reviewer selectors for older immutable controls are not used here.
"""
KEVIN_SINGLE = ("r15_multiunit_regr", "r15_quote_fee", "r15_buytool", "r15_approval")
KM = "notes/review-evidence/kevin-probes/r15-62b7640/review-mixed/"
WS = "notes/review-evidence/wesley-probes/round19-62b7640/"

CASES = {}
for name in KEVIN_SINGLE:
    CASES["single-kevin-" + name] = {"script": "paired_replays/single_kevin.py", "argv": [name],
                                     "origin": "notes/six-candidate-r15-assessment/single/replay.py kevin " + name}
for name in ("r19_s6_money_recovery", "r19_s8_appraisal"):
    CASES["single-wesley-" + name] = {"script": WS + "single/" + name + ".py", "argv": [],
                                      "origin": "notes/six-candidate-r15-assessment/single/replay.py wesley " + name}
CASES["single-anthony-focused"] = {"script": "paired_replays/single_anthony.py", "argv": [],
                                   "origin": "notes/six-candidate-r15-assessment/single/focus_anthony.py"}
for phase in ("selection", "effects", "source", "hidden", "money", "explanation"):
    CASES["multi-" + phase] = {"script": "paired_replays/multi_focused.py", "argv": [phase],
                               "origin": "notes/six-candidate-r15-assessment/multi/focused_native.py " + phase
                               if phase != "explanation" else "notes/six-candidate-r15-assessment/multi/explanation-command.txt"}
CASES["mixed-focused"] = {"script": "paired_replays/mixed_focused.py", "argv": [],
                          "origin": "notes/six-candidate-r15-assessment/mixed/focused_replay.py"}
for label, script, argv in (("conflict-x0", "p_conflict.py", ["x0:v18"]), ("conflict-x1", "p_conflict.py", ["x1:v16"]),
                            ("another-x0", "p_another.py", ["x0:v18"]), ("another-x1", "p_another.py", ["x1:v16"]),
                            ("bool-x0", "p_bool.py", ["X0", "new"]), ("bool-x1", "p_bool.py", ["X1", "new"]),
                            ("refresh-x0", "d0_v1b.py", [])):
    CASES["mixed-kevin-" + label] = {"script": KM + script, "argv": argv,
                                     "origin": "notes/six-candidate-r15-assessment/mixed/commands.json kevin-" + label}
CASES["mixed-wesley-appraisal"] = {"script": WS + "mixed/r19_x6_appraisal.py", "argv": [],
                                   "origin": "notes/six-candidate-r15-assessment/mixed/commands.json wesley-appraisal"}
CASES["mixed-wesley-led"] = {"script": "paired_replays/mixed_led.py", "argv": [],
                             "origin": "notes/six-candidate-r15-assessment/mixed/commands.json wesley-led-controls"}


# ---------------------------------------------------------------------------
# R16 assessment replays (notes/six-candidate-r16-assessment; origins and exact
# diffs in replay-origins-r16.json). SINGLE: the archive scripts that
# single/reproduce.py redirected to immutable 497a90f0 controls run directly in
# the tree, whose miners/ files are the candidate under test.
AS16 = "notes/review-evidence/anthony-probes/r16-497a90f0/single/"
KS16 = "notes/review-evidence/kevin-probes/r16-497a90f0/review-single/probes/"
for name in ("a04_compile_deviations", "a05_live_signature", "a06_post_compile", "a07_reply_templates"):
    CASES["r16-single-" + name] = {"script": AS16 + name + ".py", "argv": [],
                                   "origin": "notes/six-candidate-r16-assessment/single/reproduce.py " + name}
for name in ("r16_gates2", "r16_quote_control", "live_indiff"):
    CASES["r16-single-" + name] = {"script": KS16 + name + ".py", "argv": [],
                                   "origin": "notes/six-candidate-r16-assessment/single/reproduce.py " + name}
CASES["r16-single-focused-unit"] = {"script": "paired_replays/r16_single_focused_unit.py",
                                    "argv": ["{root}/notes/review-evidence/anthony-probes/r16-497a90f0/single"],
                                    "origin": "notes/six-candidate-r16-assessment/single/focused-unit-probe.py"}
CASES["r16-multi-reproduce"] = {"script": "paired_replays/r16_multi_reproduce.py", "argv": ["{tmp}/multi-reproduce.json"],
                                "origin": "notes/six-candidate-r16-assessment/multi/reproduce.py"}
CASES["r16-multi-unit-mislabel"] = {"script": "paired_replays/r16_multi_unit_mislabel.py", "argv": ["{tmp}/unit-mislabel.json"],
                                    "origin": "notes/six-candidate-r16-assessment/multi/reproduce_unit_mislabel.py"}
for mode in ("f3", "nopref", "conflict-x0-current", "conflict-x1-current", "conflict-x0-control", "conflict-x1-control"):
    CASES["r16-mixed-" + mode] = {"script": "paired_replays/r16_mixed_probe.py", "argv": [mode],
                                  "origin": "notes/six-candidate-r16-assessment/mixed/probe.py " + mode}

# ---------------------------------------------------------------------------
# R17 assessment replays (notes/six-candidate-r17-assessment; origins/diffs in
# replay-origins-r17.json). SINGLE: adapted replay.py whose current slot is the
# tree's miners/ file. MIXED: the unmodified replay-wrapper.py run from the
# tree's adapted copy; argv makes scratch/version the tree's own candidate.
CASES["r17-assessment-single"] = {"script": "paired_replays/r17_single_assessment_replay.py",
                                  "argv": ["--repo", "{root}", "--output", "{tmp}/r17-single.json"],
                                  "origin": "notes/six-candidate-r17-assessment/single/replay.py"}
for label in ("approval", "compare", "indifference", "p12", "p12-exact-event", "search", "x0-followup", "x1-followup"):
    CASES["r17-assessment-mixed-" + label] = {"script": "notes/six-candidate-r17-assessment/mixed/replay-wrapper.py",
                                              "argv": ["{root}", "{root}/miners", label, "03_mixed_adaptive"],
                                              "origin": "notes/six-candidate-r17-assessment/mixed/replay-wrapper.py " + label}

# R18 assessment replays (notes/six-candidate-r18-assessment/evidence.json V1/V2; update plan §0):
# the 79 recorded real calls of runs 1-3 replayed through this tree's candidates, no paid calls.
R18_REPRO = "notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro/"
for case_id, mode, run, slots, check in (("r18-assessment-v1-run1", "trace", "run1", "S0,M0", "V1"),
                                         ("r18-assessment-v1-run2", "trace", "run2", "S0,M0", "V1 (run2: same S0/M0 goals)"),
                                         ("r18-assessment-v2-run3", "exceptions", "run3", "S1,M1,X0,X1", "V2")):
    CASES[case_id] = {"script": "paired_replays/r18_real_output_replay.py", "argv": [mode, run, slots, "{tmp}/" + case_id],
                      "origin": "notes/six-candidate-r18-assessment/evidence.json " + check + " via " + R18_REPRO + ("replay_trace.py" if mode == "trace" else "replay_exceptions.py") + " " + run}
