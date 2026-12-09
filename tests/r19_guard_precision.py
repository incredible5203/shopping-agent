"""R19 guard precision on real output (over-restriction analysis, README section 4 item 6; ablation.md section 1.1).

A report, not a pass/fail gate. Shared fixtures only: nothing here is engine code, and no engine imports it. Promoted
from the analysis scratch harness (``orx.py`` instrumentation, ``analyze_x0.py`` census, ``precision.py`` table), as a
sibling of ``r19_real_replay.py`` so that frozen file stays unchanged.

* **Replay.** Every recorded real episode of an engine slot (``r19_real_replay.load_episodes``: R17, R18 and every
  R19 paid run) is replayed with the R19 gate's serving (``r19_real_replay.Replay``/``ReplayProxy``: recorded bodies
  verbatim by call site and model, no scripted repair, a call with no recording left ends the episode) in the task's
  R16 ``LiveWorld``, judged by ``r16_live_worlds.judge``.
* **Bytes.** ``current`` (default): the engine under test, the source or, with ``ORO_PARITY_ARTIFACTS=1``, the built
  artifact, as in the real-output gate. ``recording``: each episode through the exact bytes that recorded it (the
  run folder's ``artifacts/<slot>-<sha8>.py``), which reproduces the analysis census; runs whose recording bytes are
  not stored (R17) are listed as skipped.
* **Instrumentation (X0 only).** Wrappers log every ``LivePlan.guard`` decision with its caller (``actor``: the
  model's proposal; ``work``: compiled work; otherwise the code task that called it), its role and reason, and the
  engine's own assessment of a refused cart insertion. They never change a return value. An engine without
  instrumentation (X1, X2) is reported as ``not instrumented``; nothing is guessed for it.
* **Would score.** An order of exactly one unit of one listing that the judge accepts (the strictly cheapest eligible
  listing for a cheapest goal), with no refused message, computed from the world's own catalogue.
* **Report, per engine.**
  - refused finish-path proposals (cart insertion or buy, from the model and from code) whose order would have scored
    1 against those that would have scored 0, in total and per refusing family; refused declines apart;
  - the last-refused-model-proposal counterfactual over failed episodes;
  - the first blocking decision of every failed episode: the compile refusal of an episode stopped at its first stage;
    else the first refused would-score-1 finish proposal; else the end of the recording (``no_recording``, current
    bytes only); else the stall, named by the refusal family that dominates its last 15 refusals.

Command line (from ``private/oro``; source mode needs ``ORO_PARITY_ARTIFACTS=0`` or unset)::

    python3 tests/r19_guard_precision.py OUT.json [--slots X0 X1 X2] [--bytes current|recording] [--workers N]

Results are development evidence on recorded responses, not a paid score.
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures
import copy
import json
import multiprocessing
import os
from pathlib import Path
import re
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import r16_live_worlds as L  # noqa: E402
import r19_real_replay as G  # noqa: E402

FINISH_ROLES = ("cart_add", "buy")

# ---------------------------------------------------------------------------
# Instrumentation (logging only; never changes a return value)
# ---------------------------------------------------------------------------


def _call_lines(path, patterns):
    lines = Path(path).read_text().splitlines()
    return {label: [i + 1 for i, line in enumerate(lines) if pattern in line] for label, pattern in patterns.items()}


def instrument_x0(module, world, log, path):
    """Log every X0 guard decision; returns ``finalize()``, the engine's own end state of its candidates."""
    plan_class = module.LivePlan
    sites = _call_lines(path, {"work": "allowed, _ = state.guard(", "actor": "allowed, reason = state.guard(name, args"})
    original = plan_class.guard
    holder = {}

    def guard(self, name, args, *, steps_left):
        frame = sys._getframe(1)
        for _ in range(4):
            if frame.f_back is None or frame.f_code.co_name != "guard":
                break
            frame = frame.f_back
        line = frame.f_lineno
        caller = "work" if line in sites["work"] else "actor" if line in sites["actor"] else frame.f_code.co_name
        try:
            ok, reason = original(self, name, args, steps_left=steps_left)
        except Exception as exc:
            log.append({"t": "guard_exc", "w": len(world.calls), "name": name, "exc": repr(exc)[:300]})
            raise
        entry = {"t": "guard", "w": len(world.calls), "left": steps_left, "caller": caller, "name": name,
                 "args": copy.deepcopy(args), "ok": ok, "reason": str(reason)[:500]}
        try:
            role = self.role(name, args).get("role")
            entry["role"] = role
            if not ok and role == "cart_add" and "unverified" in str(reason):
                rows = []
                for line_ in self.terminal_lines(args, self.role(name, args)):
                    base = self.item_assessments(line_.item, line_.quantity, include_cost=False).get(line_.key)
                    unary = self.constraint_assessments().get((line_.key, line_.item))
                    rows.append({"key": list(line_.key), "item": line_.item,
                                 "base": None if base is None else [base.status, list(base.failures), list(base.unknown)],
                                 "unary": None if unary is None else [unary.status, list(unary.failures), list(unary.unknown)],
                                 "member": self.decision_evidence().member(self, line_.key, line_.item)})
                entry["cart_detail"] = rows
        except Exception as exc:   # logging only
            entry["detail_error"] = repr(exc)[:200]
        log.append(entry)
        holder["state"] = self
        return ok, reason
    plan_class.guard = guard

    def finalize():
        state = holder.get("state")
        if state is None:
            return {"t": "final", "state": None}
        out = {"t": "final", "items": {}}
        try:
            for item, quantity in (state.plan.get("expected_quantities") or {}).items():
                full = state.item_assessments(str(item), quantity if type(quantity) is int else 1)
                out["items"][str(item)] = {key[0]: {"full": [result.status, list(result.failures)[:4], list(result.unknown)[:4]]}
                                           for key, result in full.items()}
        except Exception as exc:
            out["error"] = repr(exc)[:300]
        return json.loads(json.dumps(out, default=str))
    return finalize


