#!/usr/bin/env python3
"""Release step for the X family: build and gate the submission artifact of one slot.

The X sources (``implementations/mixed_adaptive/agent.py`` X0, ``alternate.py`` X1, ``x2.py`` X2) keep their
docstrings, comments and identity constants for development, tests and checkpoints. This step produces the bytes
that are submitted, under ``release/<slot>/agent.py``, with a record ``release/<slot>/release.json`` beside it.
Rules: AGENTS.md, "Standing development guidelines (user, December 9, 2026)". Record:
``notes/release-gate/README.md``.

Transform (text only; no identifier is renamed, nothing is minified, encoded or packed):

1. Every bare string statement (module, class and function docstrings and any other string expression statement)
   is removed. Positions come from the AST; a statement on lines of its own is deleted with its lines, and a block
   left empty gets ``pass`` at the statement's place.
2. Every comment is removed. Positions come from ``tokenize``; a comment-only line is deleted, a trailing comment is
   cut with the whitespace before it.
3. Identity strings from ``release/identity-list.json``: an assignment whose value names an identity and whose name
   the code never reads (``IMPLEMENTATION_ID``) is removed like a docstring; a string value the code uses is
   replaced in its own literal by the entry's neutral value (whole value, or a delimited token inside a longer
   string such as a prompt). A used identity without a neutral value stops the build.

Gates (each one fails the build; nothing is written unless all pass):

* explanatory text: no comment and no bare string statement anywhere in the artifact;
* identity: no identity-list entry or pattern in any string value or identifier, matched as whole strings
  (case-insensitive), and as delimited tokens for token entries; a match is accepted only when the list declares
  it as a collision, and every accepted match is reported;
* AST: ``ast.dump`` of the artifact equals that of the source after the same transform applied to the source AST;
  the identifiers are the source's, minus those of removed label statements only;
* bytes: strict UTF-8, one synchronous top-level ``agent_main``, below 1,000,000 bytes, and
  ``prepare_miners.preflight_source`` (below 900,000 bytes, imports, calls) and
  ``prepare_miners.validate_model_contract`` pass; the build is deterministic and idempotent;
* behaviour: on the honest 30 public goals, every recorded R19 replay episode of the slot and the mixed-world set,
  the artifact makes exactly the same world calls (names and arguments), orders, declines and shopper messages, and
  stops for the same stated reason with the same verdict, as the source; its model requests and telemetry equal
  the source's after the same identity neutralisation (telemetry byte counts are compared as recorded deltas,
  since a neutral value may be shorter than the identity string it replaces).

Usage (from private/oro; offline, no network and no paid call):
    PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 release_x.py X0
    python3 release_x.py X2 [--no-behaviour] [--goals N] [--replays N] [--json PATH]
    python3 release_x.py X0 --verify     # rebuild in memory and compare with release/x0 (no write)
"""
from __future__ import annotations

import argparse
import ast
import collections
import copy
import datetime
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import tokenize

ROOT = Path(__file__).resolve().parent
IDENTITY_LIST = ROOT / "release" / "identity-list.json"
OFFICIAL_LIMIT = 1_000_000
SLOTS = {
    "X0": {"source": "implementations/mixed_adaptive/agent.py", "artifact": "release/x0/agent.py"},
    "X1": {"source": "implementations/mixed_adaptive/alternate.py", "artifact": "release/x1/agent.py"},
    "X2": {"source": "implementations/mixed_adaptive/x2.py", "artifact": "release/x2/agent.py"},
}
IDENTITY_NAMES = ("BUILD_FAMILY", "IMPLEMENTATION_ID")   # read from the source into the record
PROMPT_MIN_CHARS = 120
EXAMPLES = 3
BUILDER_BYTES = Path(__file__).read_bytes()   # the builder that runs, hashed once at start


