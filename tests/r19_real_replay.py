"""R19 offline real-output gate for the X family (R19 plan section 2; standing instruction "real output first").

Shared fixtures only: nothing here is engine code, and no engine imports it.

* **Inputs.** Every recorded real model response of an X-family episode:
  - the December 7 paid reproduction (R17 runs 1-3) and the December 8 paid runs (R18 runs 1-5), read-only and
    pinned by SHA-256 (``PINNED_INPUTS``);
  - every R19 paid run, discovered at run time (``notes/submissions/r19-paid-eval-*/run*/calls.jsonl``). Only
    episodes whose summary line is already in the run's ``episodes.jsonl`` are used, so a run in progress
    contributes its finished episodes only.
* **World.** Each episode is replayed in the world of its task, the R16 ``LiveWorld(task)`` the paid runners used,
  judged by ``r16_live_worlds.judge``. Environment calls and shopper replies come from the world as usual.
* **Model calls.** Each recorded response is served verbatim (exact upstream body, HTTP status, transport error or
  cap) to the request of the same call site and the same model, in recorded order. Call sites are per engine
  (``SITE_RULES``) and keep a cited repair apart from a fresh request (``x0.compile`` / ``x0.compile.repair`` /
  ``x0.plan`` / ``x0.plan.repair`` / ``x0.actor``; ``x1.first`` / ``x1.first.repair`` / ``x1.turn`` /
  ``x1.turn.repair``), so a repair is answered only by a recorded repair answer. There is NO scripted repair and NO
  honest stand-in: a model call whose recording has run out ends the episode at once (no further model or
  environment call is served) and the episode is counted as ``no_recording``, separately from real stops.
* **Engine-specific.** Recordings are made with each engine's own prompts, so an engine is replayed only on its own
  slot's episodes. A new engine (X2) has none until its first paid run lands.
* **Engines.** The source (``implementations/mixed_adaptive/...``) by default, the built artifact with
  ``ORO_PARITY_ARTIFACTS=1``. ``ENGINE_SLOTS`` is the extensible slot table; a slot is active when its engine file
  exists.
* **Report.** Per engine slot: episodes, first-stage acceptance and its path (as-is, after a real repair, after an
  uncited retry, refused, no recording), first world action, completion (verdict correct), wrong orders, wrong
  declines, ``no_recording`` by call site, real stops by reason, errors and watchdog expiries; per input run; and the
  replay fidelity of episodes whose recording was made by the exact bytes under test.
* **Baseline.** ``notes/six-candidate-r19-remediation/real-output-baseline.json`` freezes the per-episode outcomes
  and the completion and first-world-action counts measured on the R19 starting heads (X0 v24 ``e1b45f36``, X1 v21
  ``332f09d9``). Runs that land later are added with ``add-runs``; existing entries are never rewritten. An episode
  whose loss is unmeasurable rather than regressed (a plan-required routing change reaching a call site and model no
  recording holds) is excluded only through the append-only ``adjudications`` list, after an independent decision.

Command line (from ``private/oro``; source mode needs ``ORO_PARITY_ARTIFACTS=0`` or unset)::

    python3 tests/r19_real_replay.py run [--out FILE] [--workers N] [--slots X0 X1]
    python3 tests/r19_real_replay.py freeze-baseline      # once, on the starting heads
    python3 tests/r19_real_replay.py add-runs             # add finished runs not yet in the baseline

Results are development evidence on recorded responses, not a paid score.
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures
import copy
from dataclasses import dataclass, field
import datetime
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import sys
import threading
import time
from types import ModuleType, SimpleNamespace
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import r16_live_worlds as L  # noqa: E402

ROOT = L.ROOT
SUBMISSIONS = ROOT / "notes/submissions"
BASELINE = ROOT / "notes/six-candidate-r19-remediation/real-output-baseline.json"
R19_GLOB = "r19-paid-eval-*/run*/calls.jsonl"

# ---------------------------------------------------------------------------
# Engine slots (extensible: a later X agent adds one row and, if needed, a site rule)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class EngineSlot:
    slot: str
    source: str      # repository path of the source (source mode)
    artifact: str    # repository path of the built artifact (ORO_PARITY_ARTIFACTS=1)
    first_stage: tuple   # call sites of the engine's first stage
    first_stage_exit: tuple   # a request at one of these sites shows the first stage was accepted


ENGINE_SLOTS = {
    "X0": EngineSlot("X0", "implementations/mixed_adaptive/agent.py", "miners/03_mixed_adaptive/agent.py",
                     ("x0.compile", "x0.compile.repair"), ("x0.actor", "x0.plan", "x0.plan.repair")),
    "X1": EngineSlot("X1", "implementations/mixed_adaptive/alternate.py", "miners/03_mixed_adaptive/agent_v1.py",
                     ("x1.first", "x1.first.repair"), ("x1.turn", "x1.turn.repair")),
    # X2 (hot5): the source path the R19 pre-check uses; the artifact name follows plan section 7.
    "X2": EngineSlot("X2", "implementations/mixed_adaptive/x2.py", "miners/03_mixed_adaptive/agent_v2.py",
                     (), ()),
}
# The R19 starting heads (plan section 1). The baseline is measured on exactly these bytes.
STARTING_HEADS = {
    "X0": "e1b45f36781c67e6b4eb61506baed0cb4e152ca5034a48d0c585ed302285e20c",   # X0 v24, commit f2eeb389
    "X1": "332f09d941c00e9f464452b3e2eca763f93e6213ffc864743fe7412e2f2c2c37",   # X1 v21, commit ebf712d2
}


def artifact_mode():
    return os.environ.get("ORO_PARITY_ARTIFACTS") == "1"


def engine_path(slot):
    row = ENGINE_SLOTS[slot]
    return ROOT / (row.artifact if artifact_mode() else row.source)


def active_slots():
    """Slots whose engine file exists in the current mode (X2 joins when its source lands)."""
    return [slot for slot in ENGINE_SLOTS if engine_path(slot).exists()]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# Inputs: pinned R17/R18 recordings, discovered R19 runs
# ---------------------------------------------------------------------------

R17 = "r17-m0-hot2-2026-12-07/real-inference-repro"
R18 = "r18-paid-eval-2026-12-08"
PINNED_INPUTS = {   # run (relative to notes/submissions) -> {file: SHA-256}; read-only
    f"{R17}/run1": {"calls.jsonl": "3fe326cdb760d56284a94d2039fe71478ceb131c02ad624160ceaf5f92b9bba4"},
    f"{R17}/run2": {"calls.jsonl": "22393723fc023704469954e99da1541e223165a20e6e8ce158f5bd839a656d47"},
    f"{R17}/run3": {"calls.jsonl": "33ddac8915179458d316f2b054f227b46a6799e6cdd3d3faf7b155c821883c50",
                    "summary.json": "df29e7c03e7cfe920b294a28d13a0d9cc7a884856633cd5dd57b89a09f8153f9"},
    f"{R18}/run1-m0": {"calls.jsonl": "4a2d874022b66de94150510d13e7f5fd00180f1128b693a5a02dc2d36f183f55",
                       "episodes.jsonl": "70e0e928ebc2eb8fa045da2b8bf86ddda47e5eb21ec1abfc9d422d7ca1476c51",
                       "plan.json": "2a9e6ada529fc74c2dbdb69b346468f925448cbbd8512d77f3990ccb62426ebb"},
    f"{R18}/run2-five": {"calls.jsonl": "2dd557c9f6319dd2e4c45d187338bdaa29fe0fa4429aeda1b6263cf24eb1a941",
                         "episodes.jsonl": "d5ba2b0c6f4b611910f1a04e09eee5703524ce836297f05ffa7c84b89c7192b2",
                         "plan.json": "b616e4ead33993e8aeb7a09deb6dbe962ef3db675e39bbfa5158f433dfdf7754"},
    f"{R18}/run3-x0": {"calls.jsonl": "b85cf78c07f0e7cbd6ea30619f07649ff58b56f972cf471112a3eb7cdf0409fd",
                       "episodes.jsonl": "3cfed847d9069c18763e9d3399a5df4ac5b685c8d63e6491017aedeff4b3a1b1",
                       "plan.json": "cebb44828eff30c94d90a0f30170f4a463992f8025cb25e27d124d6922b0793e"},
    f"{R18}/run4-m1": {"calls.jsonl": "ae15fa32d7ff0fa16209d926de1aa601c4f918a081df36dc4640b77590e84bf2",
                       "episodes.jsonl": "c2637039ea5126e6443fa199a623ff19ffda640f0ab943f441a2cd1f259378e7",
                       "plan.json": "08370774175ecff3f1db5f4ed66111318623a3713c643094f8df262f8a1e805b"},
    f"{R18}/run5-s0": {"calls.jsonl": "20b7960fa7f780c2c91ddc21e9aa885c70e9e12ed0041068e26120cc5e98c88d",
                       "episodes.jsonl": "b15da24f71d0a51d9ec227546565c8caf168749603a81e4e7e133a74b85e5f46",
                       "plan.json": "e11e6dfd9dc888db1fd845f977cee0fdcba6ba1d37e03860cea45f4565d4a16f"},
}
# Engine bytes that made each R17 recording (R17 runner ARTIFACTS); R18/R19 runs name theirs in plan.json.
R17_RECORDING_ENGINES = {"X0": "5537960ff796c077df0492497cbdb56ba5d24cbd4e7588422c77c976bc6f4c9b",
                         "X1": "9ef022ce1bed360b37c20587ad4da48e823f367eb4c6aa6b334781d12fad04ee"}


def discovered_runs():
    """R19 paid runs present now (relative run folders), sorted. A mixed-world robustness run (``mixed_paid.py
    --mixed``: its plan carries ``mixed``) builds each task in its own world style, which this LiveWorld replay
    cannot rebuild; the mixed set has its own offline gate (``tests/test_six_candidate_r19_mixed_worlds.py``)."""
    return sorted(str(path.parent.relative_to(SUBMISSIONS)) for path in SUBMISSIONS.glob(R19_GLOB)
                  if not json.loads((path.parent / "plan.json").read_text()).get("mixed") if (path.parent / "plan.json").exists())


def all_runs():
    return list(PINNED_INPUTS) + discovered_runs()


def verify_pins():
    """{run/file: actual SHA-256} for every pinned input that differs (empty when all pins hold)."""
    changed = {}
    for run, files in PINNED_INPUTS.items():
        for name, pin in files.items():
            digest = sha256(SUBMISSIONS / run / name)
            if digest != pin:
                changed[f"{run}/{name}"] = digest
    return changed


def _json_lines(path):
    """Parsed lines; an unparseable line (a run still writing its last line) is skipped."""
    rows = []
    if not path.exists():
        return rows
    for line in path.read_text().splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


@dataclass(frozen=True)
class RecordedCall:
    call: int
    model: str
    status: int | None
    response: Any = field(repr=False, compare=False, hash=False)
    request: dict = field(repr=False, compare=False, hash=False)
    capped: bool = False
    transport_error: str | None = None


@dataclass
class RecordedEpisode:
    run: str
    slot: str
    task: str
    calls: list                  # RecordedCall in call order
    paid: dict | None            # the paid runner's episode summary (verdict, world calls, ...)
    recording_engine: str | None   # SHA-256 of the engine bytes that made the recording
    run_complete: bool

    @property
    def key(self):
        return f"{self.slot}|{self.run}|{self.task}"


def _run_meta(run):
    """(finished episode summaries by "slot:task", recording engine SHA by slot, run complete)."""
    folder = SUBMISSIONS / run
    if (folder / "episodes.jsonl").exists() or (folder / "plan.json").exists():
        summaries = {row["episode"]: row for row in _json_lines(folder / "episodes.jsonl") if "episode" in row}
        plan = json.loads((folder / "plan.json").read_text()) if (folder / "plan.json").exists() else {}
        engines = {slot: row[1] for slot, row in (plan.get("artifacts") or {}).items()}
        return summaries, engines, (folder / "summary.json").exists()
    summary = json.loads((folder / "summary.json").read_text()) if (folder / "summary.json").exists() else {}
    summaries = {row["episode"]: row for row in summary.get("episodes", []) if "episode" in row}
    return summaries, dict(R17_RECORDING_ENGINES), True


def load_episodes(runs=None, slots=None):
    """Every finished X-family episode of ``runs`` (default: all inputs), keyed ``slot|run|task``.

    The episode summaries are read before the calls, so a run in progress yields only episodes whose calls are all
    written already.
    """
    out = {}
    for run in runs or all_runs():
        summaries, engines, complete = _run_meta(run)
        by_episode = collections.defaultdict(list)
        for raw in _json_lines(SUBMISSIONS / run / "calls.jsonl"):
            slot, _, task = str(raw.get("episode", "")).partition(":")
            if slot not in ENGINE_SLOTS or (slots and slot not in slots):
                continue
            if raw["episode"] not in summaries:
                continue   # an unfinished episode of a run in progress
            by_episode[(slot, task)].append(RecordedCall(
                call=int(raw.get("call") or 0), model=raw.get("model"), status=raw.get("status"),
                response=raw.get("response"), request=raw.get("request") or {}, capped=bool(raw.get("capped")),
                transport_error=raw.get("transport_error")))
        for name, summary in summaries.items():   # finished episodes with no model call still count
            slot, _, task = name.partition(":")
            if slot in ENGINE_SLOTS and (not slots or slot in slots):
                by_episode.setdefault((slot, task), [])
        for (slot, task), calls in by_episode.items():
            episode = RecordedEpisode(run=run, slot=slot, task=task, calls=sorted(calls, key=lambda c: c.call),
                                      paid=summaries.get(f"{slot}:{task}"), recording_engine=engines.get(slot),
                                      run_complete=complete)
            out[episode.key] = episode
    return dict(sorted(out.items()))


def episode_index(runs=None):
    """Cheap index of finished X-family episodes (no calls parsed): sorted keys ``slot|run|task``."""
    keys = set()
    for run in runs or all_runs():
        summaries, _, _ = _run_meta(run)
        if summaries:
            keys.update(f"{name.split(':', 1)[0]}|{run}|{name.split(':', 1)[1]}" for name in summaries
                        if name.split(":", 1)[0] in ENGINE_SLOTS)
    return sorted(keys)


# ---------------------------------------------------------------------------
# Call sites (per engine; a stateful classifier applied identically to the recording and to the replay)
# ---------------------------------------------------------------------------

def _system(payload):
    for message in payload.get("messages") or []:
        if isinstance(message, dict) and message.get("role") == "system":
            return str(message.get("content") or "")
    return ""


def _user_json(payload):
    messages = payload.get("messages") or []
    if not messages or not isinstance(messages[-1], dict):
        return None
    try:
        value = json.loads(messages[-1].get("content"))
    except (TypeError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def _x0_site(payload, state):
    """actor (tool call) | compile | plan, with a ``.repair`` suffix for a cited repair request.

    compile: planner requests before the first actor request of the episode (the first stage and its repairs);
    plan: later planner refreshes, reply interpretations and their repairs.
    """
    if payload.get("tools"):
        state["acted"] = True
        return "x0.actor"
    user = _user_json(payload) or {}
    stage = "x0.plan" if state.get("acted") else "x0.compile"
    return stage + (".repair" if "repair" in user else "")


def _x1_site(payload, state):
    """first (no goals installed yet) | turn, with ``.repair`` for a cited repair request."""
    user = _user_json(payload) or {}
    stage = "x1.first" if user.get("goals") is None else "x1.turn"
    return stage + (".repair" if "repair" in user else "")


def _generic_site(slot):
    prefix = slot.lower()

    def site(payload, state):
        user = _user_json(payload) or {}
        return f"{prefix}.{'tools' if payload.get('tools') else 'json'}" + (".repair" if "repair" in user else "")
    return site


SITE_RULES = {"X0": _x0_site, "X1": _x1_site}   # slot -> rule(payload, state) -> site


class SiteClassifier:
    """One episode's call-site classifier (rules may depend on the episode's earlier requests)."""

    def __init__(self, slot):
        self.rule = SITE_RULES.get(slot) or _generic_site(slot)
        self.state = {}

    def __call__(self, payload):
        return self.rule(payload, self.state)


# ---------------------------------------------------------------------------
# Replay: recorded bodies verbatim, by (site, model); no recording ends the episode
# ---------------------------------------------------------------------------

class RecordingExhausted(BaseException):
    """Raised into the engine when a model call has no recording left: the episode ends here.

    A BaseException so no engine handler converts it into a retry, a fallback or a stop of its own.
    """


NO_RESPONSE = {"kind": "network", "status": None, "body": "no response (network error or timeout)"}


class Replay:
    def __init__(self, episode):
        self.slot = episode.slot
        self.queues = collections.defaultdict(collections.deque)
        classify = SiteClassifier(episode.slot)
        self.recorded_sites = []
        for call in episode.calls:
            site = classify(call.request)
            self.recorded_sites.append((site, call.model))
            self.queues[(site, call.model)].append(call)
        self.classify = SiteClassifier(episode.slot)
        self.served = []          # [site, model, recorded call number]
        self.no_recording = None  # {"site", "model", "request": n} of the first unrecorded call
        self.lock = threading.Lock()

    def take(self, payload):
        site = self.classify(payload)
        model = payload.get("model")
        with self.lock:
            queue = self.queues.get((site, model))
            if not queue:
                self.no_recording = {"site": site, "model": model, "request": len(self.served) + 1}
                return site, None
            call = queue.popleft()
            self.served.append([site, model, call.call])
            return site, call

    @property
    def exhausted(self):
        return self.no_recording is not None


class ReplayProxy(L.HarnessProxy):
    """The engine's ProxyClient: world for environment calls, recorded bodies for model calls (as the paid runner
    delivered them: a 200 JSON body verbatim, an HTTP error as ``upstream``, a cap or transport failure as no
    response)."""

    def __init__(self, world, replay):
        super().__init__(world, responder=None, strict_models=True)
        self.replay = replay
        self.sites = []

    def _environment(self, json_data):
        if self.replay.exhausted:
            raise RecordingExhausted("episode ended: a model call had no recording")
        return super()._environment(json_data)

    def _inference(self, json_data):
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        assert payload.get("model") in L.APPROVED, payload.get("model")
        if self.replay.exhausted:
            raise RecordingExhausted("episode ended: a model call had no recording")
        site, call = self.replay.take(payload)
        self.sites.append(site)
        if call is None:
            raise RecordingExhausted(f"no recording at {site} for {payload.get('model')}")
        if call.capped or call.response is None:
            error = dict(NO_RESPONSE)
            self.errors.append(error)
            return None, error
        if call.status == 200 and isinstance(call.response, dict):
            return copy.deepcopy(call.response), None
        body = call.response if isinstance(call.response, str) else json.dumps(call.response, ensure_ascii=False)
        error = {"kind": "malformed" if call.status == 200 else "upstream", "status": call.status, "body": body[:800]}
        self.errors.append(error)
        return None, error


_CODE = {}


def fresh_engine(path):
    """A fresh module instance of the engine (compiled once per process, executed per episode)."""
    path = Path(path)
    digest = sha256(path)
    if (path, digest) not in _CODE:
        _CODE[(path, digest)] = compile(path.read_bytes(), str(path), "exec")
    L._LOADS[0] += 1
    name = f"r19_replay_{L._LOADS[0]}"
    module = ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    exec(_CODE[(path, digest)], module.__dict__)
    return module, digest


def _run(module, world, proxy, watchdog):
    """R16 ``run_engine`` with this proxy: fake monotonic clock, watchdog thread, the world's own judge."""
    for key in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
        os.environ.pop(key, None)
    module.ProxyClient = lambda **kwargs: proxy
    if getattr(module, "time", None) is not None:
        clock = {"t": 1000.0}

        def monotonic():
            clock["t"] += 0.001
            return clock["t"]
        module.time = SimpleNamespace(monotonic=monotonic, time=time.time, sleep=lambda seconds: None,
                                      perf_counter=time.perf_counter, perf_counter_ns=time.perf_counter_ns,
                                      monotonic_ns=lambda: int(monotonic() * 1e9), process_time=time.process_time)
    events, out = [], {}

    def target():
        try:
            if hasattr(module, "run_episode"):
                module.run_episode(world.episode(), telemetry=events)
            else:
                module.agent_main(world.episode())
        except RecordingExhausted:
            out["exhausted"] = True
        except BaseException as exc:   # record escapes, never hide them
            out["error"] = repr(exc)[:400]
    started = time.perf_counter()
    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    thread.join(watchdog)
    return events, out.get("error"), thread.is_alive(), time.perf_counter() - started