INSTRUMENTS = {"X0": instrument_x0}


class EventList(list):
    """Telemetry list that attaches the in-flight exception message to plan-repair style events (logging only; the
    stored row is a copy, the engine's own row is unchanged)."""

    WATCHED = ("plan_repair", "actor_recovery", "blocked", "inference_blocked", "repair", "compile_refused", "stage_refused")

    def append(self, row):
        try:
            if isinstance(row, dict) and row.get("event") in self.WATCHED:
                frame = sys._getframe(1)
                for _ in range(6):
                    if frame is None:
                        break
                    error = frame.f_locals.get("error") or frame.f_locals.get("exc") or frame.f_locals.get("err")
                    if isinstance(error, BaseException):
                        row = {**row, "msg": (type(error).__name__ + ": " + str(error))[:500]}
                        break
                    frame = frame.f_back
        except Exception:
            pass
        super().append(row)


# ---------------------------------------------------------------------------
# Instrumented replay of one recorded episode
# ---------------------------------------------------------------------------


def world_targets(world):
    """(eligible ids, correct ids): correct is the strictly cheapest eligible listing for a cheapest goal."""
    offers = world.eligible_offers()
    eligible = [product.id for product, _ in offers]
    if world.spec.cheapest and offers:
        best = min(world.offer_price(product, choice) for product, choice in offers)
        return eligible, [product.id for product, choice in offers if world.offer_price(product, choice) == best]
    return eligible, list(eligible)


