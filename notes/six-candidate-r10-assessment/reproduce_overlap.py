"""Read the published literal corpus and scan exact delivery Git objects as data."""
from __future__ import annotations

import ast
import json
from pathlib import Path
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
CORPUS = ROOT / "notes/review-evidence/wesley-probes/round16-9130718/heldout16.py"
constants = {}
for node in ast.parse(CORPUS.read_text()).body:
    if isinstance(node, ast.Assign):
        assert len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
        constants[node.targets[0].id] = ast.literal_eval(node.value)
texts = [text for text, _ in constants["APPROVE"] + constants["CONDITION"] + constants["REJECT"]]
texts += constants["INCLUSIVE"] + constants["STRICT"]
texts += [text for values in constants["FACT"].values() for text in values]
texts += [text for text, _ in constants["REFUSAL_NEED"]]
texts += constants["HIDDEN_LED"] + constants["NO_PREF"] + list(constants["SINGLE_STYLE"].values())
unique = sorted(set(texts))
commit = subprocess.check_output(["git", "rev-parse", "9130718"], cwd=ROOT, text=True).strip()
process = subprocess.Popen(["git", "archive", "--format=tar", commit], cwd=ROOT, stdout=subprocess.PIPE)
hits, count = [], 0
with tarfile.open(fileobj=process.stdout, mode="r|") as archive:
    for member in archive:
        if not member.isfile():
            continue
        content = archive.extractfile(member).read().decode("utf-8", errors="ignore").casefold()
        count += 1
        hits += [{"text": text, "path": member.name} for text in unique if text.casefold() in content]
assert process.wait() == 0
record = {"delivery_commit": commit, "files_read": count, "entries": len(texts),
          "unique_full_texts": len(unique), "full_text_substring_hits": hits,
          "scope": "Exact case-insensitive full-text substring check; does not establish semantic novelty, authoring time, representativeness or future generalization."}
with (HERE / "overlap.json").open("x") as handle:
    json.dump(record, handle, indent=2)
    handle.write("\n")
print(json.dumps({key: value for key, value in record.items() if key != "full_text_substring_hits"} | {"hit_count": len(hits)}))