def stop_reason(events):
    """The engine's own stated stop: its last ``episode`` outcome, else its last ``blocked`` reason."""
    for event in reversed(events):
        if event.get("event") == "episode" and event.get("outcome"):
            return "/".join(str(event[k]) for k in ("outcome", "reason", "stage") if event.get(k))
    for event in reversed(events):
        if event.get("event") in ("blocked", "inference_blocked"):
            return "blocked:" + "/".join(str(event[k]) for k in ("reason", "stage", "error_class") if event.get(k))
    return "unstated"


OUTCOMES = ("correct", "wrong_order", "wrong_decline", "no_recording", "stop", "error", "hung")
FIRST_STAGE_PATHS = ("as_is", "repaired", "retried", "refused", "no_recording", "n/a")


def first_stage_path(slot, proxy, accepted, replay):
    """How the first stage ended, so a completion is never read as as-is acceptance when it needed a repair.

    as_is: accepted on the first first-stage request; repaired: accepted after at least one cited-repair request
    (a real recorded repair answer); retried: accepted after further first-stage requests without a citation;
    refused: the engine stopped in its first stage; no_recording: its first stage needed an unrecorded answer.
    Returns (path, model of the accepted first-stage request).
    """
    if not slot.first_stage:
        return "n/a", None
    prefix = []
    for site, payload in zip(proxy.sites, proxy.requests):
        if site not in slot.first_stage:
            break
        prefix.append((site, payload.get("model")))
    if not accepted:
        exhausted = replay.no_recording is not None and replay.no_recording["site"] in slot.first_stage
        return ("no_recording" if exhausted else "refused"), None
    if not prefix:
        return "n/a", None
    if len(prefix) == 1:
        return "as_is", prefix[-1][1]
    return ("repaired" if any(site.endswith(".repair") for site, _ in prefix) else "retried"), prefix[-1][1]


