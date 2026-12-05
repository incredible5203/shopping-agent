"""Check R14 full-text nonoverlap against the immutable reviewed delivery."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
COMMIT = "0e4b26de57be8548a31923ce86f174501ec97a97"
CORPUS = "notes/review-evidence/wesley-probes/round14-0e4b26d/heldout14.py"


def main():
    raw = (ROOT / CORPUS).read_bytes()
    literals = {}
    for node in ast.parse(raw).body:
        if isinstance(node, ast.Assign):
            assert len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
            literals[node.targets[0].id] = ast.literal_eval(node.value)
    texts = [text for text, _ in literals["APPROVE"] + literals["CONDITION"] + literals["REJECT"]]
    texts += literals["INCLUSIVE"] + literals["STRICT"]
    texts += [text for values in literals["FACT"].values() for text in values]
    texts += [text for text, _ in literals["REFUSAL_NEED"]]
    texts += literals["HIDDEN_LED"] + literals["NO_PREF"] + list(literals["SINGLE_STYLE"].values())
    unique = sorted(set(texts))
    entries = subprocess.check_output(["git", "ls-tree", "-rz", COMMIT], cwd=ROOT)
    objects = []
    for entry in entries.split(b"\0"):
        if entry:
            meta, name = entry.split(b"\t", 1)
            _, kind, oid = meta.split()
            assert kind == b"blob"
            objects.append((name.decode(), oid.decode()))
    cache, hits = {}, []
    process = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT,
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for path, oid in objects:
            if oid not in cache:
                process.stdin.write((oid + "\n").encode())
                process.stdin.flush()
                actual, kind, size = process.stdout.readline().split()
                assert actual.decode() == oid and kind == b"blob"
                value = process.stdout.read(int(size))
                assert len(value) == int(size) and process.stdout.read(1) == b"\n"
                cache[oid] = value.decode("utf-8", errors="ignore").casefold()
            for text in unique:
                if text.casefold() in cache[oid]:
                    hits.append({"text": text, "path": path})
    finally:
        process.stdin.close()
        process.stdout.close()
        assert process.wait() == 0
    result = {"reviewed_commit": COMMIT, "tracked_files_checked": len(objects),
              "unique_git_blobs_read": len(cache), "corpus_path": CORPUS,
              "corpus_sha256": hashlib.sha256(raw).hexdigest(),
              "corpus_entries": len(texts), "unique_full_texts": len(unique),
              "case_insensitive_full_text_hits": hits,
              "limits": "Substring nonoverlap only. Does not independently prove creation time, semantic novelty, random sampling, model accuracy or live generalization. This published corpus is now development evidence."}
    path = OUT / "lexical-scan.json"
    assert not path.exists()
    path.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: value for key, value in result.items() if key != "limits"}))


if __name__ == "__main__":
    main()