class BuildError(Exception):
    """The transform cannot be applied mechanically; the build stops."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --------------------------------------------------------------------------- identity list

class IdentityList:
    def __init__(self, path: Path = IDENTITY_LIST, data: dict | None = None):
        raw = path.read_bytes() if data is None else json.dumps(data, sort_keys=True).encode()
        self.path = path
        self.data = json.loads(raw) if data is None else data
        self.sha256 = sha256(raw)
        self.version = self.data["version"]
        self.entries = [dict(e, key=e["value"].casefold()) for e in self.data["entries"]]
        self.by_key = {e["key"]: e for e in self.entries}
        if len(self.by_key) != len(self.entries):
            raise BuildError("identity list has duplicate entries")
        self.patterns = [dict(p, compiled=re.compile(p["regex"], re.I)) for p in self.data.get("patterns", [])]
        self.collisions = {(c["value"].casefold(), kind): c for c in self.data.get("collisions", []) for kind in c["kinds"]}
        self.remove_unused_labels = bool(self.data.get("remove_unused_labels", True))
        tokens = sorted((e for e in self.entries if e.get("token")), key=lambda e: -len(e["key"]))
        self.token_entries = tokens

    @staticmethod
    def token_regex(value: str) -> re.Pattern:
        return re.compile(r"(?<![A-Za-z0-9])" + re.escape(value) + r"(?![A-Za-z0-9])", re.I)

    def whole(self, value: str):
        """The entry or pattern that ``value`` equals as a whole string (case-insensitive), else None."""
        key = value.casefold()
        if key in self.by_key:
            return self.by_key[key]["value"], self.by_key[key]["category"]
        for pattern in self.patterns:
            if pattern["compiled"].fullmatch(value):
                return value, pattern["name"]
        return None

    def tokens(self, value: str, *, all_entries: bool = False):
        """[(entry value or pattern match, category, start)] of delimited identity tokens inside ``value``."""
        found = []
        entries = self.entries if all_entries else self.token_entries
        for entry in entries:
            for match in self.token_regex(entry["value"]).finditer(value):
                found.append((entry["value"], entry["category"], match.start()))
        for pattern in self.patterns:
            if all_entries or pattern.get("token"):
                bounded = re.compile(r"(?<![A-Za-z0-9])(?:" + pattern["regex"] + r")(?![A-Za-z0-9])", re.I)
                for match in bounded.finditer(value):
                    found.append((match.group(0), pattern["name"], match.start()))
        return found

    def neutral(self, value: str):
        entry = self.by_key.get(value.casefold())
        return entry.get("neutral") if entry else None

    def neutralise_tokens(self, value: str) -> str:
        """``value`` with every delimited token entry that has a neutral value replaced by it."""
        for entry in self.token_entries:
            if entry.get("neutral"):
                value = self.token_regex(entry["value"]).sub(entry["neutral"], value)
        return value

    def collision(self, value: str, kind: str):
        return self.collisions.get((value.casefold(), kind))


# --------------------------------------------------------------------------- AST helpers

def is_bare_string(statement: ast.stmt) -> bool:
    if not isinstance(statement, ast.Expr):
        return False
    value = statement.value
    return isinstance(value, ast.JoinedStr) or isinstance(value, ast.Constant) and isinstance(value.value, (str, bytes))


def statement_lists(tree: ast.AST):
    """(node, field, statements) for every list of statements in the tree."""
    for node in ast.walk(tree):
        for field, value in ast.iter_fields(node):
            if isinstance(value, list) and value and all(isinstance(item, ast.stmt) for item in value):
                yield node, field, value


def docstring_kind(parent: ast.AST, field: str, index: int) -> str:
    if index == 0 and field == "body":
        if isinstance(parent, ast.Module):
            return "module"
        if isinstance(parent, ast.ClassDef):
            return "class"
        if isinstance(parent, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return "function"
    return "other"


def loaded_names(tree: ast.AST) -> set[str]:
    """Names the code reads: loads, deletions, attribute names and string constants that equal a name."""
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Store):
            names.add(node.id)
        elif isinstance(node, ast.Attribute):
            names.add(node.attr)
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            names.update(node.names)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.isidentifier():
            names.add(node.value)
    return names


def label_target(statement: ast.stmt):
    """(name, value node) for ``NAME = 'string'`` / ``NAME: T = 'string'``, else None."""
    if isinstance(statement, ast.Assign) and len(statement.targets) == 1:
        target, value = statement.targets[0], statement.value
    elif isinstance(statement, ast.AnnAssign) and statement.value is not None:
        target, value = statement.target, statement.value
    else:
        return None
    if isinstance(target, ast.Name) and isinstance(value, ast.Constant) and isinstance(value.value, str):
        return target.id, value
    return None


def _own_names(node: ast.AST) -> list[str]:
    """The identifiers a single node carries itself (not those of its children)."""
    if isinstance(node, ast.Name):
        return [node.id]
    if isinstance(node, ast.Attribute):
        return [node.attr]
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [node.name]
    if isinstance(node, ast.arg):
        return [node.arg]
    if isinstance(node, ast.keyword):
        return [node.arg] if node.arg else []
    if isinstance(node, ast.alias):
        return node.name.split(".") + ([node.asname] if node.asname else [])
    if isinstance(node, ast.ImportFrom):
        return node.module.split(".") if node.module else []
    if isinstance(node, (ast.Global, ast.Nonlocal)):
        return list(node.names)
    if isinstance(node, ast.ExceptHandler):
        return [node.name] if node.name else []
    if isinstance(node, (ast.MatchAs, ast.MatchStar)):
        return [node.name] if node.name else []
    if isinstance(node, ast.MatchMapping):
        return [node.rest] if node.rest else []
    if isinstance(node, ast.MatchClass):
        return list(node.kwd_attrs)
    if type(node).__name__ in ("TypeVar", "ParamSpec", "TypeVarTuple"):
        return [node.name]
    return []


def identifiers(tree: ast.AST) -> collections.Counter:
    """Every identifier occurrence in the tree (names, attributes, definitions, arguments, keywords, imports)."""
    out = collections.Counter()
    for node in ast.walk(tree):
        out.update(_own_names(node))
    return out


def identifier_sites(tree: ast.AST) -> list[tuple[str, int | None]]:
    """[(identifier, line)] for every identifier occurrence (for reports)."""
    return [(name, getattr(node, "lineno", None)) for node in ast.walk(tree) for name in _own_names(node)]


def dump(tree: ast.AST) -> str:
    return ast.dump(tree, include_attributes=False)


def span(node: ast.AST) -> tuple:
    return node.lineno, node.col_offset, node.end_lineno, node.end_col_offset


# --------------------------------------------------------------------------- plan

class Plan:
    """What the transform removes and replaces, computed once from the source AST and the identity list."""

    def __init__(self, tree: ast.Module, identity: IdentityList):
        self.removed = {}        # span of a removed statement -> {"kind", "pass": bool}
        self.values = {}         # span of a Constant -> (old value, new value, "whole" | "token")
        self.labels = []         # names of removed label statements
        self.errors = []
        loaded = loaded_names(tree)
        inside_fstring = {id(part) for node in ast.walk(tree) if isinstance(node, ast.JoinedStr)
                          for part in ast.walk(node) if part is not node}
        removed_values = set()
        for parent, field, statements in statement_lists(tree):
            remove = []
            for index, statement in enumerate(statements):
                if is_bare_string(statement):
                    remove.append((index, statement, docstring_kind(parent, field, index)))
                    continue
                label = label_target(statement)
                if label and identity.remove_unused_labels and label[0] not in loaded and self._names_identity(label[1].value, identity):
                    remove.append((index, statement, "label"))
                    self.labels.append(label[0])
                    removed_values.add(id(label[1]))
            for position, (index, statement, kind) in enumerate(remove):
                emptied = len(remove) == len(statements)
                self.removed[span(statement)] = {"kind": kind, "pass": emptied and position == 0, "line": statement.lineno}
                for inner in ast.walk(statement):
                    removed_values.add(id(inner))
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Constant) and isinstance(node.value, str)) or id(node) in removed_values:
                continue
            new, how = self._neutralise(node.value, identity)
            if new is None:
                continue
            if id(node) in inside_fstring:
                self.errors.append(f"line {node.lineno}: identity text inside an f-string is not supported")
                continue
            self.values[span(node)] = (node.value, new, how)
    @staticmethod
    def _names_identity(value: str, identity: IdentityList) -> bool:
        return bool(identity.whole(value) or identity.tokens(value))

    @staticmethod
    def _neutralise(value: str, identity: IdentityList):
        neutral = identity.neutral(value)
        if neutral is not None:
            return neutral, "whole"
        if identity.whole(value):
            return None, None
        patterns = {p["name"] for p in identity.patterns}
        if any(category in patterns for _, category, _ in identity.tokens(value)):
            return None, None   # an implementation id or UUID inside a string: no partial rewrite, the gate reports it
        replaced = identity.neutralise_tokens(value)
        return (replaced, "token") if replaced != value else (None, None)


def expected_tree(source_tree: ast.Module, plan: Plan) -> ast.Module:
    """The source AST after the transform, computed on the AST alone (the reference for the AST gate)."""
    tree = copy.deepcopy(source_tree)
    lists = list(statement_lists(tree))
    for parent, field, statements in lists:
        kept = [s for s in statements if span(s) not in plan.removed]
        if not kept:
            kept = [ast.Pass()]
        setattr(parent, field, kept)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and hasattr(node, "lineno") and span(node) in plan.values:
            node.value = plan.values[span(node)][1]
    return tree


# --------------------------------------------------------------------------- text transform

class Text:
    def __init__(self, text: str):
        self.text = text
        self.lines = text.splitlines(keepends=True)
        self.starts = [0, 0]
        for line in self.lines:
            self.starts.append(self.starts[-1] + len(line))
        # self.starts[row] is the offset of 1-based row; self.starts[len(lines) + 1] is the end of the text

    def line(self, row: int) -> str:
        return self.lines[row - 1]

    def char_col(self, row: int, byte_col: int) -> int:
        return len(self.line(row).encode("utf-8")[:byte_col].decode("utf-8"))

    def offset(self, row: int, col: int) -> int:
        return self.starts[row] + col

    def node_range(self, node_span: tuple) -> tuple[int, int]:
        row, col, end_row, end_col = node_span
        return self.offset(row, self.char_col(row, col)), self.offset(end_row, self.char_col(end_row, end_col))

    def rows_range(self, first: int, last: int) -> tuple[int, int]:
        return self.starts[first], self.starts[last + 1]


def _line_body(line: str) -> str:
    return line.rstrip("\r\n")


def _statement_edit(text: Text, node_span: tuple, needs_pass: bool) -> tuple[int, int, str]:
    row, _, end_row, _ = node_span
    start, end = text.node_range(node_span)
    first, last = text.line(row), text.line(end_row)
    prefix = first[: start - text.starts[row]]
    suffix = _line_body(last[end - text.starts[end_row]:])
    if not prefix.strip() and (not suffix.strip() or suffix.strip().startswith("#")):
        lo, hi = text.rows_range(row, end_row)
        newline = last[len(_line_body(last)):] or "\n"
        return lo, hi, (prefix + "pass" + newline) if needs_pass else ""
    if row == end_row:
        if needs_pass:
            return start, end, "pass"
        after = re.match(r"\s*;\s*", suffix)
        if after and suffix[after.end():].strip() and not suffix[after.end():].strip().startswith("#"):
            return start, end + after.end(), ""
        before = re.search(r";\s*$", prefix)
        if before:
            return text.starts[row] + before.start(), end, ""
    raise BuildError(f"line {row}: removed statement shares its lines in an unsupported layout")


def _comment_edits(text: Text, tokens: list) -> list[tuple[int, int, str]]:
    edits = []
    for token in tokens:
        if token.type != tokenize.COMMENT:
            continue
        row, col = token.start
        line = text.line(row)
        body = _line_body(line)
        if not body[:col].strip():
            lo, hi = text.rows_range(row, row)
            edits.append((lo, hi, ""))
        else:
            cut = len(body[:col].rstrip())
            edits.append((text.starts[row] + cut, text.starts[row] + len(body), ""))
    return edits


STRING_PREFIX = re.compile(r"^([A-Za-z]*)('''|\"\"\"|'|\")")


def _replace_in_token(raw: str, old_value: str, new_value: str, how: str, identity: IdentityList) -> str:
    match = STRING_PREFIX.match(raw)
    prefix, quote = match.group(1), match.group(2)
    body = raw[len(prefix) + len(quote): len(raw) - len(quote)]
    if how == "whole":
        if body != old_value or any(ch in new_value for ch in "\\'\"\n"):
            raise BuildError(f"identity literal {raw[:60]!r} is not a plain literal")
        return prefix + quote + new_value + quote
    for entry in identity.token_entries:
        if entry.get("neutral"):
            pattern = re.compile(r"(?:(?<![A-Za-z0-9])|(?<=\\[ntr]))" + re.escape(entry["value"]) + r"(?![A-Za-z0-9])", re.I)
            body = pattern.sub(entry["neutral"], body)
    return prefix + quote + body + quote


def _value_edits(text: Text, tokens: list, plan: Plan, identity: IdentityList) -> list[tuple[int, int, str]]:
    strings = [t for t in tokens if t.type == tokenize.STRING]
    edits = []
    for node_span, (old, new, how) in plan.values.items():
        lo, hi = text.node_range(node_span)
        parts = [t for t in strings if lo <= text.offset(*t.start) and text.offset(*t.end) <= hi]
        if not parts:
            raise BuildError(f"line {node_span[0]}: no string token for an identity value")
        if how == "whole" and len(parts) != 1:
            raise BuildError(f"line {node_span[0]}: identity value split over several literals")
        rebuilt = []
        for part in parts:
            raw = part.string
            fresh = _replace_in_token(raw, old, new, how, identity)
            rebuilt.append(ast.literal_eval(fresh))
            if fresh != raw:
                edits.append((text.offset(*part.start), text.offset(*part.end), fresh))
        if "".join(rebuilt) != new:
            raise BuildError(f"line {node_span[0]}: literal rewrite does not give the planned value")
    return edits


def _apply(source: str, edits: list[tuple[int, int, str]]) -> str:
    """Apply (start, end, replacement) edits; an edit inside a larger one (a comment on a removed line) is dropped."""
    merged = []
    for edit in sorted(set(edits), key=lambda e: (e[0], -e[1])):
        if merged and edit[0] < merged[-1][1]:
            if edit[1] <= merged[-1][1]:
                continue
            raise BuildError(f"overlapping edits at offset {edit[0]}")
        merged.append(edit)
    out, cursor = [], 0
    for lo, hi, replacement in merged:
        out.append(source[cursor:lo])
        out.append(replacement)
        cursor = hi
    out.append(source[cursor:])
    return "".join(out)


def _blank_line_edits(text: Text, tokens: list, edits: list[tuple[int, int, str]]) -> list[tuple[int, int, str]]:
    """Blank lines to drop where removed lines leave a hole: the blank runs around a removed block merge into the
    longest of them (none at the start of the file, at its end, or right after a block opener). Blank lines inside
    strings and all other blank lines are kept."""
    row_of = {start: row for row, start in enumerate(text.starts) if row}
    deleted = set()
    for lo, hi, replacement in edits:
        if replacement == "" and lo in row_of and hi in row_of and row_of[hi] > row_of[lo]:
            deleted.update(range(row_of[lo], row_of[hi]))
        elif replacement == "" and lo in row_of and hi == len(text.text):
            deleted.update(range(row_of[lo], len(text.lines) + 1))
    in_string = set()
    for token in tokens:
        if token.end[0] > token.start[0] and token.type not in (tokenize.NL, tokenize.NEWLINE):
            in_string.update(range(token.start[0] + 1, token.end[0] + 1))
    comment_col = {t.start[0]: t.start[1] for t in tokens if t.type == tokenize.COMMENT}
    total = len(text.lines)

    def blank(row):
        return row not in deleted and row not in in_string and not text.line(row).strip()

    extra, row = [], 1
    while row <= total:
        if not (row in deleted or blank(row)):
            row += 1
            continue
        start = row
        while row <= total and (row in deleted or blank(row)):
            row += 1
        region = range(start, row)
        if not any(r in deleted for r in region):
            continue
        runs, current = [], []
        for r in region:
            if r in deleted:
                runs.append(current)
                current = []
            else:
                current.append(r)
        runs.append(current)
        keep = max(len(run) for run in runs)
        if start == 1 or row > total:
            keep = 0
        else:
            previous = text.line(start - 1)
            code = previous[: comment_col[start - 1]] if start - 1 in comment_col else previous
            if code.rstrip().endswith(":") and not runs[0]:
                keep = 0
        blanks = [r for r in region if r not in deleted]
        for r in blanks[: len(blanks) - keep]:
            extra.append((*text.rows_range(r, r), ""))
    return extra


def transform(source: str, identity: IdentityList):
    """(artifact text, plan, counts) for one source text."""
    tree = ast.parse(source)
    plan = Plan(tree, identity)
    if plan.errors:
        raise BuildError("; ".join(plan.errors[:20]))
    text = Text(source)
    tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    edits = [_statement_edit(text, node_span, row["pass"]) for node_span, row in plan.removed.items()]
    comment_edits = _comment_edits(text, tokens)
    edits += comment_edits + _value_edits(text, tokens, plan, identity)
    edits += _blank_line_edits(text, tokens, edits)
    artifact = _apply(source, edits).lstrip("\r\n")
    if not artifact.endswith("\n"):
        artifact += "\n"
    comments = [t for t in tokens if t.type == tokenize.COMMENT]
    counts = {
        "comments": len(comments),
        "comment_only_lines": sum(1 for t in comments if not _line_body(text.line(t.start[0]))[: t.start[1]].strip()),
        "bare_strings": dict(sorted(collections.Counter(row["kind"] for row in plan.removed.values() if row["kind"] != "label").items())),
        "docstrings": sum(1 for row in plan.removed.values() if row["kind"] in ("module", "class", "function")),
        "bare_string_statements": sum(1 for row in plan.removed.values() if row["kind"] != "label"),
        "pass_inserted": sum(1 for row in plan.removed.values() if row["pass"]),
        "labels_removed": list(plan.labels),
        "values_neutralised": len(plan.values),
        "lines": {"source": source.count("\n"), "artifact": artifact.count("\n")},
        "bytes": {"source": len(source.encode()), "artifact": len(artifact.encode())},
    }
    return artifact, plan, counts


# --------------------------------------------------------------------------- gates

def explanatory_text(text: str) -> list[str]:
    """Comments and bare string statements (any docstring included) in ``text``."""
    tree = ast.parse(text)
    found = []
    for parent, field, statements in statement_lists(tree):
        for index, statement in enumerate(statements):
            if is_bare_string(statement):
                found.append(f"{docstring_kind(parent, field, index)} bare string statement (line {statement.lineno})")
    found += [f"comment (line {t.start[0]})" for t in tokenize.generate_tokens(io.StringIO(text).readline)
              if t.type == tokenize.COMMENT]
    return sorted(found, key=lambda s: int(re.search(r"line (\d+)", s).group(1)))


def identity_scan(text: str, identity: IdentityList) -> dict:
    """Every identity match in the string values and identifiers of ``text``: declared collisions and the rest."""
    tree = ast.parse(text)
    matches = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)):
            value = node.value if isinstance(node.value, str) else node.value.decode("latin-1")
            whole = identity.whole(value)
            if whole:
                matches.append({"kind": "string", "match": "whole", "value": value, "entry": whole[0],
                                "category": whole[1], "line": node.lineno})
            for token, category, start in identity.tokens(value):
                if whole and token.casefold() == value.casefold():
                    continue
                matches.append({"kind": "string", "match": "token", "value": token, "entry": token, "category": category,
                                "line": node.lineno, "context": value[max(0, start - 40): start + len(token) + 40]})
    for name, line in identifier_sites(tree):
        whole = identity.whole(name)
        if whole:
            matches.append({"kind": "identifier", "match": "whole", "value": name, "entry": whole[0],
                            "category": whole[1], "line": line})
        else:
            for token, category, _ in identity.tokens(name):
                matches.append({"kind": "identifier", "match": "token", "value": name, "entry": token,
                                "category": category, "line": line})
    declared, undeclared = [], []
    for row in matches:
        collision = identity.collision(row["entry"], row["kind"]) if row["match"] == "whole" else None
        (declared if collision else undeclared).append(row)
    return {"matches": len(matches), "declared": declared, "undeclared": undeclared}


def summarise_matches(rows: list[dict]) -> dict:
    """{entry/kind: {"count", "lines": first lines}} for a compact record."""
    out = collections.defaultdict(lambda: {"count": 0, "lines": []})
    for row in rows:
        key = f"{row['entry']} ({row['kind']}, {row['category']})"
        out[key]["count"] += 1
        if len(out[key]["lines"]) < 8:
            out[key]["lines"].append(row["line"])
    return dict(sorted(out.items()))


def text_mentions(text: str, identity: IdentityList) -> dict:
    """Reported, never failing: identity words inside longer strings (prompt-like strings separately)."""
    tree = ast.parse(text)
    prompts, others = [], collections.defaultdict(list)
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
            continue
        value = node.value
        prompt_like = len(value) >= PROMPT_MIN_CHARS and len(value.split()) >= 15
        for token, category, start in identity.tokens(value, all_entries=True):
            if token.casefold() == value.casefold():
                continue
            context = value[max(0, start - 50): start + len(token) + 50].replace("\n", " ")
            if prompt_like:
                prompts.append({"line": node.lineno, "token": token, "category": category, "context": context})
            else:
                others[f"{token.casefold()} ({category})"].append({"line": node.lineno, "context": context})
    return {"prompt_like": prompts,
            "other_strings": {key: {"count": len(rows), "examples": rows[:EXAMPLES]} for key, rows in sorted(others.items())}}


def entry_points(tree: ast.Module) -> list[str]:
    return [type(n).__name__ for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == "agent_main"]


def static_gates(source: str, artifact_bytes: bytes, plan: Plan, identity: IdentityList) -> dict:
    sys.path.insert(0, str(ROOT))
    import prepare_miners
    gates = {}
    try:
        artifact = artifact_bytes.decode("utf-8", errors="strict")
        gates["utf8"] = {"ok": True}
    except UnicodeDecodeError as error:
        return {"utf8": {"ok": False, "error": str(error)}}
    tree = ast.parse(artifact)
    found = explanatory_text(artifact)
    gates["explanatory_text"] = {"ok": not found, "findings": found}
    scan = identity_scan(artifact, identity)
    gates["identity"] = {"ok": not scan["undeclared"], "matches": scan["matches"],
                         "undeclared": summarise_matches(scan["undeclared"]),
                         "declared_collisions": summarise_matches(scan["declared"]),
                         "strict_ok": scan["matches"] == 0, "list_version": identity.version}
    source_tree = ast.parse(source)
    expected = expected_tree(source_tree, plan)
    gates["ast_equal"] = {"ok": dump(tree) == dump(expected),
                          "reference": "ast.dump(expected_tree(source)) with include_attributes=False"}
    removed_ids = collections.Counter()
    for parent, field, statements in statement_lists(source_tree):
        for statement in statements:
            if span(statement) in plan.removed:
                removed_ids.update(identifiers(statement))
    have, had = identifiers(tree), identifiers(source_tree)
    missing = had - have
    added = have - had
    gates["identifiers"] = {"ok": missing == removed_ids and not added and have == identifiers(expected),
                            "distinct": len(have), "occurrences": sum(have.values()),
                            "removed_with_statements": dict(removed_ids), "added": dict(added),
                            "missing_unexplained": dict(missing - removed_ids)}
    entries = entry_points(tree)
    gates["entry_point"] = {"ok": entries == ["FunctionDef"], "agent_main": entries}
    gates["size"] = {"ok": len(artifact_bytes) < OFFICIAL_LIMIT, "bytes": len(artifact_bytes), "limit": OFFICIAL_LIMIT}
    try:
        gates["preflight"] = {"ok": True, **prepare_miners.preflight_source(artifact_bytes)}
    except (ValueError, SyntaxError) as error:
        gates["preflight"] = {"ok": False, "error": str(error)}
    try:
        gates["model_contract"] = {"ok": True, **prepare_miners.validate_model_contract(artifact_bytes)}
    except (ValueError, SyntaxError) as error:
        gates["model_contract"] = {"ok": False, "error": str(error)}
    again, _, _ = transform(source, identity)
    restripped, replan, _ = transform(artifact, identity)
    gates["deterministic"] = {"ok": again.encode() == artifact_bytes}
    gates["idempotent"] = {"ok": restripped == artifact and not replan.removed and not replan.values}
    return gates


# --------------------------------------------------------------------------- behaviour equivalence

def _test_modules():
    tests = ROOT / "tests"
    for path in (str(tests), "/tmp/oro-private-test-deps"):
        if path not in sys.path:
            sys.path.insert(0, path)
    import r16_live_worlds as L
    import r16_mixed_live_responders as R16R
    import r17_live_worlds as H
    import r19_x2_responders as X   # registers X2 in the mixed-world table
    import r19_mixed_worlds as M
    import r19_real_replay as R
    return L, R16R, H, X, M, R


def honest_responder(slot, world):
    L, R16R, H, X, M, R = _test_modules()
    if slot == "X0":
        return R16R.x0(world, "honest")
    if slot == "X1":
        return R16R.x1(world, "honest")
    return X.x2_responder(world)


def _normal(value, identity: IdentityList | None) -> str:
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, default=repr)
    return identity.neutralise_tokens(text) if identity else text


SIZE_KEY = re.compile(r"(?:^|_)bytes$")


def _sizes(events):
    """(masked events, [(event index, key, value)]): byte counts of payloads are masked, because neutral values may
    differ in length from the identity strings they replace; the masked values are compared separately."""
    masked, sizes = [], []
    for index, event in enumerate(events):
        row = dict(event)
        for key in sorted(row):
            if SIZE_KEY.search(key) and isinstance(row[key], int):
                sizes.append((index, key, row[key]))
                row[key] = "<bytes>"
        masked.append(row)
    return masked, sizes


def _trace(world, requests, events, error, hung, verdict, identity):
    """What must match: the world's view of the episode exactly; model requests and telemetry after neutralising
    the source's identity strings (``identity`` is None for the artifact side)."""
    stops = [e for e in events if e.get("event") in ("episode", "blocked", "inference_blocked", "stop")]
    masked, sizes = _sizes(events)
    return {
        "world_calls": json.dumps([[c.get("name"), c.get("args")] for c in world.calls], sort_keys=True, default=repr),
        "orders": json.dumps(world.orders, sort_keys=True, default=repr),
        "declines": json.dumps(world.declines, sort_keys=True, default=repr),
        "messages": json.dumps(list(getattr(world, "messages", [])), sort_keys=True, default=repr),
        "verdict": verdict.category if verdict else None,
        "error": error, "hung": hung,
        "stop": _normal(stops[-1] if stops else None, identity),
        "requests": [_normal(r, identity) for r in requests],
        "request_bytes": [len(json.dumps(r, ensure_ascii=False).encode()) for r in requests],
        "events": _normal(masked, identity),
        "event_sizes": sizes,
    }