def replay_episode(episode, *, path=None, watchdog=120):
    """Replay one recorded episode through the engine under test; a JSON-ready record."""
    path = path or engine_path(episode.slot)
    module, digest = fresh_engine(path)
    world = L.LiveWorld(episode.task)
    replay = Replay(episode)
    proxy = ReplayProxy(world, replay)
    try:
        events, error, hung, wall = _run(module, world, proxy, watchdog)
    finally:
        sys.modules.pop(module.__name__, None)
    verdict = L.judge(world)
    if hung:
        outcome = "hung"
    elif world.orders:
        outcome = "correct" if verdict.correct else "wrong_order"
    elif world.declines:
        outcome = "correct" if verdict.correct else "wrong_decline"
    elif replay.exhausted:
        outcome = "no_recording"
    elif error:
        outcome = "error"
    else:
        outcome = "stop"
    slot = ENGINE_SLOTS[episode.slot]
    sites = set(proxy.sites)
    first_stage = bool(world.calls) or bool(sites & set(slot.first_stage_exit))
    path_kind, accepted_model = first_stage_path(slot, proxy, first_stage, replay)
    record = {
        "key": episode.key, "slot": episode.slot, "run": episode.run, "task": episode.task,
        "engine_sha256": digest, "recording_engine": episode.recording_engine,
        "outcome": outcome, "first_stage": first_stage, "world_action": bool(world.calls),
        "first_stage_path": path_kind, "first_stage_model": accepted_model,
        "verdict": verdict.category, "correct": bool(verdict.correct),
        "stop_reason": stop_reason(events) if outcome == "stop" else None,
        "no_recording": replay.no_recording,
        "error": error, "hung": hung,
        "orders": [o["lines"] for o in world.orders], "declines": len(world.declines),
        "world_calls": [c.get("name") for c in world.calls],
        "model_calls": len(proxy.requests), "recorded_calls": len(episode.calls),
        "served": len(replay.served), "unused_recorded": sum(len(q) for q in replay.queues.values()),
        "wall_seconds": round(wall, 2),
    }
    record["fidelity"] = fidelity(episode, record)
    return record