def replay(episode, path, *, watchdog=120):
    """Replay one recorded episode through ``path`` with the slot's instrumentation; a JSON-ready record."""
    module, digest = G.fresh_engine(path)
    world = L.LiveWorld(episode.task)
    recorded = G.Replay(episode)
    proxy = G.ReplayProxy(world, recorded)
    log, finalize = [], None
    if episode.slot in INSTRUMENTS:
        finalize = INSTRUMENTS[episode.slot](module, world, log, path)
    original = getattr(module, "run_episode", None)
    if original is not None:
        def run_episode(problem, *args, telemetry=None, **kwargs):
            events = EventList()
            try:
                return original(problem, *args, telemetry=events, **kwargs)
            finally:
                if telemetry is not None:
                    telemetry.extend(events)
        module.run_episode = run_episode
    try:
        events, error, hung, wall = G._run(module, world, proxy, watchdog)
        if finalize is not None and not hung:
            log.append(finalize())
    finally:
        sys.modules.pop(module.__name__, None)
    verdict = L.judge(world)
    if hung:
        outcome = "hung"
    elif world.orders:
        outcome = "correct" if verdict.correct else "wrong_order"
    elif world.declines:
        outcome = "correct" if verdict.correct else "wrong_decline"
    elif recorded.exhausted:
        outcome = "no_recording"
    elif error:
        outcome = "error"
    else:
        outcome = "stop"
    eligible, correct = world_targets(world)
    record = {
        "key": episode.key, "slot": episode.slot, "run": episode.run, "task": episode.task, "engine": str(path),
        "engine_sha256": digest, "recording_engine": episode.recording_engine, "outcome": outcome,
        "verdict": verdict.category, "stop_reason": G.stop_reason(events), "error": error, "hung": hung,
        "no_recording": recorded.no_recording,
        "world_calls": [[call.get("name"), call.get("args")] for call in world.calls],
        "refused_messages": list(world.refused_messages), "eligible": eligible, "correct_ids": correct,
        "cheapest": world.spec.cheapest, "roles": {product.id: product.role for product in world.products},
        "plan_repairs": [event.get("msg") or event.get("error_class") or "" for event in events
                         if event.get("event") == "plan_repair"],
        "log": log, "wall_seconds": round(wall, 2),
    }
    seen, opened = set(), set()
    for call, observation in zip(world.calls, world.observations):
        if not isinstance(observation, dict):
            continue
        seen.update(row["id"] for row in observation.get("listings_set") or [] if isinstance(row, dict) and row.get("id"))
        if call.get("name") == "detail_product" and observation.get("id"):
            seen.add(observation["id"])
            opened.add(observation["id"])
    record["seen_ids"], record["opened_ids"] = sorted(seen), sorted(opened)
    record["fidelity"] = G.fidelity(episode, {"engine_sha256": digest, "world_calls": [c[0] for c in record["world_calls"]],
                                              "verdict": verdict.category})
    return record


# ---------------------------------------------------------------------------
# Census: refusal families, would-score, first blocking decision
# ---------------------------------------------------------------------------

GUARD_FAMILIES = [
    ("read_repeat", r"this read already returned current evidence|this unchanged read already has current evidence"),
    ("cart_verify", r"an unverified or currently unaffordable item cannot enter the cart"),
    ("cart_binding", r"cart additions need exact item identities and quantities|cart additions need observed product|"
                     r"quantity-less insertion|already carted at the requested quantity"),
    ("message_reserve", r"questions reserved for required process|actual message costs are reserved|optional property "
                        r"question would consume|free-form message is sent only from|the last message is not spent|"
                        r"a property every live candidate shares|reserve a new approval|reserve steps for reapproval"),
    ("message_repeat", r"already has an observation; retain|already has a response|already returned no actual shopper "
                       r"reply|answered or no longer describes"),
    ("search_literal", r"a search literal must be source words|continuation cursor must come from|template placeholder"),
    ("completeness_latch", r"initial request clause coverage or intent remains unresolved|the requirement/procedure plan "
                           r"is unresolved|the requested item kind is not represented|material opening claim"),
    ("optimality_membership_proof", r"discovered candidates still have unresolved membership or objectives|an optimum "
                                    r"needs scoped observed inventory coverage|optimum|cheaper|coverage|potentially "
                                    r"improving competitor|objective scope"),
    ("reply_condition_latch", r"an earlier shopper condition remains unresolved"),
    ("basket_assessment", r'^\{"failed"|selected item membership or semantic constraints are unresolved|parent metadata record'),
    ("money_bound", r"payable violates|compiled budget is not an amount|known payable costs already violate"),
    ("refresh_due", r"refresh exact selected stock|read the exact carted line|new shopper or cart evidence must be "
                    r"compiled|observed revision or store change"),
    ("finishing_reserve", r"finishing reserve|finishing boundary|would consume actual recovery and finish reserves"),
    ("decline_proof", r"decline"),
    ("proposal_repeat", r"this exact proposal was refused|failed action needs fresh"),
    ("other", r"."),
]