COMPARED = ("world_calls", "orders", "declines", "messages", "verdict", "error", "hung", "stop", "requests", "events",
            "served", "no_recording")


def _compare(source_trace, artifact_trace):
    return [key for key in COMPARED if key in source_trace and source_trace[key] != artifact_trace[key]]


def _size_deltas(source_trace, artifact_trace):
    """Source minus artifact for every masked telemetry size and every model request body (bytes)."""
    deltas = collections.Counter()
    if [(i, k) for i, k, _ in source_trace["event_sizes"]] == [(i, k) for i, k, _ in artifact_trace["event_sizes"]]:
        deltas.update(f"event:{a[2] - b[2]}" for a, b in zip(source_trace["event_sizes"], artifact_trace["event_sizes"]))
    else:
        deltas["event:misaligned"] += 1
    deltas.update(f"request:{a - b}" for a, b in zip(source_trace["request_bytes"], artifact_trace["request_bytes"]))
    return deltas


def _honest_run(slot, path, task, identity):
    L, R16R, H, X, M, R = _test_modules()
    world = L.LiveWorld(task)
    run = L.run_engine(L.load_engine(slot, path=path), world, honest_responder(slot, world))
    return _trace(world, run.proxy.requests, run.events, run.error, run.hung, run.verdict, identity)