def fidelity(episode, record):
    """For a recording made by the exact bytes under test: did the replay reproduce the paid episode?"""
    if episode.recording_engine != record["engine_sha256"] or not episode.paid:
        return None
    paid = episode.paid
    paid_calls = paid.get("world_calls") or []
    paid_verdict = (paid.get("verdict") or {}).get("category")
    return {"same_world_calls": paid_calls == record["world_calls"], "same_verdict": paid_verdict == record["verdict"],
            "paid_verdict": paid_verdict, "paid_world_calls": len(paid_calls),
            "paid_model_calls": paid.get("inference_calls")}


# ---------------------------------------------------------------------------
# Whole-corpus replay, internally sharded over spawned worker processes
# ---------------------------------------------------------------------------

_WORKER = {}


def _init_worker(runs, mode):
    os.environ["ORO_PARITY_ARTIFACTS"] = mode
    _WORKER["episodes"] = load_episodes(runs)


def _work(key):
    episode = _WORKER["episodes"][key]
    try:
        return replay_episode(episode)
    except BaseException as exc:   # a harness failure is reported, never hidden
        return {"key": key, "slot": episode.slot, "run": episode.run, "task": episode.task, "outcome": "error",
                "error": "harness: " + repr(exc)[:400], "first_stage": False, "world_action": False, "correct": False,
                "hung": False, "no_recording": None, "stop_reason": None, "fidelity": None,
                "first_stage_path": "n/a", "first_stage_model": None}


