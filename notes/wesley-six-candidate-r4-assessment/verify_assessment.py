"""Authenticate the review targets and verify this assessment's preservation scope.

Read-only for all pre-assessment files. Writes only three deterministic reports
beside this script. Archived agents are hashed, never imported or executed.
"""
import hashlib
import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
START = "015ea690c2494c3b9d8c5ff5d3f114da87acac7a"
DELIVERY = "06c146177413ffe5f3b4d3c10140c91346818292"
PUBLIC = "cded183d1f67b74677a2e5600734a5b1064f9e90"


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", *args], cwd=cwd)


def digest(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def record(path):
    p = ROOT / path
    assert p.is_file() and not p.is_symlink(), path
    return {"path": path, **digest(p.read_bytes())}


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


before = json.loads((OUT / "before.json").read_text())
assert before["starting_commit"] == START
assert before["starting_tree"] == git("rev-parse", START + "^{tree}").decode().strip()
tree = {}
for row in git("ls-tree", "-rz", "--full-tree", START).split(b"\0"):
    if row:
        head, name = row.split(b"\t", 1)
        mode, kind, oid = head.decode().split()
        assert kind == "blob" and mode in ("100644", "100755"), name
        tree[name.decode()] = oid
assert set(tree) == {r["path"] for r in before["original_files"]}
assert len(tree) == before["original_file_count"] == 4136

# Authenticate snapshot metadata against the immutable Git tree and blob bytes,
# rather than treating an editable list of expected hashes as its own witness.
process = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT,
                           stdin=subprocess.PIPE, stdout=subprocess.PIPE)
cache = {}
for oid in sorted(set(tree.values())):
    process.stdin.write((oid + "\n").encode())
    process.stdin.flush()
    got, kind, size = process.stdout.readline().decode().split()
    assert got == oid and kind == "blob"
    data = process.stdout.read(int(size))
    assert len(data) == int(size) and process.stdout.read(1) == b"\n"
    assert hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == oid
    cache[oid] = digest(data)
process.stdin.close()
assert process.wait() == 0
assert len(cache) == before["authenticated_git_blob_count"] == 3616
for row in before["original_files"]:
    path = row["path"]
    assert row["git_blob_sha1"] == tree[path], path
    assert {k: row[k] for k in ("bytes", "sha256")} == cache[tree[path]], path
    assert record(path) == {k: row[k] for k in ("path", "bytes", "sha256")}, path

inventory_blob = git("show", START + ":miners/six-candidates.json")
inventory = json.loads(inventory_blob)
assert before["candidate_inventory"] == inventory
assert (ROOT / "miners/six-candidates.json").read_bytes() == inventory_blob
changed = git("diff-tree", "--no-commit-id", "--name-only", "-r", "-z", START).split(b"\0")
changed = {p.decode() for p in changed if p}
review = before["review_payload_files"]
assert len(review) == 170 and {r["path"] for r in review} == changed
original = {r["path"]: r for r in before["original_files"]}
for row in review:
    assert row == original[row["path"]], row["path"]

assert git("branch", "--show-current").decode().strip() == "master"
public_root = ROOT.parents[1] / "public/oro"
assert git("rev-parse", "HEAD", cwd=public_root).decode().strip() == PUBLIC
assert not git("status", "--porcelain", cwd=public_root)
git("merge-base", "--is-ancestor", DELIVERY, START)

prior_path = "notes/six-candidate-r3-remediation/manifest.json"
prior = json.loads((ROOT / prior_path).read_text())
for row in prior["files"]:
    assert record(row["path"]) == row, row["path"]
suite_path = "notes/six-candidate-r3-remediation/full-suite.xml"
suite = ET.parse(ROOT / suite_path).getroot()
attrs = suite.find("testsuite").attrib
assert {k: int(attrs[k]) for k in ("tests", "failures", "errors", "skipped")} == {
    "tests": 3786, "failures": 0, "errors": 0, "skipped": 0}

labels = ("S0", "S1", "M0", "M1", "X0", "X1")
candidates = []
for label, row in zip(labels, inventory["candidates"]):
    source = record(row["source"]["path"])
    artifact = record(row["artifact"])
    assert source == row["source"], label
    assert {k: source[k] for k in ("bytes", "sha256")} == {
        k: artifact[k] for k in ("bytes", "sha256")}, label
    assert source["bytes"] < 900000
    base = row["development_baseline"]
    baseline = record(base["artifact"])
    assert all(baseline[k] == base[k] for k in ("bytes", "sha256"))
    candidates.append({"label": label, "family": row["family"], "slot": row["slot"],
                       "implementation_id": row["implementation_id"], "source": source,
                       "artifact": artifact, "development_baseline": base})

replays = []
for name, script in (("structure", "fast.py"), ("prompts", "prompts.py"),
                     ("winners", "winners_alt.py")):
    actual = f"notes/wesley-six-candidate-r4-assessment/independence/{name}.out"
    published = f"notes/review-evidence/wesley-probes/round10-06c1461/independence/{name}.out"
    assert (ROOT / actual).read_bytes() == (ROOT / published).read_bytes(), name
    assert not (OUT / "independence" / (name + ".err")).read_bytes(), name
    replays.append({"script": record("notes/review-evidence/wesley-probes/round7-5447b8e/independence/" + script),
                    "actual": record(actual), "published": record(published), "byte_identical": True})
save("independence/replay.json", {"replays": replays,
    "archive_scope": "AST parsing only; no archived agent was imported or executed.",
    "interpretation": "Local descriptive metrics, not a server threshold or acceptance decision."})

save("targets.json", {
    "review_commit": START, "previous_delivery_commit": DELIVERY,
    "committed_build_inputs": inventory["source_commit"], "candidate_count": 6,
    "inventory": record("miners/six-candidates.json"), "candidates": candidates,
    "historical_artifact_suite": {"manifest": record(prior_path),
        "authenticated_manifest_files": len(prior["files"]), "xml": record(suite_path),
        "stdout": record("notes/six-candidate-r3-remediation/full-suite.out"),
        "tests": 3786, "failures": 0, "errors": 0, "skipped": 0,
        "rerun_for_this_assessment": False,
        "meaning": "Unchanged historical regression evidence; does not disprove new held-out failures."},
    "public_reference": {"commit": PUBLIC, "clean": True}})
save("preservation.json", {
    "starting_commit": START, "starting_tree": before["starting_tree"],
    "authenticated_original_files": len(tree), "authenticated_git_blobs": len(cache),
    "unchanged_original_files": len(tree), "changed_original_files": 0,
    "unchanged_review_payload_files": len(review),
    "candidate_inventory_authenticated_from_original_git_blob": True,
    "all_six_source_artifact_pairs_unchanged": True,
    "development_baselines_and_original_controls_unchanged": True,
    "prior_delivery_manifest_files_verified": len(prior["files"]),
    "public_reference": {"commit": PUBLIC, "clean": True},
    "scope": "All pre-assessment tracked files, not only a selected preservation allowlist."})
print(json.dumps({"valid": True, "unchanged_original_files": len(tree),
                  "unchanged_review_payload_files": len(review), "candidates": len(candidates)}))