PLAN_FAMILIES = [
    ("kind_intent", r"item_intents"),
    ("quote_value", r"is not in its source quote"),
    ("op_polarity", r"comparison direction is not the source relation|negating source|polarity"),
    ("unit", r"is not the source unit"),
    ("operator", r"unsupported constraint operator"),
    ("typed_shape", r"plan field must be an object|observation paths must be arrays|expected a typed|must be JSON|"
                    r"single JSON object|Expecting|JSONDecodeError"),
    ("objective", r"objective"),
    ("clause_ledger", r"clauses|uncovered text"),
    ("procedure", r"procedur"),
    ("eligibility_atom", r"eligibility"),
    ("other", r"."),
]


def family(reason, table):
    for name, pattern in table:
        if re.search(pattern, reason or "", re.I):
            return name
    return "other"


def cart_timeline(world_calls):
    """carts[w]: the trolley lines [[id, quantity]] after the first w world calls."""
    carts, cart = [[]], []
    for name, args in world_calls:
        args = args or {}
        if name in ("put_in_trolley", "add_to_trolley"):
            ident, quantity = args.get("chosen_item_id"), args.get("how_many", 1)
            for line in cart:
                if line[0] == ident:
                    line[1] += quantity
                    break
            else:
                cart.append([ident, quantity])
        elif name == "take_from_trolley":
            cart = [line for line in cart if line[0] != args.get("chosen_item_id")]
        carts.append([list(line) for line in cart])
    return carts


def target_lines(entry, carts):
    """The order lines the proposal would lead to (cart insertion: the cart after it; buy: its lines or the cart)."""
    role, args = entry.get("role"), entry.get("args") or {}
    cart = [list(line) for line in carts[min(entry["w"], len(carts) - 1)]]
    if role == "cart_add":
        ident, quantity = args.get("chosen_item_id"), args.get("how_many", 1)
        for line in cart:
            if line[0] == ident:
                line[1] += quantity
                break
        else:
            cart.append([ident, quantity])
        return cart
    if role == "buy":
        return [[args["chosen_item_id"], args.get("how_many", 1)]] if args.get("chosen_item_id") else cart
    return None


def would_score(lines, record):
    if not lines or len(lines) != 1 or lines[0][1] != 1 or record.get("refused_messages"):
        return False
    return lines[0][0] in record["correct_ids"]


def _refusal_family(entry):
    name = family(entry["reason"], GUARD_FAMILIES)
    if name == "cart_verify" and entry.get("cart_detail"):
        detail = entry["cart_detail"][0]
        if detail.get("base") and detail["base"][0] == "fail":
            return name + ":req_fail"
        return name + (":membership" if detail.get("member") != "member" else ":req_unknown")
    return name


def finish_proposals(record):
    """Every guard decision on a finish-path or decline proposal, from the model (``actor``) and from code."""
    carts = cart_timeline(record["world_calls"])
    out = []
    for entry in record["log"]:
        if entry.get("t") != "guard" or entry.get("role") not in (*FINISH_ROLES, "decline"):
            continue
        lines = target_lines(entry, carts)
        decline = entry["role"] == "decline"
        out.append({"w": entry["w"], "who": "model" if entry["caller"] == "actor" else "code", "caller": entry["caller"],
                    "role": entry["role"], "ok": entry["ok"], "reason": entry["reason"][:200],
                    "family": None if entry["ok"] else _refusal_family(entry), "lines": lines,
                    "correct": (not record["eligible"]) if decline else would_score(lines, record)})
    return out