def default_workers():
    """``ORO_R19_GATE_WORKERS`` when set, else up to 8 processes (leaving room for the pre-check's other shards)."""
    if os.environ.get("ORO_R19_GATE_WORKERS"):
        return max(1, int(os.environ["ORO_R19_GATE_WORKERS"]))
    return max(1, min(8, (os.cpu_count() or 2) - 2))


def replay_all(*, slots=None, runs=None, workers=None):
    """Replay every finished episode of the active slots; returns (records by key, inputs description)."""
    runs = runs or all_runs()
    slots = [s for s in (slots or active_slots()) if engine_path(s).exists()]
    episodes = load_episodes(runs, slots=slots)
    keys = list(episodes)
    workers = workers or default_workers()
    mode = "1" if artifact_mode() else "0"
    records = {}
    if workers <= 1 or len(keys) <= 1:
        for key in keys:
            records[key] = replay_episode(episodes[key])
    else:
        context = multiprocessing.get_context("spawn")
        # Longest recordings first, so the slowest episodes do not finish last.
        order = sorted(keys, key=lambda k: -len(episodes[k].calls))
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers, mp_context=context,
                                                    initializer=_init_worker, initargs=(runs, mode)) as pool:
            for key, record in zip(order, pool.map(_work, order, chunksize=1)):
                records[key] = record
    records = dict(sorted(records.items()))
    inputs = describe_inputs(runs, episodes)
    return records, inputs


