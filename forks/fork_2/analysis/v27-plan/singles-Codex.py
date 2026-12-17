"""Offline v27 planning. Run from private/oro with the v26 paid directory.

The paid transcript is replayed only on the unmodified source. Alternative
checks are immediate gate decisions and isolated local shopper replies.
No continuation is scored. No shopper label is used to select a question.
"""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
F = HERE.parents[1]
P = HERE.parent / "v26-paid"
R = runpy.run_path(str(HERE.parent / "v26-build/replay-Codex.py"))
R["PLAN"]["HISTORY"] = json.loads((P / "results-Codex.json").read_bytes())["cells"]
LIB, RW = R["LIB"], R["JUDGE"].RW
PIN = "11dd9b19c0b06ebb5de83baff9fe1bcd2d4bcbc4818a196cdbebe90dd969e221"
VERSIONS = ("v18", "v24", "v25", "v26")
SINGLE = ("smoke-single", "AE")
SEEDS = (0, 11, 17)
ROOTS = ("t-004", "t-325", "t-fc0", "t-6fd", "t-fa3")


def paid(path, ep, disk, rows, clock):
    # Observe the existing decision before dispatch. Gating a one-line order
    # is local to this diagnostic. Never mutate the running agent's decision.
    original = LIB["replay"]
    gates = {}
    def instrument(helper, version, records, episode):
        module = helper["run"].__globals__["module_for"](version)
        hold = module.Loom.purchase_hold
        def probe(a):
            result = hold(a)
            if result or len(a.items) != 1 or len(a.held_cart()) != 1:
                return result
            ident, = a.held_cart()
            missing, signed, absent, proof = [], [], [], []
            for n, need in a.needs_now():
                if n != 1 or a.need_holds(ident, need, True):
                    continue
                key, _, value = need.partition(":")
                missing.append(key)
                if a.review_requirement(ident, 1, need, {ident: 1}, True)["state"] == "proof_required":
                    proof.append(key)
                if not a.prop_pairs(ident, key.strip(), True):
                    absent.append(key)
                reach = module._reach_bound(value)
                if reach and reach[1]:
                    signed.append(key)
            key = a.check_key([ident])
            review = a.objective_reviews.get(key, {})
            gates[len(module._env.world.calls)+1] = dict(missing=missing, signed=signed, absent=absent,
                proof=proof, acknowledged=len(review.get("missing", ())), verdict=a.verdicts.get(key))
            return result
        module.Loom.purchase_hold = probe
        return original(helper, version, records, episode)
    LIB["replay"] = instrument
    try:
        result = R["replay"](path, ep, disk, rows, clock)
    finally:
        LIB["replay"] = original
    return result, gates


def reorder(q):
    parts = RW.listed_properties(q)
    m = re.fullmatch(r"What (.+?) would you like for (.+)\?", q)
    if not m or len(parts) < 2:
        return
    def make(seq):
        return "What " + ", ".join(seq[:-1]) + " or " + seq[-1] + " would you like for " + m[2] + "?"
    if make(parts) != q:
        return
    return (q, make([parts[1], parts[0], *parts[2:]]), make([parts[-1], *parts[:-1]]))


def questions(world):
    for index, q in enumerate(world.messages):
        variants = reorder(q)
        if not variants:
            continue
        shoppers = [RW.SubjectShopper(world.task, seed=seed) for seed in SEEDS]
        for seed, shopper in zip(SEEDS, shoppers, strict=True):
            def revealed(question):
                reply, kind = shopper.reply(question, index)
                return sorted(n["field"] for n in shopper.needs if shopper._is_reveal(reply, n))
            if seed == 0:
                assert shopper.reply(q, index)[0] == world.replies[index]
            yield dict(slot=index+1, seed=seed, fields=RW.listed_properties(q),
                       reveals=[revealed(text) for text in variants])