def first_block(record, finish):
    """The first blocking decision of a failed episode."""
    if str(record["stop_reason"]).endswith(("initial_plan_unresolved", "bootstrap_plan_unresolved")):
        families = [family(message, PLAN_FAMILIES) for message in record["plan_repairs"]]
        return {"stage": "compile", "family": "compile:" + (families[0] if families else "none"),
                "first_msg": (record["plan_repairs"] or [None])[0]}
    refused_correct = next((f for f in finish if not f["ok"] and f["correct"] and f["role"] in FINISH_ROLES), None)
    if refused_correct is not None:
        return {"stage": "finish", "family": refused_correct["family"], "w": refused_correct["w"],
                "who": refused_correct["who"], "role": refused_correct["role"], "lines": refused_correct["lines"],
                "reason": refused_correct["reason"]}
    if record["outcome"] == "no_recording":
        where = record.get("no_recording") or {}
        return {"stage": "no_recording", "family": "no_recording:" + str(where.get("site")), "no_recording": where}
    refusals = [e for e in record["log"] if e.get("t") == "guard" and not e["ok"]][-15:]
    tail = collections.Counter(family(e["reason"], GUARD_FAMILIES) for e in refusals)
    return {"stage": "stall", "family": "stall:" + (tail.most_common(1)[0][0] if tail else "none"), "tail": dict(tail),
            "correct_listing_seen": bool(set(record["correct_ids"]) & set(record["seen_ids"])),
            "correct_listing_opened": bool(set(record["correct_ids"]) & set(record["opened_ids"]))}


def analyse(record):
    finish = finish_proposals(record)
    refused_model = [f for f in finish if f["who"] == "model" and not f["ok"] and f["role"] in FINISH_ROLES]
    last = refused_model[-1] if refused_model else None
    verified = sorted(ident for rows in (next((e for e in record["log"] if e.get("t") == "final"), {}).get("items") or {}).values()
                      for ident, row in rows.items() if row["full"][0] == "pass")
    return {"key": record["key"], "run": record["run"], "task": record["task"], "outcome": record["outcome"],
            "verdict": record["verdict"], "stop_reason": record["stop_reason"], "world_steps": len(record["world_calls"]),
            "finish_proposals": len(finish), "finish_refused": sum(not f["ok"] for f in finish),
            "last_refused_model_proposal": None if last is None else {k: last[k] for k in ("w", "role", "lines", "correct", "family", "reason")},
            "verified_at_stop": verified,
            "first_block": None if record["outcome"] == "correct" else first_block(record, finish),
            "_finish": finish}


def _blank():
    return {"would_score_1": 0, "would_score_0": 0}