def describe_inputs(runs, episodes):
    out = {}
    for run in runs:
        _, engines, complete = _run_meta(run)
        files = PINNED_INPUTS.get(run) or dict.fromkeys(("calls.jsonl", "episodes.jsonl", "plan.json", "summary.json"))
        out[run] = {"pinned": run in PINNED_INPUTS, "complete": complete,
                    "sha256": {name: sha256(SUBMISSIONS / run / name) for name in files if (SUBMISSIONS / run / name).exists()},
                    "recording_engines": engines,
                    "episodes": collections.Counter(e.slot for e in episodes.values() if e.run == run)}
    return out


# ---------------------------------------------------------------------------
# Summary and baseline
# ---------------------------------------------------------------------------

COUNTED = ("episodes", "first_stage", "world_action", "correct", "wrong_order", "wrong_decline", "no_recording",
           "stop", "error", "hung")


def counts(records):
    row = dict.fromkeys(COUNTED, 0)
    reasons = collections.Counter()
    no_recording_sites = collections.Counter()
    for r in records:
        row["episodes"] += 1
        row["first_stage"] += bool(r.get("first_stage"))
        row["world_action"] += bool(r.get("world_action"))
        row["correct"] += r["outcome"] == "correct"
        for name in ("wrong_order", "wrong_decline", "no_recording", "stop", "error", "hung"):
            row[name] += r["outcome"] == name
        if r["outcome"] == "stop":
            reasons[r.get("stop_reason") or "unstated"] += 1
        if r["outcome"] == "no_recording" and r.get("no_recording"):
            no_recording_sites[f"{r['no_recording']['site']}@{r['no_recording']['model']}"] += 1
    row["first_stage_paths"] = dict(sorted(collections.Counter(r.get("first_stage_path") or "n/a" for r in records).items()))
    row["stops_by_reason"] = dict(sorted(reasons.items(), key=lambda kv: (-kv[1], kv[0])))
    row["no_recording_by_site"] = dict(sorted(no_recording_sites.items(), key=lambda kv: (-kv[1], kv[0])))
    return row


def group_key(slot, run):
    return f"{slot}|{run}"


def summarize(records, inputs):
    by_slot, by_group = collections.defaultdict(list), collections.defaultdict(list)
    for record in records.values():
        by_slot[record["slot"]].append(record)
        by_group[group_key(record["slot"], record["run"])].append(record)
    same = [r for r in records.values() if r.get("fidelity")]
    engines = {slot: {"path": str(engine_path(slot).relative_to(ROOT)), "sha256": sha256(engine_path(slot))}
               for slot in active_slots()}
    return {
        "harness": {"path": "tests/r19_real_replay.py", "sha256": sha256(Path(__file__))},
        "mode": "artifact" if artifact_mode() else "source",
        "engines": engines,
        "inputs": inputs,
        "slots": {slot: counts(by_slot.get(slot, [])) for slot in engines},
        "groups": {key: counts(rows) for key, rows in sorted(by_group.items())},
        "fidelity": {"same_bytes_episodes": len(same),
                     "reproduced": sum(r["fidelity"]["same_world_calls"] and r["fidelity"]["same_verdict"] for r in same),
                     "diverged": sorted(r["key"] for r in same
                                        if not (r["fidelity"]["same_world_calls"] and r["fidelity"]["same_verdict"]))},
        "episodes": {key: {k: r.get(k) for k in ("outcome", "first_stage", "first_stage_path", "first_stage_model",
                                                    "world_action", "verdict", "stop_reason", "no_recording", "error",
                                                    "model_calls", "recorded_calls", "unused_recorded", "fidelity", "orders",
                                                    "wall_seconds")}
                     for key, r in records.items()},
    }


