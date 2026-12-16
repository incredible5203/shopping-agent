"""Supplement team_check.py on fork_3 v7 B with the recorded ridge submission metrics.

From private/oro, run python3 -I -B PATH/ridge_metrics_b.py [forks/fork_3/agent_v7.py]
and capture stdout as JSON. Does not stage, import any agent, write files, authenticate,
or contact a service. This local ledger snapshot does not establish a current inventory.
"""
import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path

SHA = "82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a"
BUILD = "99f901c7723dcd7f43a7be5c23a94f64cfd9dcce"
# notes/submissions/{primary-v19-4520891/ledger.json,r17-m0-hot2-2026-12-07/README.md,
#                    x0-v33-hot3-2026-12-09/ledger.json}. These hashes are for local copies.
KNOWN = {
    "submitted/hot1-S0v19 (free)": "05d0da80be7d67033d30c30a3202892c755c4b1fdcd7cf53f0aa818a7bcea3b5",
    "submitted/hot2-M0v19": "b84e1d7dc3e2613e4ce1ea392cf147c0aa4d0478d93f539e2178e80989419abc",
    "submitted/hot3-X0v19 (mind)": "d8087fdaff96f9fc23d2fde31adf13d05ca0db416edbb9fad4020d7383f3ccf7",
    "submitted/hot2-M0v21": "b5690509a773f8343c9b674c21a7a0ee5d81a9efaee50c0e7d11b03bd16e7907",
    "submitted/hot3-X0v33 (find_goods)": "92cf324104b0f1596b990071444f425b9553c1ce33c38d96564565586b305d07",
}


def tool(name, path):
    spec = importlib.util.spec_from_file_location(name, Path(path).resolve())
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?", default=Path("forks/fork_3/agent_v7.py"))
    args = parser.parse_args()
    data = args.candidate.read_bytes()
    if len(data) != 895199 or hashlib.sha256(data).hexdigest() != SHA:
        raise SystemExit("Expected the 895,199 byte v7 B artifact")
    tree = ast.parse(data.decode("utf-8", errors="strict"))
    tc = tool("team_check", "forks/fork_1/analysis/tools/team_check.py")
    ss = tool("source_similarity", "forks/fork_2/analysis/tools/source_similarity.py")
    if tc.git_bytes(BUILD, "forks/fork_3/agent.py") != data:
        raise SystemExit("Candidate differs from the original B commit")
    if len(tc.SUBMITTED) != len(KNOWN) or {s[0] for s in tc.SUBMITTED} != set(KNOWN):
        raise SystemExit("Reconcile changed submission inventory with the ledgers first")
    mine = tc.paragraphs(data)
    rows = []
    for label, commit, file in tc.SUBMITTED:
        other = tc.git_bytes(commit, file)
        if hashlib.sha256(other).hexdigest() != KNOWN[label]:
            raise SystemExit(f"Ledger hash mismatch for {label}")
        metrics = ss.compare(ast.parse(other.decode("utf-8", errors="strict")), tree)
        rows.append({
            "against": label, "commit": commit, "path": file, "sha256": KNOWN[label],
            "same_hotkey_history_only": label.startswith("submitted/hot1-"),
            "whole_file": metrics["whole_file"], "reachable_only": metrics["reachable_only"],
            "shared_long_prompt_paragraphs": len(mine & tc.paragraphs(other)),
        })
    print(json.dumps({
        "measurement": "source_similarity.compare (source = earlier submission, fork = candidate), team_check.paragraphs",
        "scope": "Only team_check.SUBMITTED. Provisional ridge/hot1. Own history excluded from cross-hotkey decisions. No live checks.",
        "candidate": str(args.candidate), "sha256": SHA, "bytes": len(data), "commit": BUILD,
        "rows": rows,
    }, indent=2))


if __name__ == "__main__":
    main()
