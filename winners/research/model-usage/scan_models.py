"""Inventory literal model references without importing archived miners.

References include unused defaults and pricing tables; they are not measured
model selections. Selected call paths require the separate manual audits.
"""
from __future__ import annotations

import ast
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re


WINNERS = Path(__file__).resolve().parents[2]
DESTINATION = Path(__file__).resolve().parent
MODEL = re.compile(r"^(?:[A-Za-z0-9._-]+/)?(?:claude|gpt|gemini|gemma|deepseek|qwen|llama|kimi|mistral|glm|grok)[A-Za-z0-9._:-]*[-_][A-Za-z0-9._:-]+$", re.I)
CONTROLS = {"thinking", "reasoning", "reasoning_effort", "include_reasoning", "enable_thinking", "budget_tokens"}


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def sources():
    manifest_path = WINNERS / "manifest.json"
    raw_path = WINNERS / "research/raw-leader-source-manifest.json"
    manifest = json.loads(manifest_path.read_text())
    raw = json.loads(raw_path.read_text())
    records = {}
    for row in manifest["agents"]:
        version = row["agent_version_id"]
        records[version] = {
            "agent_version_id": version, "agent_id": row.get("agent_id"),
            "name": row.get("agent_name"), "version_number": row.get("version_number"),
            "submitted_at": row.get("submitted_at"), "released_at": row.get("released_at"),
            "source_path": "agents/" + version + "/agent.py", "sha256": row["sha256"],
            "scope": ["original_winner_or_top_archive"],
        }
    unavailable = []
    for row in raw["records"]:
        identity = row.get("identity") or {}
        version = row["agent_version_id"]
        if not row.get("source_path"):
            unavailable.append({"agent_version_id": version, "name": identity.get("agent_name"), "status": row.get("status")})
            continue
        if version in records:
            assert records[version]["sha256"] == row["sha256"]
            records[version]["scope"].append("raw_score_leader")
        else:
            records[version] = {
                "agent_version_id": version, "agent_id": identity.get("agent_id"),
                "name": identity.get("agent_name"), "version_number": identity.get("version_number"),
                "submitted_at": identity.get("submitted_at"), "released_at": identity.get("released_at"),
                "source_path": row["source_path"], "sha256": row["sha256"],
                "scope": ["additional_raw_score_leader"],
            }
    return records, unavailable, {str(p.relative_to(WINNERS)): sha(p.read_bytes()) for p in (manifest_path, raw_path)}


class Inventory(ast.NodeVisitor):
    def __init__(self):
        self.context = []
        self.references = []
        self.controls = []

    def visit_ClassDef(self, node):
        self.context.append(node.name)
        self.generic_visit(node)
        self.context.pop()

    def visit_FunctionDef(self, node):
        self.context.append(node.name)
        self.generic_visit(node)
        self.context.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Constant(self, node):
        if isinstance(node.value, str) and MODEL.fullmatch(node.value):
            self.references.append({"model": node.value, "line": node.lineno, "context": ".".join(self.context) or "module"})

    def control(self, key, value, line):
        if isinstance(key, ast.Constant) and key.value in CONTROLS:
            self.controls.append({"key": key.value, "value_expression": ast.unparse(value)[:300], "line": line, "context": ".".join(self.context) or "module"})

    def visit_Dict(self, node):
        for key, value in zip(node.keys, node.values):
            self.control(key, value, node.lineno)
        self.generic_visit(node)

    def visit_Assign(self, node):
        for target in node.targets:
            if isinstance(target, ast.Subscript):
                self.control(target.slice, node.value, node.lineno)
        self.generic_visit(node)

    def visit_Call(self, node):
        for keyword in node.keywords:
            if keyword.arg in CONTROLS:
                self.controls.append({"key": keyword.arg, "value_expression": ast.unparse(keyword.value)[:300], "line": node.lineno, "context": ".".join(self.context) or "module"})
        self.generic_visit(node)


def main():
    records, unavailable, inputs = sources()
    output = []
    frequency = Counter()
    failures = []
    for version, record in sorted(records.items()):
        path = WINNERS / record["source_path"]
        payload = path.read_bytes()
        assert sha(payload) == record["sha256"], path
        try:
            tree = ast.parse(payload.decode("utf-8"))
        except (UnicodeDecodeError, SyntaxError) as error:
            failures.append({"agent_version_id": version, "error": type(error).__name__})
            continue
        inventory = Inventory()
        inventory.visit(tree)
        models = sorted({row["model"] for row in inventory.references})
        frequency.update(models)
        output.append({**record, "bytes": len(payload), "literal_models": models,
                       "references": inventory.references, "control_syntax": inventory.controls})
    report = {
        "as_of": "2026-12-03 archive snapshot",
        "scanned_at_utc": datetime.now(timezone.utc).isoformat(),
        "method": "Static AST parsing of source bytes verified against preserved manifests. No miner imported or executed; no network or inference.",
        "limitations": [
            "Counts are source versions containing a literal reference, not distinct miners, request shares, or executed default models.",
            "Literals can belong to unused code, cost tables, old overrides or fallbacks. Dynamic expressions and unfamiliar model families may be missed.",
            "Control syntax alone does not establish that it reaches a provider or is supported. Missing controls do not establish non-thinking defaults.",
            "Environment/proxy routing and runtime choices are not observed. Source model IDs do not establish current service availability.",
        ],
        "input_sha256": inputs, "available_source_versions": len(records),
        "parsed_source_versions": len(output), "parse_failures": failures,
        "source_versions_with_model_literals": sum(bool(row["literal_models"]) for row in output),
        "literal_reference_versions_by_model": dict(frequency.most_common()),
        "unavailable_raw_leaders": unavailable, "records": output,
    }
    destination = DESTINATION / "literal-model-inventory.json"
    destination.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({key: report[key] for key in ("available_source_versions", "parsed_source_versions", "parse_failures", "source_versions_with_model_literals", "literal_reference_versions_by_model")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