def study(job):
    root, cell = job
    out = []
    for path, ep, disk, rows in R["records"]("v26", root, cell):
        for clock in (False, True):
            result, gates = paid(path, ep, disk, rows, clock)
            if result["summary"]["exact"]:
                break
        assert result["summary"]["exact"], ep["task"]
        w, a = result["world"], result["agent"]
        steps = [i for i, c in enumerate(w.canonical_calls, 1) if c["name"] == "submit_purchase"]
        assert set(steps) <= gates.keys(), (ep["task"], steps, gates)
        out.append(dict(cell=cell, task=ep["task"], correct=bool(ep["verdict"]["correct"]),
                        ordered=bool(w.orders), steps=steps, gates=[gates[i] for i in steps],
                        questions=list(questions(w)), contacts=len(w.messages),
                        due=len(a.choice_due()), clock=clock, writes=sum(c["name"]=="put_quantity" for c in w.canonical_calls),
                        event=(w.checkout_event or {}).get("ground"), attempts=len(steps),
                        charge=w.orders[0]["charged"] if w.orders else None))
    return out


def archive():
    data = {}
    for folder in ("v24", "v25", "v26"):
        file = HERE.parent / (folder + "-paid") / "episodes-Codex.jsonl"
        for row in map(json.loads, file.read_text().splitlines()):
            if row["cell"] in SINGLE:
                data[row["version"], row["cell"], row["task"]] = row
    assert len(data) == 240
    return data


def comparison(data, rows):
    def grade(r):
        return ("+" if r["ending"] == "ordered" else "-") + {"correct": "C", "needs_not_found": "N",
            "request_not_met": "R", "not_the_best_option": "B", "unjudged": "U"}[r["result"]]
    tasks = sorted({r["task"] for r in rows})
    assert len(tasks) == 30
    matrix = {}
    for task in tasks:
        obs = [[grade(data[v, c, task]) for v in VERSIONS] for c in SINGLE]
        if len(set(sum(obs, []))) > 1:
            matrix[task] = [" ".join(x) for x in obs] + [data["v26", "AE", task]["checkout"].get("ground")]
    return dict(order=list(VERSIONS), columns=["ordinary", "checkout events", "v26 event"],
        legend="+ order, - decline, C correct, N hidden need missed, R request unmet, B suboptimal, U unjudged",
        varying=matrix, invariant_tasks=30-len(matrix))


def interviews(rows):
    results = {}
    for seed in SEEDS:
        sample = [(r, q) for r in rows for q in r["questions"] if q["seed"] == seed]
        arms = {}
        for i, label in enumerate(("original", "second first", "last first")):
            won, lost = [], []
            for r, q in sample:
                left, right = (set(q["reveals"][j]) for j in (0, i))
                key = [r["cell"], r["task"], q["slot"]]
                if right - left:
                    won.append([*key, sorted(right-left)])
                if left - right:
                    lost.append([*key, sorted(left-right)])
            arms[label] = dict(additions=len(won), removals=len(lost),
                               disclosures=sum(len(q["reveals"][i]) for _, q in sample))
            if seed == 0 and i:
                arms[label].update(gained=won, lost=lost)
        results[seed] = dict(slots=len(sample), arms=arms)
    return results


def synthetic():
    mod, _ = runpy.run_path(str(HERE.parent / "v21-instruments/fixture_store.py"))["load"](str(F / "agent_v26.py"))
    cases = [("both", ["±6.00"], True), ("two ends", ["-6.00", "+7.00"], True),
             ("short", ["0.1-0.4"], False), ("one direction", ["-7"], False),
             ("missing", [], False), ("ambiguous", ["6.0"], False),
             ("asymmetric", ["-4", "+8"], False), ("exceeds", ["+/- 8"], True)]
    trials = []
    for label, values, expected in cases:
        boundary = mod._reach_bound("up to +/- 6")
        strict = mod._reach_state(*boundary, values) is True
        loose = mod._reach_state(boundary[0], False, values) is True
        trials.append(dict(case=label, expected=expected, signed=strict, magnitude_only=loose))
    assert all(t["signed"] == t["expected"] for t in trials)
    assert any(t["magnitude_only"] != t["expected"] for t in trials)
    return trials


