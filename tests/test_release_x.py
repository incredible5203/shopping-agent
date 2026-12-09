"""Release step for the X family (``release_x.py``): the strip is mechanical, no text or identity remains, no
identifier is renamed, the artifact behaves like its source, and every gate fails on planted text or identity.

Rules: AGENTS.md, "Standing development guidelines (user, December 9, 2026)". Record: notes/release-gate/README.md.
Offline: no network and no paid call. The X0 and X2 sources are built in memory; nothing under release/ is written.
"""
from __future__ import annotations

import ast
import collections
import copy
import io
import json
from pathlib import Path
import sys
import tokenize

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import release_x as RX  # noqa: E402

BUILT_SLOTS = ("X0", "X2")   # X1 is stopped; it is not built


@pytest.fixture(scope="module")
def identity():
    return RX.IdentityList()


@pytest.fixture(scope="module")
def built(identity):
    return {slot: RX.build(slot, identity) for slot in BUILT_SLOTS}


def comments(text):
    return [t for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type == tokenize.COMMENT]


def is_bare(node):
    return isinstance(node, ast.Expr) and (isinstance(node.value, ast.JoinedStr) or isinstance(node.value, ast.Constant)
                                           and isinstance(node.value.value, (str, bytes)))


def bare_strings(tree):
    return [node for node in ast.walk(tree) if is_bare(node)]


class IndependentStrip(ast.NodeTransformer):
    """The test's own reading of the transform: drop bare strings and the removed labels, map neutralised values."""

    def __init__(self, labels, values):
        self.labels, self.values = set(labels), values

    def generic_visit(self, node):
        super().generic_visit(node)
        for field, value in ast.iter_fields(node):
            if isinstance(value, list) and value and all(isinstance(s, ast.stmt) for s in value):
                kept = [s for s in value if not is_bare(s)
                        and not (isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name)
                                 and s.targets[0].id in self.labels)]
                setattr(node, field, kept or [ast.Pass()])
        return node

    def visit_Constant(self, node):
        if isinstance(node.value, str) and node.value in self.values:
            node.value = self.values[node.value]
        return node


# ----------------------------------------------------------------------------------------- a synthetic source

SAMPLE = '''"""Module header that explains the design."""
from __future__ import annotations
# =====
# Section banner
# =====

BUILD_FAMILY = 'mixed_adaptive'
IMPLEMENTATION_ID = 'mixed_adaptive.orchestrator.v99'
POLICY = {'multi_optimizer': 2, 'mixed_adaptive': 1}  # trailing note
PROMPT = ('Use the supplied family. Questions about comparisons can be prioritized in multi_optimizer. '
          'Answer with JSON; a "#" here is text, not a comment.')
NOTE = """A multi-line value
# this line is string content, not a comment
kept verbatim."""


class Empty:
    """Only a docstring."""


def f(x):  # opener comment
    """Docstring of f."""
    # comment-only line

    y = x + 1  # trailing
    "a bare string in the body"
    return y


def g(): "one-line docstring"


def h():
    z = 1; "bare after a semicolon"
    return z


def agent_main(problem):
    data = {
        # comment inside brackets
        'family': BUILD_FAMILY,
    }
    for item in (1, 2):
        """a bare string in a loop body"""
        data[item] = f(item)
    return [data, g(), h(), POLICY[BUILD_FAMILY], PROMPT, NOTE, Empty.__name__]
'''


def run_sample(text):
    namespace = {}
    exec(compile(text, "<sample>", "exec"), namespace)
    return namespace["agent_main"](None)


