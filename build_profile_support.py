"""Prepare generic observation/schema helpers; exclude the earlier fixed domains."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FUNCTIONS = {"_words", "_key", "_first", "_decode", "_attributes", "_products", "_search_metadata", "_json_equal", "_schema_errors"}
CLASSES = {"Product", "SearchObservation", "StoreProfile", "ToolCatalog"}
CONSTANTS = {"_ID_KEYS", "_TITLE_KEYS", "_CATEGORY_KEYS", "_ATTRIBUTE_KEYS", "_DESCRIPTION_KEYS", "_PAGING_KEYS"}
HEADER = '''"""Generic live-observation helpers. No fixed product, attribute or unit tables."""
from __future__ import annotations
import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

def _domain(product):
    # Labels are inferred from this episode's opened records by its planner.
    return getattr(product, "profile_label", "unknown"), getattr(product, "profile_confidence", 0.0)
'''


def main():
    tree = ast.parse((ROOT / "agent.py").read_text())
    selected = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in FUNCTIONS or isinstance(node, ast.ClassDef) and node.name in CLASSES:
            if isinstance(node, ast.FunctionDef) and node.name == "_key":
                node = ast.parse('def _key(value: Any) -> str:\n    return " ".join(_words(value))').body[0]
            selected.append(node)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(target, ast.Name) and target.id in CONSTANTS for target in targets):
                selected.append(node)
    destination = ROOT / "profile_support.py"
    generated = HEADER + "\n" + ast.unparse(ast.Module(body=selected, type_ignores=[])) + "\n"
    if destination.exists() and destination.read_text() != generated:
        raise SystemExit("profile_support.py is maintained source; legacy extraction would overwrite updates. Build current miners with prepare_miners.py.")
    destination.write_text(generated)


if __name__ == "__main__":
    main()