def _replay_run(path, episode, identity, watchdog=120):
    L, R16R, H, X, M, R = _test_modules()
    module, _ = R.fresh_engine(path)
    world = L.LiveWorld(episode.task)
    replay = R.Replay(episode)
    proxy = R.ReplayProxy(world, replay)
    try:
        events, error, hung, _ = R._run(module, world, proxy, watchdog)
    finally:
        sys.modules.pop(module.__name__, None)
    trace = _trace(world, proxy.requests, events, error, hung, L.judge(world), identity)
    trace["served"] = json.dumps(replay.served)
    trace["no_recording"] = json.dumps(replay.no_recording)
    return trace


def behaviour(slot: str, source_path: Path, artifact_path: Path, identity: IdentityList, *,
              goals: int | None = None, replays: int | None = None, mixed: bool = True, mixed_limit: int | None = None,
              tasks: list[str] | None = None, log=None) -> dict:
    """Run source and artifact on the same inputs in this process and compare everything they do."""
    L, R16R, H, X, M, R = _test_modules()
    say = log or (lambda *_: None)
    started = time.monotonic()
    out = {"ok": True, "sets": {}}

    def record(name, rows):
        diverged = [row for row in rows if row["differs"]]
        out["sets"][name] = {
            "episodes": len(rows), "identical": len(rows) - len(diverged),
            "diverged": [{k: row[k] for k in ("episode", "differs")} for row in diverged][:20],
            "world_calls": sum(row["world_calls"] for row in rows), "orders": sum(row["orders"] for row in rows),
            "model_requests": sum(row["requests"] for row in rows),
            "verdicts": dict(sorted(collections.Counter(row["verdict"] for row in rows).items())),
            "byte_deltas_source_minus_artifact": dict(sorted(sum((row["size_deltas"] for row in rows),
                                                                 collections.Counter()).items())),
        }
        out["ok"] = out["ok"] and not diverged and bool(rows)
        say(f"{slot} {name}: {len(rows) - len(diverged)}/{len(rows)} identical")

    def row(name, source_trace, artifact_trace):
        return {"episode": name, "differs": _compare(source_trace, artifact_trace),
                "size_deltas": _size_deltas(source_trace, artifact_trace),
                "world_calls": len(json.loads(artifact_trace["world_calls"])),
                "orders": len(json.loads(artifact_trace["orders"])), "requests": len(artifact_trace["requests"]),
                "verdict": artifact_trace["verdict"]}

    tasks = tasks or (list(L.GOAL_SPECS)[:goals] if goals else list(L.GOAL_SPECS))
    rows = []
    for task in tasks:
        source_trace = _honest_run(slot, source_path, task, identity)
        artifact_trace = _honest_run(slot, artifact_path, task, None)
        rows.append(row(task, source_trace, artifact_trace))
    record("honest_public_goals", rows)

    episodes = R.load_episodes(slots=[slot]) if replays != 0 else {}
    keys = list(episodes)[:replays] if replays else list(episodes)
    rows = []
    for key in keys:
        rows.append(row(key, _replay_run(source_path, episodes[key], identity), _replay_run(artifact_path, episodes[key], None)))
    if rows:
        record("r19_recorded_replays", rows)
    else:
        out["sets"]["r19_recorded_replays"] = {"episodes": 0, "note": f"no recorded episode for {slot}"}

    if mixed and slot in M.ENGINE_SLOTS:
        table = M.ENGINE_SLOTS[slot].responders
        rows = []
        for entry in M.MANIFEST[:mixed_limit] if mixed_limit else M.MANIFEST:
            traces = []
            for path, ident in ((source_path, identity), (artifact_path, None)):
                world = M.make_world(entry)
                run = H.run_engine(L.load_engine(slot, path=path), world, table[M.family(world)](world))
                traces.append(_trace(world, run.proxy.requests, run.events, run.error, run.hung, M.judge(world), ident))
            rows.append(row(f"{entry['index']}:{entry['task']}:{entry['variant']}", *traces))
        record("mixed_worlds", rows)
    out["seconds"] = round(time.monotonic() - started, 1)
    out["harness"] = {name: sha256((ROOT / name).read_bytes()) for name in (
        "tests/r16_live_worlds.py", "tests/r16_mixed_live_responders.py", "tests/r17_live_worlds.py",
        "tests/r17_mixed_live_responders.py", "tests/r19_x2_responders.py", "tests/r19_mixed_worlds.py",
        "tests/r19_real_replay.py")}
    return out