def test_sample_strip_removes_all_text_and_keeps_the_program(identity):
    artifact, plan, counts = RX.transform(SAMPLE, identity)
    assert not comments(artifact) and not bare_strings(ast.parse(artifact))
    assert RX.explanatory_text(artifact) == []
    assert RX.dump(ast.parse(artifact)) == RX.dump(RX.expected_tree(ast.parse(SAMPLE), plan))
    assert counts["comments"] == len(comments(SAMPLE)) == 8
    assert counts["bare_string_statements"] == len(bare_strings(ast.parse(SAMPLE))) == 7
    assert counts["labels_removed"] == ["IMPLEMENTATION_ID"]
    # layout: removed lines go, other lines stay as written
    assert "def g(): pass\n" in artifact and "class Empty:\n    pass\n" in artifact
    assert "    z = 1\n" in artifact and "    y = x + 1\n" in artifact
    assert "# this line is string content, not a comment\n" in artifact   # inside a string, untouched
    assert 'a "#" here is text' in artifact
    assert artifact.startswith("from __future__ import annotations\n\nBUILD_FAMILY = 'refresh_first'\n")
    assert "\n\n\n\n" not in artifact
    # identity: the used value is neutralised in place, the unused label is gone, the prompt token is neutralised
    assert "mixed_adaptive" not in artifact and "multi_optimizer" not in artifact and "v99" not in artifact
    assert "POLICY = {'compare_first': 2, 'refresh_first': 1}\n" in artifact
    assert "prioritized in compare_first. " in artifact
    # behaviour: the same result, after the same neutralisation of the source's values
    before, after = run_sample(SAMPLE), run_sample(artifact)
    assert identity.neutralise_tokens(json.dumps(before)) == json.dumps(after)


def test_sample_identifiers_are_unchanged_except_the_removed_label(identity):
    artifact, plan, _ = RX.transform(SAMPLE, identity)
    source_ids, artifact_ids = RX.identifiers(ast.parse(SAMPLE)), RX.identifiers(ast.parse(artifact))
    assert source_ids - artifact_ids == collections.Counter({"IMPLEMENTATION_ID": 1})
    assert not artifact_ids - source_ids


def test_a_used_identity_without_a_neutral_value_fails_the_gate(identity):
    source = ("IMPLEMENTATION_ID = 'mixed_adaptive.joint_frontier.v5'\nENGINE = 'joint_frontier'\n\n\n"
              "def agent_main(problem):\n    return [IMPLEMENTATION_ID, ENGINE]\n")
    artifact, plan, counts = RX.transform(source, identity)
    assert counts["labels_removed"] == []          # read by the code: not a removable label
    scan = RX.identity_scan(artifact, identity)
    assert {row["value"] for row in scan["undeclared"]} >= {"mixed_adaptive.joint_frontier.v5", "joint_frontier"}


def test_an_unused_identity_label_anywhere_is_removed(identity):
    source = "class A:\n    TAG = 'joint_frontier'\n\n\ndef agent_main(problem):\n    return 1\n"
    artifact, plan, counts = RX.transform(source, identity)
    assert counts["labels_removed"] == ["TAG"] and "class A:\n    pass\n" in artifact


# ----------------------------------------------------------------------------------------- planted text and identity

@pytest.mark.parametrize("plant, finding", [
    (lambda t: t + "# planted comment\n", "comment"),
    (lambda t: t.replace("def agent_main(problem):\n", "def agent_main(problem):\n    \"\"\"Planted docstring.\"\"\"\n", 1),
     "function bare string statement"),
    (lambda t: t.replace("    for item in (1, 2):\n", "    for item in (1, 2):\n        'planted bare string'\n", 1),
     "other bare string statement"),
    (lambda t: '"""Planted module header."""\n' + t, "module bare string statement"),
    (lambda t: t.replace("class Empty:\n    pass\n", "class Empty:\n    'planted class docstring'\n", 1),
     "class bare string statement"),
    (lambda t: t.replace("    z = 1\n", "    z = 1  # planted trailing comment\n", 1), "comment"),
])
def test_the_text_gate_fails_on_planted_text(identity, plant, finding):
    artifact, _, _ = RX.transform(SAMPLE, identity)
    planted = plant(artifact)
    assert planted != artifact
    found = RX.explanatory_text(planted)
    assert len(found) == 1 and found[0].startswith(finding), found


