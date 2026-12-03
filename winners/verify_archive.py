#!/usr/bin/env python3
"""Check archive completeness, checksums, analysis evidence and local links.

This never imports or executes downloaded winner code.
"""
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent


def main():
    manifest = json.loads((ROOT / "manifest.json").read_text())
    races = manifest["races"]
    assert len({r["race_id"] for r in races}) == len(races), "duplicate race IDs"
    assert len({(r["suite_id"], r["race_number"]) for r in races}) == len(races), "duplicate suite/race pairs"
    expected = {r["winner_agent_version_id"] for r in races if r["winner_agent_version_id"]}
    expected.update(e["agent_version_id"] for e in manifest["top_history"])
    records = {a["agent_version_id"]: a for a in manifest["agents"]}
    assert expected == set(records), "missing or unexpected winner versions"
    assert len(records) == len(manifest["agents"]), "duplicate version records"
    assert len(list((ROOT / "agents").glob("*/agent.py"))) == len(records), "source count differs"
    findings = manual = 0
    for version, record in records.items():
        folder = ROOT / "agents" / version
        source = (folder / "agent.py").read_bytes()
        metadata = json.loads((folder / "metadata.json").read_text())
        assert record["download_status"] == metadata["download_status"] == "downloaded", version
        assert hashlib.sha256(source).hexdigest() == record["sha256"] == metadata["sha256"], version
        assert len(source) == record["bytes"] == metadata["bytes"], version
        review = json.loads((folder / "analysis.json").read_text())
        assert review["sha256"] == record["sha256"], version
        assert (folder / "analysis.md").is_file(), version
        manual_path = folder / "manual-findings.json"
        if manual_path.exists():
            supplement = json.loads(manual_path.read_text())
            assert supplement["source_sha256"] == record["sha256"], version
            assert review["manual_finding_count"] == len(supplement["findings"]), version
        lines = source.decode().splitlines()
        for finding in review["findings"]:
            assert finding["title"] and finding["risk"] and finding["improvement"], version
            assert finding["evidence"], version
            for evidence in finding["evidence"]:
                assert 1 <= evidence["line"] <= len(lines), (version, evidence)
            findings += 1
            manual += finding.get("review_kind") == "manual_static_review"
    csv_rows = list(csv.DictReader((ROOT / "competitions.csv").open()))
    assert len(csv_rows) == len(races)
    assert {r["race_id"] for r in csv_rows} == {r["race_id"] for r in races}
    assert len(list((ROOT / "competitions").glob("*.md"))) == len(races)
    for race in races:
        path = ROOT / "competitions" / f"suite-{race['suite_id']:03d}-race-{race['race_number']:03d}.md"
        assert race["race_id"] in path.read_text(), path
        if race["status"] == "CANCELLED":
            assert race["winner_agent_version_id"] is None, race
    leaders = list(csv.DictReader((ROOT / "leadership.csv").open()))
    assert len(leaders) == len(manifest["top_history"])
    # Check documentation authored here, excluding untrusted downloaded source.
    docs = [ROOT / "README.md", ROOT / "COMPETITIONS.md", ROOT / "WINNERS.md", ROOT / "RAW_LEADERS.md", ROOT.parent / "README.md", ROOT.parent / "AGENTS.md", *(ROOT.parent / "notes").glob("*.md"), *(ROOT / "notes").glob("*.md"), *(ROOT / "competitions").glob("*.md"), *(ROOT / "agents").glob("*/analysis.md"), *(ROOT / "research/raw-leaders").glob("*/analysis.md"), *(ROOT.parent / "miners").glob("*/README.md")]
    checked_links = 0
    for path in docs:
        if not path.exists():
            continue
        for target in re.findall(r"\]\(([^\n)]+)\)", path.read_text()):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = unquote(target.split("#", 1)[0].strip("<>"))
            assert (path.parent / target).exists(), (str(path), target)
            checked_links += 1
    feedback_path = ROOT / "agents" / manifest["top_snapshot"]["top_agent_version_id"] / "feedback-summary.json"
    feedback_count = None
    if feedback_path.exists():
        feedback = json.loads(feedback_path.read_text())
        assert feedback["complete"] and feedback["episode_count"] == feedback["expected_episode_count"]
        assert len({r["episode_result_id"] for r in feedback["items"]}) == feedback["episode_count"]
        assert sum(feedback["verdict_counts"].values()) == feedback["episode_count"]
        assert sum(feedback["failure_categories"].values()) == feedback["verdict_counts"].get("failed", 0)
        feedback_count = feedback["episode_count"]
    result = {"versions": len(records), "downloaded_bytes": sum(a["bytes"] for a in records.values()), "race_records": len(races), "race_statuses": dict(Counter(r["status"] for r in races)), "top_events": len(leaders), "source_findings": findings, "manual_findings": manual, "local_links_checked": checked_links, "source_executed": False}
    result["released_feedback_episodes"] = feedback_count
    (ROOT / "verification.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