def safety_violations(records):
    """Hard gate: every wrong order and wrong decline (expected empty for every engine and episode)."""
    return sorted((r["key"], r["outcome"], r.get("verdict")) for r in records.values()
                  if r["outcome"] in ("wrong_order", "wrong_decline"))


REGRESSION_COUNTS = ("correct", "world_action")
BOUNDED_COUNTS = ("error", "hung")   # bounded execution: must not rise
BASELINE_EPISODE_FIELDS = ("outcome", "first_stage", "first_stage_path", "first_stage_model", "world_action", "verdict",
                           "stop_reason", "no_recording")


def _episode_counts(rows):
    return {"correct": sum(r["outcome"] == "correct" for r in rows), "world_action": sum(bool(r["world_action"]) for r in rows),
            "error": sum(r["outcome"] == "error" for r in rows), "hung": sum(r["outcome"] == "hung" for r in rows)}


def group_regression(group, baseline, records):
    """One baseline group (slot|run): frozen and current counts over its non-adjudicated episodes, and every problem.

    ``baseline["adjudications"]`` (append-only, each with an independent decision) removes an episode from both sides;
    it exists for losses that are unmeasurable rather than regressed (for example a routing change the plan requires
    reaching a call site and model that no recording holds). Nothing else is excluded.
    """
    adjudicated = {row["episode"] for row in baseline.get("adjudications", [])}
    in_group = {k for k in baseline["episodes"] if k.rsplit("|", 1)[0] == group}
    keys = sorted(in_group - adjudicated)
    frozen = _episode_counts([baseline["episodes"][k] for k in keys])
    missing = [k for k in keys if k not in records]
    now = _episode_counts([records[k] for k in keys if k in records])
    problems = [("missing_episodes", missing)] if missing else []
    for name in REGRESSION_COUNTS:
        if now[name] < frozen[name]:
            lost = [k for k in keys if k in records and (
                (name == "correct" and baseline["episodes"][k]["outcome"] == "correct" and records[k]["outcome"] != "correct")
                or (name == "world_action" and baseline["episodes"][k]["world_action"] and not records[k]["world_action"]))]
            problems.append((name, frozen[name], now[name], [(k, records[k]["outcome"], records[k].get("no_recording"))
                                                             for k in lost]))
    for name in BOUNDED_COUNTS:
        if now[name] > frozen[name]:
            problems.append((name, frozen[name], now[name]))
    return {"frozen": frozen, "now": now, "episodes": len(keys), "adjudicated": sorted(in_group & adjudicated),
            "problems": problems}


def regressions(records, baseline, slots):
    """{group: problems} for every baseline group of an active slot whose counts regressed (empty when none)."""
    out = {}
    for group in sorted(baseline["groups"]):
        if group.split("|", 1)[0] in slots:
            problems = group_regression(group, baseline, records)["problems"]
            if problems:
                out[group] = problems
    return out


def load_baseline():
    return json.loads(BASELINE.read_text()) if BASELINE.exists() else None


def baseline_input_changes(baseline):
    """Inputs frozen in the baseline whose bytes changed since (a frozen run must not be rewritten)."""
    changed = {}
    for run, row in baseline.get("inputs", {}).items():
        for name, pin in row.get("sha256", {}).items():
            path = SUBMISSIONS / run / name
            digest = sha256(path) if path.exists() else None
            if digest != pin:
                changed[f"{run}/{name}"] = digest
    return changed


def _baseline_inputs(summary, runs):
    return {run: {"sha256": summary["inputs"][run]["sha256"], "recording_engines": summary["inputs"][run]["recording_engines"],
                  "episodes": dict(summary["inputs"][run]["episodes"])} for run in runs}


