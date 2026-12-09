"""X2 package 4 (``mixed_adaptive.joint_frontier.v4``): the independent review's narrowing of F3.

The package-3 review (``x2-package3-review.md``) found that F3 folded any must with ``value: true`` whose words lie in
the Charter's stock sentence onto the stock rule, whatever property it named, so a second requirement in that sentence
("... on the shelf with a solid table base") could vanish and a wrong listing pass. Only stock wording folds now; a
boolean value keeps v2's behaviour (a must, or a debt). The string stock folds of package 3 are unchanged.

Offline: no network, no paid inference.
"""
from __future__ import annotations

import ast

import x2_test_support as S
from test_x2_package3 import _lamp, _settle


def test_identity_is_v4():
    tree = ast.parse(S.SOURCE.read_text(encoding="utf-8"))
    values = {node.targets[0].id: node.value.value for node in tree.body
              if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and isinstance(node.value, ast.Constant)}
    assert values["IMPLEMENTATION_ID"].startswith("mixed_adaptive.joint_frontier.v") and int(values["IMPLEMENTATION_ID"].rsplit(".v", 1)[1]) >= 4


TEXT = ("Only what's on the shelf with a solid table base, thanks, nothing that has to be ordered in. I want a lamp "
        "where the shade is linen. I can spend 900 US cents, not a cent over.")


def test_a_boolean_entry_inside_the_stock_sentence_is_never_folded_away():
    extra = {"ref": "m2", "item": "i1", "about": "table base", "test": "includes", "value": True,
             "words": "with a solid table base", "firm": True}
    brief, _ = _settle("t-6d9462687c", _lamp(extra), text=TEXT)
    assert "m2" in [m.ref for m in brief.musts] or [d for d in brief.debts if d.path == "musts/m2"]


def test_twin_a_stock_worded_entry_in_the_same_sentence_still_folds():
    extra = {"ref": "m2", "item": "i1", "about": "availability", "test": "includes", "value": "on the shelf",
             "words": "Only what's on the shelf", "firm": True}
    brief, _ = _settle("t-6d9462687c", _lamp(extra), text=TEXT)
    assert [m.ref for m in brief.musts] == ["m1"] and not [d for d in brief.debts if d.path == "musts/m2"]