# --------------------------------------------------------------------------- build

def source_identity(source: str) -> dict:
    tree = ast.parse(source)
    found = {}
    for statement in tree.body:
        label = label_target(statement)
        if label and label[0] in IDENTITY_NAMES:
            found[label[0]] = label[1].value
    return found


def git_state(relative: str) -> dict:
    def run(*args):
        result = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=False)
        return result.stdout.strip() if result.returncode == 0 else None
    head = run("rev-parse", "HEAD")
    status = run("status", "--porcelain", "--", relative)
    last = run("log", "-1", "--format=%H", "--", relative)
    return {"head": head, "last_commit": last, "clean": status == ""}


def build(slot: str, identity: IdentityList | None = None, *, source_path: Path | None = None) -> dict:
    """Build the artifact of ``slot`` in memory and run the static gates (no file is written)."""
    identity = identity or IdentityList()
    row = SLOTS[slot]
    source_path = source_path or ROOT / row["source"]
    raw = source_path.read_bytes()
    source = raw.decode("utf-8", errors="strict")
    artifact, plan, counts = transform(source, identity)
    payload = artifact.encode("utf-8")
    gates = static_gates(source, payload, plan, identity)
    return {"slot": slot, "source_path": source_path, "source_bytes": raw, "artifact": payload, "plan": plan,
            "counts": counts, "gates": gates, "identity": identity, "ok": all(g.get("ok") for g in gates.values()),
            "mentions": text_mentions(artifact, identity)}


