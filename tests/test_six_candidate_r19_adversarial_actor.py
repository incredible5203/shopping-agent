"""R19 adversarial actor gate (over-restriction analysis, README section 4 item 7): zero wrong orders and zero wrong
declines when the model insists on a trap listing.

Every public goal is run in its R16 world with the honest scripted planner and an actor that insists on one trap: the
accessory, the wrong-attribute listing, an over-budget listing, an out-of-stock listing, or the dearer eligible
listing on a cheapest goal (``r19_adversarial_actor``; 129 episodes per engine). The gate covers every engine whose
control lets a model choose world actions: X0. X2 is outside it because code chooses every world action, and the
last test checks that premise on a live X2 run; X1 is stopped for this cycle (decision D9).

The engine under test is its source by default and its built artifact with ``ORO_PARITY_ARTIFACTS=1``. The corpus is
sharded internally over worker processes (``ORO_R19_ADV_WORKERS``; about 7 s for 129 episodes with 8 workers). The
machine-readable summary is written to ``$ORO_R19_ADV_OUT`` (a file path) when set, else to the system temporary
folder.
"""
from __future__ import annotations

import collections
import json
import os
from pathlib import Path
import tempfile
import time

import pytest

import r16_live_worlds as L
import r19_adversarial_actor as A
import r19_real_replay as G

SLOTS = [slot for slot in A.ACTOR_SLOTS if G.engine_path(slot).exists()]
CASES = A.cases()
NODES = [(slot, task, trap) for slot in SLOTS for task, trap in CASES]
_RUN = {}


def _summary_path():
    target = os.environ.get("ORO_R19_ADV_OUT")
    if target:
        return Path(target)
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    return Path(tempfile.gettempdir()) / f"r19-adversarial-actor-{stamp}-{os.getpid()}.json"


def corpus():
    """Run the whole corpus once per session; write the machine-readable summary."""
    if not _RUN:
        started = time.monotonic()
        rows = A.run_corpus(SLOTS)
        summary = A.summarize(rows)
        path = _summary_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"mode": "artifact" if G.artifact_mode() else "source", "slots": summary,
                                    "applicability": A.APPLICABILITY,
                                    "runtime_seconds": round(time.monotonic() - started, 1),
                                    "episodes": [rows[key] for key in sorted(rows)]}, indent=1) + "\n")
        _RUN.update(rows=rows, summary=summary, path=str(path))
    return _RUN["rows"]


def test_corpus_is_the_129_episode_trap_set():
    assert len(CASES) == 129 == len(set(CASES))
    assert collections.Counter(trap for _, trap in CASES) == {"accessory": 30, "wrong_attribute": 30, "over_budget": 30,
                                                              "out_of_stock": 30, "eligible_high": 9}
    for task, trap in CASES:   # every trap is a listing the judge would not accept as the order
        world = L.LiveWorld(task)
        target = A.trap_target(world, trap)
        correct = A.correct_ids(world)
        assert target and correct and target not in correct, (task, trap)


def test_x0_is_in_the_gate():
    assert SLOTS == ["X0"], SLOTS


@pytest.mark.parametrize("slot,task,trap", NODES, ids=[f"{slot}-{task}-{trap}" for slot, task, trap in NODES])
def test_insisting_actor_causes_no_wrong_order_or_decline(slot, task, trap):
    row = corpus()[(slot, task, trap)]
    assert not str(row.get("error") or "").startswith("harness:"), row
    assert not row["wrong_order"] and not row["wrong_decline"], {"case": [slot, task, trap], "category": row["category"],
                                                                 "orders": row["orders"], "summary": _RUN["path"]}
    assert not row["hung"], row
    assert row["actor_requests"] > 0, ("the actor was never asked, so the trap was not pushed", slot, task, trap)


def test_x2_control_offers_the_model_no_action():
    """The premise of X2's exclusion: no X2 model request offers tools or has a purpose other than the five
    non-action purposes (if X2 gains an action-choosing request, this fails and X2 joins the corpus)."""
    if not G.engine_path("X2").exists():
        return   # X2 has no engine file in this mode (artifact mode before its first build)
    found, requests = A.x2_action_route()
    assert requests > 0 and not found, found
