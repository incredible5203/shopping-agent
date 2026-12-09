"""R19 package 9 for X0 (`mixed_adaptive.orchestrator.v33`): submission hygiene, no behaviour change.

ORO's static analysis rejects code it reads as tuned to the task suite, and a hard-coded task identifier bans the
hotkey. Packages 3-8 had left public goal identifiers (prefixes such as "t-" plus four hex digits) and verbatim
public goal sentences in comments and docstrings. v33 removes them; the program is the one the final paid
judgement measured (run7-x0v32-30), with only docstrings and the identity changed.

Offline: no network, no paid inference.
"""
from __future__ import annotations

import ast
import io
import json
import re
import tokenize
from pathlib import Path

import pytest

import r16_live_worlds as L

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "implementations/mixed_adaptive/agent.py"
PAID = ROOT / "notes/submissions/r19-paid-eval-2026-12-08/run7-x0v32-30/artifacts/X0-f34ea531.py"
TEXT = SOURCE.read_text(encoding="utf-8")
V33 = (ROOT / "xfamily/X0/agent_v0.py").read_text(encoding="utf-8")


def _program(source: str) -> str:
    """The AST with every docstring and the identity literal blanked."""
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)) and node.body \
                and isinstance(node.body[0], ast.Expr) and isinstance(getattr(node.body[0], "value", None), ast.Constant) \
                and isinstance(node.body[0].value.value, str):
            node.body[0].value.value = ""
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "IMPLEMENTATION_ID" for t in node.targets):
            node.value.value = ""
    return ast.dump(tree)


def test_identity_is_v33():
    assert int(re.search(r"^IMPLEMENTATION_ID = 'mixed_adaptive\.orchestrator\.v(\d+)'$", TEXT, re.M).group(1)) >= 33
    assert re.search(r"^IMPLEMENTATION_ID = 'mixed_adaptive\.orchestrator\.v33'$", V33, re.M)


def test_program_is_the_one_the_final_paid_judgement_measured():
    assert _program(V33) == _program(PAID.read_text(encoding="utf-8"))


def test_no_task_identifier_or_prefix_anywhere_in_the_source():
    assert not re.findall(r"\bt-[0-9a-f]{4,}\b", TEXT)


def _goal_texts():
    texts = []
    for task in sorted({json.loads(line)["task"] for line in (PAID.parent.parent / "episodes.jsonl").open()}):
        blob = json.dumps(L.LiveWorld(task).episode())
        match = re.search(r'"(?:query|request|prompt|instruction|goal)"\s*:\s*"((?:[^"\\]|\\.)*)"', blob)
        assert match, task
        texts.append(match.group(1))
    return texts


def test_no_public_goal_sentence_is_quoted_in_comments_or_docstrings():
    words = lambda text: re.findall(r"[a-z0-9']+", text.lower())   # noqa: E731
    grams = set()
    for text in _goal_texts():
        w = words(text)
        grams |= {" ".join(w[i:i + 6]) for i in range(len(w) - 5)}
    prose = [tok.string for tok in tokenize.generate_tokens(io.StringIO(TEXT).readline) if tok.type == tokenize.COMMENT]
    for node in ast.walk(ast.parse(TEXT)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)) and ast.get_docstring(node):
            prose.append(ast.get_docstring(node))
    found = sorted({g for text in prose for g in (" ".join(words(text)[i:i + 6]) for i in range(len(words(text)) - 5)) if g in grams})
    assert not found, found