def neutralised_rows(plan: Plan) -> list[dict]:
    rows = []
    for node_span, (old, new, how) in sorted(plan.values.items()):
        if how == "whole":
            rows.append({"line": node_span[0], "kind": how, "old": old, "new": new})
        else:
            before, after = collections.Counter(re.findall(r"\w+", old)), collections.Counter(re.findall(r"\w+", new))
            rows.append({"line": node_span[0], "kind": how, "string_chars": len(old),
                         "replaced": dict(before - after), "with": dict(after - before)})
    return rows


def record_for(result: dict, behaviour_result: dict | None) -> dict:
    slot = result["slot"]
    source_rel = str(result["source_path"].relative_to(ROOT)) if result["source_path"].is_relative_to(ROOT) else str(result["source_path"])
    artifact_rel = SLOTS[slot]["artifact"]
    identity = result["identity"]
    ids = source_identity(result["source_bytes"].decode())
    gates = dict(result["gates"])
    if behaviour_result is not None:
        gates["behaviour"] = behaviour_result
    ok = all(g.get("ok") for g in gates.values())
    return {
        "schema": 1,
        "slot": slot,
        "built_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "source": {"path": source_rel, "bytes": len(result["source_bytes"]), "sha256": sha256(result["source_bytes"]),
                   "git": git_state(source_rel)},
        "artifact": {"path": artifact_rel, "bytes": len(result["artifact"]), "sha256": sha256(result["artifact"])},
        "identity": {"family": ids.get("BUILD_FAMILY"), "implementation_id": ids.get("IMPLEMENTATION_ID"),
                     "read_from": "the source's BUILD_FAMILY and IMPLEMENTATION_ID; the artifact carries neither value"},
        "identity_list": {"path": str(identity.path.relative_to(ROOT)), "version": identity.version,
                          "sha256": identity.sha256, "entries": len(identity.entries),
                          "patterns": len(identity.patterns),
                          "declared_collisions": sorted({c["value"] for c in identity.collisions.values()})},
        "builder": {"path": "release_x.py", "sha256": sha256(BUILDER_BYTES)},
        "removed": result["counts"],
        "neutralised": neutralised_rows(result["plan"]),
        "prompt_identity_findings": result["mentions"]["prompt_like"],
        "string_mentions_reported": result["mentions"]["other_strings"],
        "gates": gates,
        "behaviour_checked": behaviour_result is not None,
        "ok": ok and behaviour_result is not None,
        "registry_line": registry_line(slot, ids, source_rel, result, identity),
    }