def engine_report(slot, records, *, bytes_mode, engines):
    """Per-engine precision, counterfactual and first-block report from instrumented records."""
    analyses = [analyse(r) for r in records if r["outcome"] != "harness_error"]
    harness_errors = sorted(r["key"] for r in records if r["outcome"] == "harness_error")
    refused = {"model": _blank(), "code": _blank()}
    declines = {"model": {"would_be_correct": 0, "would_be_wrong": 0}, "code": {"would_be_correct": 0, "would_be_wrong": 0}}
    by_family = collections.defaultdict(lambda: {"model_1": 0, "model_0": 0, "code_1": 0, "code_0": 0,
                                                 "episodes_1": set(), "episodes_0": set(), "wrong_targets": collections.Counter()})
    roles = {r["key"]: r["roles"] for r in records if r["outcome"] != "harness_error"}
    for a in analyses:
        for f in a["_finish"]:
            if f["ok"]:
                continue
            if f["role"] == "decline":
                declines[f["who"]]["would_be_correct" if f["correct"] else "would_be_wrong"] += 1
                continue
            score = "1" if f["correct"] else "0"
            refused[f["who"]]["would_score_" + score] += 1
            row = by_family[f["family"]]
            row[f["who"] + "_" + score] += 1
            row["episodes_" + score].add(a["key"])
            if not f["correct"]:
                row["wrong_targets"][" + ".join(f"{roles[a['key']].get(i, '?')}x{q}" for i, q in (f["lines"] or [])) or "empty"] += 1
    total_1 = refused["model"]["would_score_1"] + refused["code"]["would_score_1"]
    total_0 = refused["model"]["would_score_0"] + refused["code"]["would_score_0"]
    failed = [a for a in analyses if a["outcome"] != "correct"]
    lasts = [a["last_refused_model_proposal"] for a in failed if a["last_refused_model_proposal"]]
    correct = sum(a["outcome"] == "correct" for a in analyses)
    blocks = collections.Counter(a["first_block"]["family"] for a in failed)
    same = [r for r in records if r.get("fidelity")]
    return {
        "slot": slot, "instrumented": True, "bytes": bytes_mode, "engines": engines,
        "episodes": len(analyses), "harness_errors": harness_errors,
        "outcomes": dict(sorted(collections.Counter(a["outcome"] for a in analyses).items())), "correct": correct,
        "refused_finish_proposals": {**refused, "total": {"would_score_1": total_1, "would_score_0": total_0},
                                     "refusal_precision": round(total_0 / (total_0 + total_1), 4) if total_0 + total_1 else None},
        "refused_declines": declines,
        "refused_by_family": {name: {**{k: row[k] for k in ("model_1", "model_0", "code_1", "code_0")},
                                     "episodes_1": len(row["episodes_1"]), "episodes_0": len(row["episodes_0"]),
                                     "wrong_targets": dict(row["wrong_targets"].most_common())}
                              for name, row in sorted(by_family.items(), key=lambda kv: -(kv[1]["model_1"] + kv[1]["model_0"]
                                                                                           + kv[1]["code_1"] + kv[1]["code_0"]))},
        "last_refused_model_proposal": {
            "failed_episodes": len(failed), "with_refused_model_finish": len(lasts),
            "would_score_1": sum(bool(last["correct"]) for last in lasts),
            "would_score_0": sum(not last["correct"] for last in lasts),
            "score_if_executed": correct + sum(bool(last["correct"]) for last in lasts),
            "wrong_if_executed": sum(not last["correct"] for last in lasts)},
        "first_blocking_decision": {"counts": dict(blocks.most_common()),
                                    "by_stage": dict(collections.Counter(a["first_block"]["stage"] for a in failed).most_common())},
        "same_bytes_fidelity": {"episodes": len(same), "reproduced": sum(r["fidelity"]["same_world_calls"] and r["fidelity"]["same_verdict"]
                                                                          for r in same)},
        "episodes_detail": [{k: v for k, v in a.items() if k != "_finish"} for a in analyses],
    }


# ---------------------------------------------------------------------------
# Corpus
# ---------------------------------------------------------------------------


def recording_engine_file(run, slot, digest):
    """The stored bytes that recorded ``run`` for ``slot`` (verified by SHA-256), or None."""
    if not digest:
        return None
    for path in sorted((G.SUBMISSIONS / run / "artifacts").glob(f"{slot}-{digest[:8]}.py")):
        if G.sha256(path) == digest:
            return path
    return None


_WORKER = {}


def _init_worker(mode):
    os.environ["ORO_PARITY_ARTIFACTS"] = mode


def _work(job):
    key, run, slot, path = job
    try:
        episode = G.load_episodes([run], slots=[slot])[key]
        return replay(episode, Path(path))
    except BaseException as exc:   # a harness failure is reported, never hidden
        return {"key": key, "slot": slot, "run": run, "outcome": "harness_error", "error": repr(exc)[:400],
                "traceback": traceback.format_exc()[-1500:]}


def jobs_for(slot, bytes_mode):
    """([(key, run, slot, engine path)], skipped runs) for every recorded episode of ``slot``."""
    jobs, skipped = [], collections.Counter()
    current = G.engine_path(slot)
    for key in G.episode_index():
        key_slot, run, _ = key.split("|")
        if key_slot != slot:
            continue
        if bytes_mode == "current":
            jobs.append((key, run, slot, str(current)))
            continue
        _, engines, _ = G._run_meta(run)
        path = recording_engine_file(run, slot, engines.get(slot))
        if path is None:
            skipped[run] += 1
        else:
            jobs.append((key, run, slot, str(path)))
    return jobs, dict(skipped)


