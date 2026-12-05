"""Read-only exact-text provenance check; does not execute reviewed agents."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
FROZEN = "947c82fb8e34a83604896250315e1b92b8f0ad0f"
CORPUS = ROOT / "notes/review-evidence/wesley-probes/round12-6a2e845/heldout12.py"


def normalized(text):
    return re.sub(r"\s+", " ", text).strip().casefold()


def main():
    definitions = {}
    for node in ast.parse(CORPUS.read_bytes()).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            definitions[node.targets[0].id] = ast.literal_eval(node.value)
    phrases = {}
    for name in ("APPROVE", "CONDITION", "REJECT"):
        for text, _ in definitions[name]:
            phrases.setdefault(text, []).append(name)
    for name in ("INCLUSIVE", "STRICT", "HIDDEN_LED", "NO_PREF"):
        for text in definitions[name]:
            phrases.setdefault(text, []).append(name)
    for texts in definitions["FACT"].values():
        for text in texts:
            phrases.setdefault(text, []).append("FACT")
    for text, _ in definitions["REFUSAL_NEED"]:
        phrases.setdefault(text, []).append("REFUSAL_NEED")
    for text in definitions["SINGLE_STYLE"].values():
        phrases.setdefault(text, []).append("SINGLE_STYLE")

    raw_tree = subprocess.check_output(["git", "ls-tree", "-r", "-z", FROZEN], cwd=ROOT)
    selected = []
    for entry in raw_tree.split(b"\0"):
        if not entry:
            continue
        meta, name = entry.split(b"\t", 1)
        path = name.decode()
        if not path.endswith(".py"):
            continue
        if path.startswith("tests/") or re.match(
            r"notes/review-evidence/wesley-probes/round(?:7|8|9|10|11)-", path
        ):
            selected.append((path, meta.decode().split()[-1]))
    batch = subprocess.check_output(
        ["git", "cat-file", "--batch"], cwd=ROOT,
        input="".join(oid + "\n" for _, oid in selected).encode(),
    )
    offset = 0
    contents = []
    for path, oid in selected:
        end = batch.index(b"\n", offset)
        got_oid, kind, size = batch[offset:end].decode().split()
        assert got_oid == oid and kind == "blob"
        start = end + 1
        payload = batch[start:start + int(size)]
        offset = start + int(size) + 1
        # Literal values also cover quote/newline escaping in Python source.
        strings = []
        try:
            strings.extend(node.value for node in ast.walk(ast.parse(payload))
                           if isinstance(node, ast.Constant) and isinstance(node.value, str))
        except SyntaxError:
            pass
        contents.append((path, normalized(payload.decode()),
                         [normalized(value) for value in strings]))
    rows = [
        {"text": text, "groups": groups,
         "exact_literal_matches": [path for path, _, values in contents
                                   if normalized(text) in values],
         "substring_matches": [path for path, raw, values in contents
                               if normalized(text) in raw or
                               any(normalized(text) in value for value in values)]}
        for text, groups in phrases.items()
    ]
    result = {
        "frozen_source_checkpoint": FROZEN,
        "corpus": {"path": str(CORPUS.relative_to(ROOT)),
                   "sha256": hashlib.sha256(CORPUS.read_bytes()).hexdigest()},
        "frozen_python_files_scanned": len(selected),
        "unique_full_texts_checked": len(rows),
        "exact_literal_matches": [row for row in rows if row["exact_literal_matches"]],
        "substring_matches": [row for row in rows if row["substring_matches"]],
        "rows": rows,
        "scope": "Case/whitespace-normalized exact literal and substring checks over frozen tests and round-7/8/9/10/11 Python probes. A substring in a longer reply does not establish a repeated complete utterance. Does not prove human creation time, external exposure, independent authorship, representativeness, or performance on a future unseen corpus.",
    }
    (OUT / "corpus-provenance.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: result[key] for key in (
        "frozen_python_files_scanned", "unique_full_texts_checked", "exact_literal_matches", "substring_matches"
    )}))


if __name__ == "__main__":
    main()