@pytest.mark.parametrize("plant, value", [
    ("TAG = 'mixed_adaptive'\n", "mixed_adaptive"),
    ("TAG = 'Mixed_Adaptive.orchestrator.v34'\n", "Mixed_Adaptive.orchestrator.v34"),
    ("TAG = 'kai'\n", "kai"),
    ("TAG = 'cruz'\n", "cruz"),
    ("TAG = 'find_goods'\n", "find_goods"),
    ("TAG = 'hot5'\n", "hot5"),
    ("TAG = 'v33'\n", "v33"),
    ("TAG = '06b193ab-a24d-7710-8000-63ad31080bf3'\n", "06b193ab-a24d-7710-8000-63ad31080bf3"),
    ("TAG = 'Answer as the joint_frontier engine does.'\n", "joint_frontier"),
    ("venus = 1\n", "venus"),
    ("def param():\n    return 1\n", "param"),
    ("print({'family': 'single_precision'})\n", "single_precision"),
])
def test_the_identity_gate_fails_on_a_planted_identity_string(identity, plant, value):
    artifact, _, _ = RX.transform(SAMPLE, identity)
    assert RX.identity_scan(artifact, identity)["undeclared"] == []
    scan = RX.identity_scan(artifact + plant, identity)
    assert value in {row["value"] for row in scan["undeclared"]} | {row["entry"] for row in scan["undeclared"]}, scan


def test_planted_text_and_identity_fail_the_full_gate_on_a_real_artifact(built, identity):
    result = built["X2"]
    source = result["source_bytes"].decode()
    clean = result["artifact"].decode()
    for planted, gate, same_ast in (
            (clean + "# note\n", "explanatory_text", True),   # a comment is not in the AST: the text gate alone catches it
            (clean.replace("BUILD_FAMILY = 'refresh_first'\n", "BUILD_FAMILY = 'refresh_first'\n"
                           "IMPLEMENTATION_ID = 'mixed_adaptive.joint_frontier.v5'\n", 1), "identity", False),
            (clean.replace("import heapq\n", "'''Planted.'''\nimport heapq\n", 1), "explanatory_text", False)):
        assert planted != clean
        gates = RX.static_gates(source, planted.encode(), result["plan"], identity)
        assert not gates[gate]["ok"] and gates["ast_equal"]["ok"] is same_ast, gate


def test_collisions_are_reported_never_silently_exempted(built, identity):
    strict = RX.IdentityList(data={**identity.data, "collisions": []})
    for slot, result in built.items():
        artifact = result["artifact"].decode()
        declared = RX.identity_scan(artifact, identity)
        bare = RX.identity_scan(artifact, strict)
        assert declared["undeclared"] == [] and declared["declared"], slot
        assert {row["entry"] for row in bare["undeclared"]} == {row["entry"] for row in declared["declared"]}, slot
        gate = result["gates"]["identity"]
        assert gate["ok"] and not gate["strict_ok"] and gate["declared_collisions"], slot


# ----------------------------------------------------------------------------------------- the real X0 and X2 sources

@pytest.mark.parametrize("slot", BUILT_SLOTS)
def test_every_static_gate_passes(built, slot):
    gates = built[slot]["gates"]
    assert built[slot]["ok"], {name: gate for name, gate in gates.items() if not gate.get("ok")}


@pytest.mark.parametrize("slot", BUILT_SLOTS)
def test_the_strip_is_mechanical(built, slot):
    result = built[slot]
    source_tree = ast.parse(result["source_bytes"])
    artifact_tree = ast.parse(result["artifact"])
    values = {old: new for old, new, how in result["plan"].values.values() if how == "whole"}
    tokens = {span: new for span, (old, new, how) in result["plan"].values.items() if how == "token"}
    reference = IndependentStrip(result["counts"]["labels_removed"], values).visit(copy.deepcopy(source_tree))
    for node in ast.walk(reference):
        if isinstance(node, ast.Constant) and hasattr(node, "lineno") and RX.span(node) in tokens:
            node.value = tokens[RX.span(node)]
    assert ast.dump(artifact_tree) == ast.dump(reference)
    assert result["gates"]["ast_equal"]["ok"] and result["gates"]["deterministic"]["ok"] and result["gates"]["idempotent"]["ok"]