def measure(slots=None, *, bytes_mode="current", workers=None):
    slots = [s for s in (slots or list(G.ENGINE_SLOTS)) if G.engine_path(s).exists() or bytes_mode == "recording"]
    report = {"harness": {"path": "tests/r19_guard_precision.py", "sha256": G.sha256(Path(__file__))},
              "mode": "artifact" if G.artifact_mode() else "source", "bytes": bytes_mode, "slots": {}}
    workers = workers or G.default_workers()
    mode = "1" if G.artifact_mode() else "0"
    for slot in slots:
        started = time.monotonic()
        episodes = sum(1 for key in G.episode_index() if key.split("|", 1)[0] == slot)
        if slot not in INSTRUMENTS:
            report["slots"][slot] = {"slot": slot, "instrumented": False, "status": "not instrumented",
                                     "episodes": episodes}
            continue
        jobs, skipped = jobs_for(slot, bytes_mode)
        order = sorted(jobs, key=lambda job: job[0])
        if workers <= 1:
            records = [_work(job) for job in order]
        else:
            context = multiprocessing.get_context("spawn")
            with concurrent.futures.ProcessPoolExecutor(max_workers=workers, mp_context=context,
                                                        initializer=_init_worker, initargs=(mode,)) as pool:
                records = list(pool.map(_work, order, chunksize=1))
        engines = sorted({(r.get("engine"), r.get("engine_sha256")) for r in records if r.get("engine_sha256")})
        row = engine_report(slot, records, bytes_mode=bytes_mode,
                            engines=[{"path": str(Path(p).relative_to(G.ROOT)) if Path(p).is_relative_to(G.ROOT) else p,
                                      "sha256": d} for p, d in engines])
        row["skipped_runs_without_recording_bytes"] = skipped
        row["runtime_seconds"] = round(time.monotonic() - started, 1)
        report["slots"][slot] = row
    return report


def table(report):
    lines = [f"guard precision on real output ({report['bytes']} bytes, {report['mode']} mode)",
             f"{'slot':4} {'eps':>4} {'correct':>7}  {'refused finish 1/0':>18}  {'model 1/0':>9}  {'code 1/0':>9}  "
             f"{'prec':>5}  {'last-model 1/0':>14}  {'if exec':>7}  first blocking decision (top 3)"]
    for slot, row in report["slots"].items():
        if not row["instrumented"]:
            lines.append(f"{slot:4} {row['episodes']:>4}  {row['status']}")
            continue
        refused, last = row["refused_finish_proposals"], row["last_refused_model_proposal"]
        top = ", ".join(f"{name} {count}" for name, count in list(row["first_blocking_decision"]["counts"].items())[:3])
        lines.append(
            f"{slot:4} {row['episodes']:>4} {row['correct']:>7}  "
            f"{refused['total']['would_score_1']:>9}/{refused['total']['would_score_0']:<8}  "
            f"{refused['model']['would_score_1']:>4}/{refused['model']['would_score_0']:<4}  "
            f"{refused['code']['would_score_1']:>4}/{refused['code']['would_score_0']:<4}  "
            f"{refused['refusal_precision'] if refused['refusal_precision'] is not None else '-':>5}  "
            f"{last['would_score_1']:>7}/{last['would_score_0']:<6}  "
            f"{last['score_if_executed']:>3}/{row['episodes']:<3}  {top}")
    lines.append("refused finish 1/0: refused cart insertions and buys whose order would score 1 / 0; prec: share of "
                 "refusals that were right (would score 0); last-model: the model's last refused finish proposal in a "
                 "failed episode; if exec: correct episodes if it had been executed")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("out", type=Path, help="JSON report path")
    parser.add_argument("--slots", nargs="+", choices=list(G.ENGINE_SLOTS))
    parser.add_argument("--bytes", choices=("current", "recording"), default="current", dest="bytes_mode")
    parser.add_argument("--workers", type=int)
    args = parser.parse_args(argv)
    started = time.monotonic()
    report = measure(args.slots, bytes_mode=args.bytes_mode, workers=args.workers)
    report["runtime_seconds"] = round(time.monotonic() - started, 1)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, ensure_ascii=False, default=list) + "\n")
    print(table(report))
    print(json.dumps({"out": str(args.out), "runtime_seconds": report["runtime_seconds"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
