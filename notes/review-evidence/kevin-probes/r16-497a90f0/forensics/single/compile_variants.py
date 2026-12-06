"""Which plausible honest-but-imperfect compile outputs does submitted SINGLE reject?

Feeds candidate contracts straight into VerificationFSM.compile(candidate=...)
(the same validator the live run applies to both the first compile and the
single repair) for real goals.  Base contract = run_single.compile_contract.
"""
import copy, json, re, sys
ART = sys.argv[1] if len(sys.argv) > 1 else "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/submitted/single_precision.py"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/single/compile_variants_submitted.json"
results = {}
for task in ["t-38edeb49f9", "t-0040fbe66b", "t-6d9462687c"]:
    sys.argv = ["run_single.py", ART, task, "neutral"]
    src = open("/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/single/run_single.py").read().split("LOG = []")[0]
    g = {"__name__": "cv"}
    exec(compile(src, "run_single", "exec"), g)
    h = g["h"]
    mod = h.load_agent(ART, "single_cv_" + task.replace("-", "_"))
    base = g["compile_contract"]({})
    goal = g["goal"]
    nf = next(c for c in base["clauses"] if c["quote"].startswith("Nothing found"))
    narrative = next(c for c in base["clauses"] if c["kind"] == "context")

    def v(fn):
        c = copy.deepcopy(base)
        fn(c)
        return c

    def set_nf(c, kind, targets, drop_proc=False):
        for cl in c["clauses"]:
            if cl["quote"] == nf["quote"]:
                cl["kind"], cl["targets"] = kind, targets
        if drop_proc:
            c["procedures"] = []

    def curly(c):
        cl = next(cl for cl in c["clauses"] if "'" in cl["quote"])
        cl["quote"] = cl["quote"].replace("'", "’")

    variants = {
        "A_honest_baseline": v(lambda c: None),
        "B_nothing_found_unresolved": v(lambda c: set_nf(c, "unresolved", [], True)),
        "C_nothing_found_procedure_no_target": v(lambda c: set_nf(c, "procedure", [], True)),
        "C2_nothing_found_context": v(lambda c: set_nf(c, "context", [], True)),
        "D_one_narrative_sentence_omitted": v(lambda c: c["clauses"].remove(next(x for x in c["clauses"] if x["quote"] == narrative["quote"]))),
        "E_curly_apostrophe_in_one_quote": v(curly),
        "F_complete_false_unrepresentable_duty": v(lambda c: c.update(complete=False)),
        "G_decline_tool_required_arg_unbound": v(lambda c: [t.update(paths={}) for t in c["tools"] if t["name"] == "walk_away"]),
        "H_questions_limit_omitted": v(lambda c: c["rules"].pop("questions_limit")),
        "I_decline_duty_args_empty": v(lambda c: c["procedures"][0].update(args={})),
        "J_kind_paraphrased": v(lambda c: c["items"][0].update(kind=c["items"][0]["kind"].replace("sets", "set").replace("Routers", "WiFi router"))),
        "K_condition_quote_paraphrased": v(lambda c: c["items"][0]["constraints"][0].update(quote=c["items"][0]["constraints"][0]["quote"].replace("has to", "must").replace("'s got to", " must"))),
        "L_no_clause_ledger": v(lambda c: c.pop("clauses")),
        "M_steps_clause_unresolved": v(lambda c: [cl.update(kind="unresolved", targets=[]) for cl in c["clauses"] if "steps" in cl["quote"]]),
        "N_budget_strict_string": v(lambda c: c["rules"].update(budget_strict="false")),
        "O_stock_as_constraint_extra": v(lambda c: c["items"][0]["constraints"].append({"id": "c9", "field": "stock_ok", "op": "eq", "value": True, "unit": "", "hard": True, "quote": next(cl["quote"] for cl in c["clauses"] if cl["targets"] == ["stock"]), "exact": True})),
    }
    rows = {}
    for name, cand in variants.items():
        m = mod.VerificationFSM(h.problem(task), mod.InferenceModelPolicy(), [])
        ok = m.compile(candidate=copy.deepcopy(cand))
        err = m.compile_error
        if isinstance(err, dict):
            err = {k: (v if k != "source" else v[:60] + "...") for k, v in err.items() if k in ("reason", "uncovered", "row", "tool", "missing_required_arguments", "error_class", "source")}
        rows[name] = {"accepted": ok, "compile_error": err}
    results[task] = rows
json.dump(results, open(OUT, "w"), indent=1, default=str)
names = list(next(iter(results.values())).keys())
for n in names:
    print(n.ljust(40), " | ".join(("PASS" if results[t][n]["accepted"] else "REJECT:" + str((results[t][n]["compile_error"] or {}).get("reason", "silent_false"))) for t in results))
