"""Authenticate reviewed inputs and independently audit the corpus scan scope."""
from __future__ import annotations

import ast
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
START = "6a94e86313a8a549b38fc6ecfea7e68468cef337"
DELIVERY = "ec62c340547b7733183977e1ddb77e14e2f139dd"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def tree(commit):
    result = {}
    for row in subprocess.check_output(["git", "ls-tree", "-rz", commit], cwd=ROOT).split(b"\0"):
        if row:
            meta, name = row.split(b"\t", 1)
            _, kind, oid = meta.split()
            assert kind == b"blob"
            result[name.decode()] = oid.decode()
    return result


def corpus_texts():
    path = ROOT / "notes/review-evidence/wesley-probes/round13-ec62c34/heldout13.py"
    values = {node.targets[0].id: ast.literal_eval(node.value)
              for node in ast.parse(path.read_text()).body if isinstance(node, ast.Assign)}
    texts = [text for name in ("APPROVE", "CONDITION", "REJECT", "REFUSAL_NEED")
             for text, _ in values[name]]
    texts += [text for name in ("INCLUSIVE", "STRICT", "HIDDEN_LED", "NO_PREF") for text in values[name]]
    texts += [text for group in values["FACT"].values() for text in group]
    texts += list(values["SINGLE_STYLE"].values())
    assert len(texts) == 64
    return texts


def main():
    assert subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip() == START
    assert not (OUT / "before.json").exists() and not (OUT / "corpus-provenance.json").exists()
    current, delivery = tree(START), tree(DELIVERY)
    paths_by_oid = defaultdict(list)
    for name, oid in delivery.items():
        paths_by_oid[oid].append(name)
    texts = corpus_texts()
    repeats = defaultdict(list)
    authenticated = {}
    process = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT,
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for oid in sorted(set(current.values()) | set(delivery.values())):
            process.stdin.write((oid + "\n").encode())
            process.stdin.flush()
            actual_oid, kind, size = process.stdout.readline().split()
            assert actual_oid.decode() == oid and kind == b"blob"
            payload = process.stdout.read(int(size))
            assert len(payload) == int(size) and process.stdout.read(1) == b"\n"
            authenticated[oid] = {"bytes": len(payload), "sha256": sha(payload)}
            if oid in paths_by_oid:
                try:
                    lower = payload.decode("utf8").casefold()
                except UnicodeDecodeError:
                    continue
                for text in set(texts):
                    if text.casefold() in lower:
                        repeats[text].extend(paths_by_oid[oid])
    finally:
        process.stdin.close()
        process.stdout.close()
        assert process.wait() == 0
    original = []
    for name, oid in sorted(current.items()):
        expected = authenticated[oid]
        raw = (ROOT / name).read_bytes()
        assert len(raw) == expected["bytes"] and sha(raw) == expected["sha256"], name
        original.append({"path": name, "git_blob_sha1": oid, **expected})
    inventory = json.loads((ROOT / "miners/six-candidates.json").read_bytes())
    reviewed = []
    for candidate in inventory["candidates"]:
        artifact = (ROOT / candidate["artifact"]).read_bytes()
        source = (ROOT / candidate["source"]["path"]).read_bytes()
        assert artifact == source
        old = subprocess.check_output(["git", "show", DELIVERY + ":" + candidate["artifact"]], cwd=ROOT)
        assert artifact == old and sha(artifact) == candidate["preflight"]["sha256"]
        reviewed.append({"artifact": candidate["artifact"], "source": candidate["source"]["path"],
                         "bytes": len(artifact), "sha256": sha(artifact),
                         "implementation_id": candidate["implementation_id"]})
    before = {"starting_commit": START, "reviewed_delivery": DELIVERY,
              "starting_tree": subprocess.check_output(["git", "rev-parse", START + "^{tree}"], cwd=ROOT, text=True).strip(),
              "original_file_count": len(original),
              "authenticated_starting_git_blobs": len(set(current.values())),
              "original_files": original, "candidates": reviewed}
    (OUT / "before.json").write_text(json.dumps(before, indent=2) + "\n")
    prefixes = ("tests/", "notes/", "implementations/")
    scoped = {name for name in delivery if name.startswith(prefixes)}
    report = {"reviewed_delivery": DELIVERY, "total_tracked_files": len(delivery),
              "scan_scope": list(prefixes), "scoped_tracked_files": len(scoped),
              "corpus_entries": len(texts), "distinct_full_texts": len(set(texts)),
              "scoped_case_insensitive_substring_repeats": {text: sorted(name for name in names if name in scoped)
                 for text, names in sorted(repeats.items()) if any(name in scoped for name in names)},
              "all_tracked_case_insensitive_substring_repeats": {text: sorted(names) for text, names in sorted(repeats.items())},
              "qualification": "Lexical full-text nonoverlap does not prove semantic novelty, random sampling, live model accuracy, or universal generalization. Published round13 is now development evidence. No future corpus inspected."}
    (OUT / "corpus-provenance.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"original_files": len(original), "reviewed_candidates": len(reviewed),
                      "scoped_files": len(scoped), "corpus_entries": len(texts),
                      "distinct_texts": len(set(texts)), "scoped_repeats": len(report["scoped_case_insensitive_substring_repeats"])}))


if __name__ == "__main__":
    main()