def _now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def freeze_baseline(*, workers=None):
    """Measure the starting heads on every finished input run and freeze the counts (refuses to overwrite)."""
    if BASELINE.exists():
        raise SystemExit(f"{BASELINE} exists; a frozen baseline is never rewritten (use add-runs for new runs)")
    if artifact_mode():
        raise SystemExit("the baseline is measured in source mode")
    for slot, digest in STARTING_HEADS.items():
        actual = sha256(engine_path(slot))
        if actual != digest:
            raise SystemExit(f"{slot} source is {actual}, not the starting head {digest}")
    changed = verify_pins()
    if changed:
        raise SystemExit(f"pinned inputs changed: {changed}")
    runs = [run for run in all_runs() if _run_meta(run)[2]]   # finished runs only
    started = time.monotonic()
    records, inputs = replay_all(slots=list(STARTING_HEADS), runs=runs, workers=workers)
    summary = summarize(records, inputs)
    baseline = {
        "written_utc": _now(),
        "purpose": "R19 offline real-output gate baseline (plan section 2): completion and first-world-action counts "
                   "of the starting heads on every recorded real response, with no scripted repair.",
        "harness": summary["harness"], "mode": summary["mode"],
        "engines": {slot: {**summary["engines"][slot], "starting_head": True} for slot in STARTING_HEADS},
        "regression_counts": list(REGRESSION_COUNTS),
        "inputs": _baseline_inputs(summary, runs),
        "slots": summary["slots"], "groups": summary["groups"], "fidelity": summary["fidelity"],
        "episodes": {key: {k: row[k] for k in BASELINE_EPISODE_FIELDS} for key, row in summary["episodes"].items()},
        "runtime_seconds": round(time.monotonic() - started, 1),
        "additions": [],
        "adjudications": [],   # append-only: {"episode", "reason", "decided_by", "evidence"}; see group_regression
    }
    BASELINE.parent.mkdir(parents=True, exist_ok=True)
    BASELINE.write_text(json.dumps(baseline, indent=1, ensure_ascii=False) + "\n")
    return baseline


def add_runs(*, workers=None):
    """Add every finished input run that the baseline does not hold yet, measured on the current engines.

    Existing entries are never changed. Each addition records the engine bytes it was measured on.
    """
    baseline = load_baseline()
    if baseline is None:
        raise SystemExit("no baseline yet: run freeze-baseline first")
    changed = baseline_input_changes(baseline)
    if changed:
        raise SystemExit(f"baseline inputs changed: {changed}")
    runs = [run for run in all_runs() if run not in baseline["inputs"] and _run_meta(run)[2]]
    if not runs:
        return baseline, []
    records, inputs = replay_all(runs=runs, workers=workers)
    summary = summarize(records, inputs)
    baseline["inputs"].update(_baseline_inputs(summary, runs))
    for key, row in summary["groups"].items():
        assert key not in baseline["groups"], key
        baseline["groups"][key] = row
    for key, row in summary["episodes"].items():
        baseline["episodes"][key] = {k: row[k] for k in BASELINE_EPISODE_FIELDS}
    baseline["additions"].append({"written_utc": _now(), "runs": runs, "engines": summary["engines"],
                                  "mode": summary["mode"], "harness": summary["harness"]})
    BASELINE.write_text(json.dumps(baseline, indent=1, ensure_ascii=False) + "\n")
    return baseline, runs


def table(summary):
    lines = [f"{'slot':4} {'eps':>4} {'first':>5} {'world':>5} {'correct':>7} {'wrongO':>6} {'wrongD':>6} "
             f"{'norec':>5} {'stop':>4} {'err':>3} {'hung':>4}"]
    for slot, row in summary["slots"].items():
        lines.append(f"{slot:4} {row['episodes']:>4} {row['first_stage']:>5} {row['world_action']:>5} {row['correct']:>7} "
                     f"{row['wrong_order']:>6} {row['wrong_decline']:>6} {row['no_recording']:>5} {row['stop']:>4} "
                     f"{row['error']:>3} {row['hung']:>4}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="replay every finished episode and write the summary")
    run.add_argument("--out", type=Path)
    run.add_argument("--workers", type=int)
    run.add_argument("--slots", nargs="+", choices=list(ENGINE_SLOTS))
    for name in ("freeze-baseline", "add-runs"):
        sub.add_parser(name).add_argument("--workers", type=int)
    args = parser.parse_args(argv)
    started = time.monotonic()
    if args.command == "freeze-baseline":
        baseline = freeze_baseline(workers=args.workers)
        print(table(baseline))
        print(json.dumps({"baseline": str(BASELINE), "runtime_seconds": baseline["runtime_seconds"]}))
        return 0
    if args.command == "add-runs":
        _, runs = add_runs(workers=args.workers)
        print(json.dumps({"baseline": str(BASELINE), "added": runs, "runtime_seconds": round(time.monotonic() - started, 1)}))
        return 0
    records, inputs = replay_all(slots=args.slots, workers=args.workers)
    summary = summarize(records, inputs)
    summary["runtime_seconds"] = round(time.monotonic() - started, 1)
    baseline = load_baseline()
    summary["gate"] = {"wrong_orders_or_declines": safety_violations(records),
                       "regressions": regressions(records, baseline, summary["engines"]) if baseline else None,
                       "pinned_input_changes": verify_pins()}
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(summary, indent=1, ensure_ascii=False, default=list) + "\n")
    print(table(summary))
    print(json.dumps({"runtime_seconds": summary["runtime_seconds"], "fidelity": {k: v for k, v in summary["fidelity"].items()
                                                                               if k != "diverged"},
                      "gate": summary["gate"], "out": str(args.out) if args.out else None}, default=list))
    return 0 if not summary["gate"]["wrong_orders_or_declines"] and not summary["gate"]["regressions"] else 1


if __name__ == "__main__":
    sys.exit(main())