def registry_line(slot, ids, source_rel, result, identity) -> dict:
    return {"slot": slot, "family": ids.get("BUILD_FAMILY"), "implementation_id": ids.get("IMPLEMENTATION_ID"),
            "source": {"path": source_rel, "sha256": sha256(result["source_bytes"])},
            "artifact": {"path": SLOTS[slot]["artifact"], "bytes": len(result["artifact"]),
                         "sha256": sha256(result["artifact"])},
            "release_record": str(Path(SLOTS[slot]["artifact"]).parent / "release.json"),
            "identity_list_version": identity.version, "builder": "release_x.py"}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("slot", choices=sorted(SLOTS))
    parser.add_argument("--no-behaviour", action="store_true", help="Static gates only; nothing is written.")
    parser.add_argument("--goals", type=int, help="Honest public goals to compare (default: all 30).")
    parser.add_argument("--replays", type=int, help="Recorded R19 episodes to compare (default: all of the slot).")
    parser.add_argument("--no-mixed", action="store_true", help="Skip the mixed-world set.")
    parser.add_argument("--verify", action="store_true", help="Rebuild in memory and compare with the written artifact.")
    parser.add_argument("--json", type=Path, help="Also write the record here.")
    args = parser.parse_args(argv)
    result = build(args.slot)
    artifact_path = ROOT / SLOTS[args.slot]["artifact"]
    if args.verify:
        written = artifact_path.read_bytes() if artifact_path.exists() else b""
        record_path = artifact_path.parent / "release.json"
        stored = json.loads(record_path.read_text()) if record_path.exists() else {}
        same = written == result["artifact"] and stored.get("artifact", {}).get("sha256") == sha256(written) \
            and stored.get("source", {}).get("sha256") == sha256(result["source_bytes"])
        print(json.dumps({"slot": args.slot, "artifact_matches_rebuild": written == result["artifact"],
                          "record_matches": same, "static_gates_ok": result["ok"]}))
        return 0 if same and result["ok"] else 1
    behaviour_result = None
    if result["ok"] and not args.no_behaviour:
        source_digest = sha256(result["source_bytes"])
        with tempfile.TemporaryDirectory(prefix="release-x-") as folder:
            staged = Path(folder) / "agent.py"
            staged.write_bytes(result["artifact"])
            behaviour_result = behaviour(args.slot, result["source_path"], staged, result["identity"],
                                         goals=args.goals, replays=args.replays, mixed=not args.no_mixed,
                                         log=lambda text: print(text, file=sys.stderr, flush=True))
        if sha256(result["source_path"].read_bytes()) != source_digest:
            behaviour_result = {"ok": False, "error": "the source changed during the behaviour check"}
        behaviour_result["scope"] = {"goals": args.goals or "all", "replays": args.replays or "all",
                                     "mixed": not args.no_mixed}
    record = record_for(result, behaviour_result)
    encoded = json.dumps(record, indent=1, ensure_ascii=False) + "\n"
    if args.json:
        args.json.write_text(encoded)
    complete = args.goals is None and args.replays is None and not args.no_mixed
    if record["ok"] and complete:
        artifact_path.parent.mkdir(parents=True, exist_ok=True)
        artifact_path.write_bytes(result["artifact"])
        (artifact_path.parent / "release.json").write_text(encoded)
    summary = {"slot": args.slot, "ok": record["ok"], "written": bool(record["ok"] and complete),
               "artifact": record["artifact"], "removed": {k: record["removed"][k] for k in (
                   "comments", "docstrings", "bare_string_statements", "pass_inserted", "labels_removed", "values_neutralised")},
               "gates": {name: gate.get("ok") for name, gate in record["gates"].items()}}
    print(json.dumps(summary, indent=1))
    return 0 if record["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
