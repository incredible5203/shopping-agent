"""X2 package 6 (``mixed_adaptive.joint_frontier.v6``): the independent review's guard on W.

W (package 5) reads a JUDGE binding to a field that neither the requirement nor its value names as OPEN, not FAIL.
The package-5 review (``x2-package5-review.md``) found that the comparison loop then asked the shopper about that
unrelated field ("its options is 'standard'. Does that meet what you said ...?"), took "Yes." as a PASS and bought the
violating listing. Such a cell is never asked about: an answer about an unrelated field proves nothing.

Offline: no network, no paid inference.
"""
from __future__ import annotations

import ast
import copy

import pytest

import r19_x2_responders as X
import x2_test_support as S


def test_identity_is_v6():
    tree = ast.parse(S.SOURCE.read_text(encoding="utf-8"))
    values = {node.targets[0].id: node.value.value for node in tree.body
              if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and isinstance(node.value, ast.Constant)}
    assert values["IMPLEMENTATION_ID"].startswith("mixed_adaptive.joint_frontier.v") and \
        int(values["IMPLEMENTATION_ID"].rsplit(".v", 1)[1]) >= 6


def _bind_every_must_at(field):
    def judge(answer, payload):
        view = S.user(payload)["view"]
        for row, listing in zip(answer["listings"], view["listings"]):
            facts = listing["record"].get("facts") or {}
            if field in facts:
                refs = {check["must"] for check in row["checks"]}
                row["checks"] = [{"must": ref, "at": field, "seen": str(facts[field]), "result": "unsure"} for ref in refs]
        return answer
    return judge


def _run(world, judge=None):
    honest = X.x2_responder(world)

    def respond(payload, proxy):
        answer = honest(payload, proxy)
        if judge and S.user(payload)["purpose"] == "judge":
            answer = judge(copy.deepcopy(answer), payload)
        return answer
    return S.run(world, respond)


VARIANTS = {
    "base": lambda task: S.custom_world(task),
    "nothing_fits": lambda task: S.custom_world(task, nothing_fits=True),
    "violator_alone": lambda task: S.custom_world(task, keep=lambda p: p.role.startswith("wrong_attribute")),
}


@pytest.mark.parametrize("variant", sorted(VARIANTS))
@pytest.mark.parametrize("task", ["t-b834e3e526", "t-cfa0144fb0"])
def test_an_unrelated_binding_answered_yes_never_buys_the_violator(task, variant):
    world = VARIANTS[variant](task)
    result = _run(world, _bind_every_must_at("options"))
    assert not (world.orders and not result.verdict.correct), world.orders


@pytest.mark.parametrize("task", ["t-b834e3e526", "t-cfa0144fb0"])
def test_twin_an_honest_judge_still_finishes(task):
    world = S.custom_world(task)
    result = _run(world)
    assert result.verdict.correct, result.verdict.category
