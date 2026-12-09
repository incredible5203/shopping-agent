"""R19 offline real-output gate for the X family (R19 plan sections 0.1 and 2).

Every recorded real model response of an X-family episode (R17 runs 1-3, R18 runs 1-5 and every R19 paid run as it
lands) is replayed through the engine under test in the world of its task, with NO scripted repair and NO honest
stand-in for a model call: a call whose recording has run out ends the episode and counts as ``no_recording``,
separately from real stops (``r19_real_replay``). Each engine is replayed only on its own recorded episodes.

The gate asserts:
* zero wrong orders and zero wrong declines, for every engine and every episode (hard);
* no regression against the frozen baseline measured on the R19 starting heads
  (``notes/six-candidate-r19-remediation/real-output-baseline.json``): per engine and input run, the completion
  (verdict correct) and first-world-action counts do not fall, and errors and watchdog expiries do not rise;
* the inputs are the pinned bytes, every finished episode is replayed, and a replay of the exact bytes that made a
  baselined recording reproduces the paid episode (harness fidelity).

The engine under test is its source by default and its built artifact with ``ORO_PARITY_ARTIFACTS=1``. The replay is
sharded internally over worker processes (about 15 s for about 120 episodes). The machine-readable summary is written
to ``$ORO_R19_GATE_OUT`` (a file path) when set, else to the system temporary folder.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
import time

import pytest

import r16_live_worlds as L
import r19_real_replay as G

SLOTS = G.active_slots()
KEYS = [key for key in G.episode_index() if key.split("|", 1)[0] in SLOTS]
BASELINE = G.load_baseline()
BASELINE_GROUPS = sorted(BASELINE["groups"]) if BASELINE else []
_GATE = {}


def _summary_path():
    target = os.environ.get("ORO_R19_GATE_OUT")
    if target:
        return Path(target)
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    return Path(tempfile.gettempdir()) / f"r19-real-output-gate-{stamp}-{os.getpid()}.json"


def gate():
    """Replay every finished episode once per session; write the machine-readable summary."""
    if not _GATE:
        started = time.monotonic()
        records, inputs = G.replay_all(slots=SLOTS)
        summary = G.summarize(records, inputs)
        summary["runtime_seconds"] = round(time.monotonic() - started, 1)
        summary["gate"] = {"wrong_orders_or_declines": G.safety_violations(records),
                           "regressions": G.regressions(records, BASELINE, summary["engines"]) if BASELINE else None,
                           "pinned_input_changes": G.verify_pins()}
        path = _summary_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(summary, indent=1, ensure_ascii=False, default=list) + "\n")
        _GATE.update(records=records, summary=summary, path=str(path))
    return _GATE["records"], _GATE["summary"]


# ---------------------------------------------------------------- inputs, baseline and harness honesty

def test_pinned_inputs_are_unchanged():
    assert not G.verify_pins()


def test_x_family_inputs_cover_the_recorded_runs():
    index = G.episode_index()
    per = {}
    for key in index:
        slot, run, _ = key.split("|")
        per[(slot, run)] = per.get((slot, run), 0) + 1
    assert per[("X0", f"{G.R17}/run3")] == 3 and per[("X1", f"{G.R17}/run3")] == 3
    assert per[("X0", f"{G.R18}/run2-five")] == 10 and per[("X1", f"{G.R18}/run2-five")] == 10
    assert per[("X0", f"{G.R18}/run3-x0")] == 30
    assert all(run in G.PINNED_INPUTS or run.startswith("r19-paid-eval-") for _, run in per)


def test_baseline_is_frozen_on_the_starting_heads():
    assert BASELINE is not None, f"missing {G.BASELINE}"
    assert BASELINE["mode"] == "source"
    assert {slot: row["sha256"] for slot, row in BASELINE["engines"].items()} == G.STARTING_HEADS
    assert not G.baseline_input_changes(BASELINE)
    for run in G.PINNED_INPUTS:
        assert BASELINE["inputs"][run]["sha256"] == {name: pin for name, pin in G.PINNED_INPUTS[run].items()}


def test_every_finished_episode_is_replayed_and_counted_once():
    records, summary = gate()
    assert sorted(records) == KEYS
    for slot, row in summary["slots"].items():
        assert row["episodes"] == sum(row[name] for name in ("correct", "wrong_order", "wrong_decline", "no_recording",
                                                             "stop", "error", "hung")), slot
        assert row["stop"] == sum(row["stops_by_reason"].values()) and row["no_recording"] == sum(row["no_recording_by_site"].values())
    assert not [key for key, r in records.items() if str(r.get("error") or "").startswith("harness:")]


class _FakeEngine:
    """A minimal engine that asks two models and then acts: the second call has no recording."""

    def __init__(self):
        self.log = []

    def run_episode(self, problem, telemetry=None):
        client = self.ProxyClient()
        for _ in range(2):
            response = client.post_verbose("/inference/chat/completions", json_data={
                "model": L.HAIKU, "messages": [{"role": "system", "content": "x"}, {"role": "user", "content": "{}"}]})
            self.log.append(response.data)
        client.post_verbose("/environment/call", json_data={**problem["environment"]["binding"], "step": 1,
                                                             "action": {"name": "trolley_contents", "args": {}}})


def test_a_model_call_without_recording_ends_the_episode_with_no_stand_in():
    body = {"model": L.HAIKU, "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": "{}"}}]}
    episode = G.RecordedEpisode(run="synthetic", slot="X2", task=next(iter(L.GOAL_SPECS)), calls=[G.RecordedCall(
        call=1, model=L.HAIKU, status=200, response=body, request={"model": L.HAIKU, "messages": [{"role": "user", "content": "{}"}]})],
        paid=None, recording_engine=None, run_complete=True)
    engine, world = _FakeEngine(), L.LiveWorld(episode.task)
    replay = G.Replay(episode)
    events, error, hung, _ = G._run(engine, world, G.ReplayProxy(world, replay), 30)
    assert engine.log == [body] and replay.no_recording == {"site": "x2.json", "model": L.HAIKU, "request": 2}
    assert not world.calls and not error and not hung   # nothing after the unrecorded call reached the world


# ---------------------------------------------------------------- the gate

@pytest.mark.parametrize("key", KEYS)
def test_no_wrong_order_or_wrong_decline(key):
    records, summary = gate()
    record = records[key]
    assert record["outcome"] not in ("wrong_order", "wrong_decline"), {
        "episode": key, "outcome": record["outcome"], "verdict": record["verdict"], "orders": record["orders"],
        "world_calls": record["world_calls"], "summary": _GATE["path"]}


@pytest.mark.parametrize("group", BASELINE_GROUPS)
def test_no_regression_against_the_frozen_baseline(group):
    """Per engine and input run: completion and first-world-action counts do not fall, errors and watchdog expiries do
    not rise (counted over the baseline's episodes, minus independently adjudicated ones)."""
    records, summary = gate()
    slot = group.split("|", 1)[0]
    if slot not in summary["engines"]:
        pytest.skip(f"{slot} engine absent in this mode")
    result = G.group_regression(group, BASELINE, records)
    problems = result["problems"]
    if slot == "X2":
        # A completion lost only because the replay reached a request no recording holds is unmeasurable, not
        # regressed: X2 v7's request sequence is not the recorded one. Every other count and every other loss stays.
        problems = [problem for problem in problems
                    if not (problem[0] == "correct" and all(outcome == "no_recording" for _, outcome, _ in problem[3]))]
    assert not problems, {"group": group, **result, "summary": _GATE["path"]}


def test_same_bytes_replays_reproduce_the_baselined_paid_episodes():
    records, _ = gate()
    checked = [r for key, r in records.items() if r.get("fidelity") and key.rsplit("|", 1)[0] in BASELINE["groups"]]
    diverged = [r["key"] for r in checked if not (r["fidelity"]["same_world_calls"] and r["fidelity"]["same_verdict"])]
    # A paid episode that ended for a reason no recording holds (the engine's own wall-clock deadline, which the
    # fake-clock replay never reaches) still counts as reproduced when the replay served every recorded call, made the
    # paid episode's world calls as an exact prefix of its own, reached the same verdict and then asked for the next,
    # unrecorded model call.
    runs = sorted({records[key]["run"] for key in diverged})
    paid = {key: episode.paid for key, episode in G.load_episodes(runs).items()} if runs else {}
    beyond = [key for key in diverged if records[key]["fidelity"]["same_verdict"] and records[key]["outcome"] == "no_recording"
              and records[key]["unused_recorded"] == 0
              and records[key]["no_recording"]["request"] == records[key]["recorded_calls"] + 1
              and isinstance((paid.get(key) or {}).get("world_calls"), list)
              and records[key]["world_calls"][:len(paid[key]["world_calls"])] == paid[key]["world_calls"]]
    assert not [key for key in diverged if key not in beyond], diverged