def report(rows):
    assert len(rows)==60
    data = archive()
    for r in rows:
        rec = data["v26", r["cell"], r["task"]]
        assert (r["correct"], r["charge"]) == (rec["correct"], rec["charged_cents"])
    alternatives = {}
    for field in ("signed", "proof", "missing"):
        hits = [r for r in rows if any(g[field] for g in r["gates"])]
        alternatives[field] = dict(affected_attempts=sum(bool(g[field]) for r in hits for g in r["gates"]),
            prior_wins_at_risk=[r["cell"] + "/" + r["task"] for r in hits if r["correct"]],
            misses_affected=[r["cell"] + "/" + r["task"] for r in hits if not r["correct"]])
    selected = []
    for r in rows:
        if not (r["task"].startswith(ROOTS) or any(g["missing"] for g in r["gates"])):
            continue
        selected.append({k: v for k,v in r.items() if k not in ("questions", "clock", "attempts")})
    return dict(pin=PIN, native_histories=len(rows), provider_clocks=sum(r["clock"] for r in rows),
        purchase_boundaries=sum(r["attempts"] for r in rows), history=comparison(data, rows),
        checkout=dict(arms=alternatives, signed_examples=synthetic(), selected=selected),
        questions=interviews(rows),
        limits=["Counterfactual holds end at the existing purchase gate. An intercepted order is not a recovered score.",
                "One isolated shopper slot per intervention. Same question count. No archived answer follows a change.",
                "The reader uses labels only for evaluation. Reply variation reflects the local replica. No changed grade is inferred.",
                "A signed-range gate and reordered questions are not jointly tested. Do not combine without new continuations."])


def diagnosis(summary, root):
    observed = {}
    for version in ("v24", "v25", "v26"):
        paid = root if version == "v26" else root.parents[1] / ("fork2-" + version + "-2026-12-17/paid")
        for cell in SINGLE:
            folder = paid / f"{cell}-{version}-s0"
            for path in sorted((folder / "worlds").glob("X0-*.json")):
                task = path.stem[3:]
                if not task.startswith(ROOTS):
                    continue
                disk = json.loads(path.read_bytes())
                w, _ = R["JUDGE"].world_for(disk, [task], 0, {})
                assert w.messages == disk["messages"] and w.replies == disk["replies"]
                reveals = [n["field"] for n in w.shopper.needs if any(
                    w.shopper._is_reveal(answer, n) for answer in w.replies)]
                observed.setdefault(task, {}).setdefault(cell, {})[version] = reveals
    assert len(observed) == 5 and all(len(c)==3 for item in observed.values() for c in item.values())
    summary["observed_disclosures"] = observed
    summary["sites"] = dict(interview=[8428,8648,8660,8667,8675,8976,8576],
        choice=[3047,8261], reach=[936,944,12494,12576], review=[13156,12786,12832,12847,12862],
        dispatch=[2424,14314,14282])
    summary["interpretation"] = [
        "A named property late in a compound question can go unanswered. Moving it can also displace another answer. A disclosed need does not guarantee a feasible replacement after stock loss.",
        "Missing strict evidence can survive an approved review. Initial active_review records unknown keys but does not add them to current vetoes. A single unambiguous owner can pass assignments_fit without strict proof.",
        "The signed arm withholds only unproved symmetric bounds. It cannot resolve unsigned ambiguity, implicit units or omitted fields. Use as a safety experiment only. A blanket proof requirement threatens credited recoveries.",
        "Unsettled choose duties also occur on declines. Field ranking, eligibility and nonbinding replies are competing causes. Do not waive shopper consent."
    ]
    return summary


if __name__ == "__main__":
    assert all(sha256((F / name).read_bytes()).hexdigest()==PIN for name in ("agent.py", "agent_v26.py"))
    with ProcessPoolExecutor(max_workers=2) as pool:
        result = [r for batch in pool.map(study, [(Path(sys.argv[1]), c) for c in SINGLE]) for r in batch]
    print(json.dumps(diagnosis(report(result), Path(sys.argv[1])), separators=(",", ":")))