@pytest.mark.parametrize("slot", BUILT_SLOTS)
def test_no_text_or_identity_remains(built, identity, slot):
    result = built[slot]
    source, artifact = result["source_bytes"].decode(), result["artifact"].decode()
    assert comments(artifact) == [] and bare_strings(ast.parse(artifact)) == []
    assert result["counts"]["comments"] == len(comments(source))
    assert result["counts"]["bare_string_statements"] == len(bare_strings(ast.parse(source)))
    assert RX.identity_scan(artifact, identity)["undeclared"] == []
    identity_values = RX.source_identity(source)
    assert set(identity_values) == {"BUILD_FAMILY", "IMPLEMENTATION_ID"}
    for value in (*identity_values.values(), "mixed_adaptive", "single_precision", "multi_optimizer", "IMPLEMENTATION_ID",
                  "orchestrator.v", "joint_frontier", "transaction_workflow", "hot5", "hot3"):
        assert value not in artifact, value


@pytest.mark.parametrize("slot", BUILT_SLOTS)
def test_no_identifier_is_renamed(built, slot):
    result = built[slot]
    source_ids = RX.identifiers(ast.parse(result["source_bytes"]))
    artifact_ids = RX.identifiers(ast.parse(result["artifact"]))
    assert source_ids - artifact_ids == collections.Counter({"IMPLEMENTATION_ID": 1})
    assert not artifact_ids - source_ids


@pytest.mark.parametrize("slot", BUILT_SLOTS)
def test_the_artifact_passes_the_builder_preflight_and_model_contract(built, slot):
    gates = built[slot]["gates"]
    assert gates["preflight"]["ok"] and gates["preflight"]["single_entry_point"]
    assert gates["model_contract"]["ok"] and gates["model_contract"]["model_override"] == "approved_roles_only"
    assert gates["size"]["ok"] and gates["entry_point"]["agent_main"] == ["FunctionDef"]


@pytest.fixture(scope="module")
def staged(built, tmp_path_factory):
    folder = tmp_path_factory.mktemp("release")
    out = {}
    for slot, result in built.items():
        path = folder / f"{slot.lower()}.py"
        path.write_bytes(result["artifact"])
        out[slot] = path
    return out


@pytest.mark.parametrize("slot", BUILT_SLOTS)
def test_the_artifact_behaves_like_its_source_on_a_small_set(built, staged, identity, slot):
    result = RX.behaviour(slot, built[slot]["source_path"], staged[slot], identity, goals=2, replays=2, mixed_limit=2)
    assert result["ok"], result
    for name in ("honest_public_goals", "r19_recorded_replays", "mixed_worlds"):
        row = result["sets"][name]
        assert row["episodes"] == 2 and row["identical"] == 2 and row["world_calls"] > 0, (name, row)
    deltas = set()
    for row in result["sets"].values():
        deltas |= {int(key.split(":")[1]) for key in row["byte_deltas_source_minus_artifact"]}
    assert deltas <= {0, 1, 3}, deltas   # mixed_adaptive -> refresh_first (1), plus multi_optimizer -> compare_first (2)


def test_the_behaviour_check_detects_a_changed_artifact(built, identity, tmp_path):
    changed = built["X0"]["artifact"].decode().replace("'refresh_first': {'samples': 5,", "'refresh_first': {'samples': 4,", 1)
    assert changed != built["X0"]["artifact"].decode()
    path = tmp_path / "x0-changed.py"
    path.write_text(changed)
    result = RX.behaviour("X0", built["X0"]["source_path"], path, identity, goals=1, replays=0, mixed=False)
    assert not result["ok"] and result["sets"]["honest_public_goals"]["diverged"][0]["differs"]


@pytest.mark.parametrize("slot", BUILT_SLOTS)
def test_a_written_release_matches_a_fresh_build(built, slot):
    folder = ROOT / Path(RX.SLOTS[slot]["artifact"]).parent
    record_path = folder / "release.json"
    if not record_path.exists():
        pytest.skip(f"no written release for {slot}")
    record = json.loads(record_path.read_text())
    if record["source"]["sha256"] != RX.sha256(built[slot]["source_bytes"]):
        pytest.skip(f"the {slot} source changed after its release was written")
    written = (folder / "agent.py").read_bytes()
    assert written == built[slot]["artifact"]
    assert record["artifact"]["sha256"] == RX.sha256(written) and record["artifact"]["bytes"] == len(written)
    assert record["ok"] and all(gate.get("ok") for gate in record["gates"].values())
    assert record["identity_list"]["sha256"] == RX.IdentityList().sha256
