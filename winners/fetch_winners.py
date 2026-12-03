#!/usr/bin/env python3
"""Archive public ORO winners without importing or executing their source.

Run from any directory: python3 winners/fetch_winners.py
Existing snapshot files and successfully downloaded agents are reused. Pass
--refresh to take a new snapshot (use a new archive directory to retain dates).
Only public API routes and publicly released artifact URLs are requested.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = "https://api.oroagents.com"
ROOT = Path(__file__).resolve().parent


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


class PublicAPI:
    def __init__(self):
        self.last_request = 0.0

    def json(self, route, payload=None):
        # 75 requests/minute, below the documented 100/minute public limit.
        for attempt in range(4):
            time.sleep(max(0.0, .8 - (time.monotonic() - self.last_request)))
            self.last_request = time.monotonic()
            request = Request(
                BASE + route,
                data=json.dumps(payload).encode() if payload is not None else None,
                headers={"Content-Type": "application/json", "User-Agent": "ORO-private-winner-research/1"},
            )
            try:
                with urlopen(request, timeout=40) as response:
                    return json.load(response)
            except HTTPError as error:
                if error.code == 429 and attempt < 3:
                    time.sleep(min(60, max(1, int(error.headers.get("Retry-After", "15")))))
                    continue
                raise


def main():
    run_started = datetime.now(timezone.utc).isoformat()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    api = PublicAPI()
    raw = ROOT / "raw"

    def snapshot(name, route):
        path = raw / (name + ".json")
        if args.refresh or not path.exists():
            write_json(path, api.json(route))
        return json.loads(path.read_text())

    suites = snapshot("suites", "/v1/public/suites")
    top = snapshot("top", "/v1/public/top")
    top_history = snapshot("top-history", "/v1/public/top/history")
    snapshot("current-race", "/v1/public/races/current")
    first = snapshot("races-history", "/v1/public/races/history?limit=100")
    races = list(first["races"])
    for offset in range(100, first["total"], 100):
        page = snapshot(f"races-history-{offset}", f"/v1/public/races/history?limit=100&offset={offset}")
        races.extend(page["races"])
    if len(races) != first["total"] or len({r["race_id"] for r in races}) != len(races):
        raise RuntimeError("Race pagination changed during collection; take a fresh snapshot")

    versions = {}
    for race in races:
        version = race.get("winner_agent_version_id")
        if version:
            versions.setdefault(version, {"races": [], "top_events": []})["races"].append(race)
    for event in top_history["entries"]:
        versions.setdefault(event["agent_version_id"], {"races": [], "top_events": []})["top_events"].append(event)

    # Analyze the current top first, then newest race winners, then older tops.
    ordered = [top["top_agent_version_id"]] + list(versions)
    ordered = list(dict.fromkeys(ordered))
    records = []
    for position, version in enumerate(ordered, 1):
        folder = ROOT / "agents" / version
        folder.mkdir(parents=True, exist_ok=True)
        metadata_path = folder / "metadata.json"
        metadata = json.loads(metadata_path.read_text()) if metadata_path.exists() else {}
        associations = versions.get(version, {"races": [], "top_events": []})
        metadata.update(agent_version_id=version, **associations)
        metadata["metadata_url"] = BASE + "/v1/public/agent-versions/" + version
        metadata["artifact_request"] = {"artifact_type": "AGENT_CODE", "agent_version_id": version}
        try:
            if not metadata.get("released_at") or args.refresh:
                metadata.update(api.json("/v1/public/agent-versions/" + version))
            source_path = folder / "agent.py"
            if not source_path.exists():
                artifact = api.json("/v1/public/artifacts/download-url", metadata["artifact_request"])
                # Do not persist signed URLs: they expire and are unnecessary for provenance.
                with urlopen(artifact["download_url"], timeout=60) as response:
                    source = response.read(2_000_001)
                if len(source) > 2_000_000:
                    raise ValueError("Source exceeded 2 MB archive safety bound")
                source.decode("utf-8")  # Keep original bytes; validate encoding only.
                source_path.write_bytes(source)
            source = source_path.read_bytes()
            metadata.update(download_status="downloaded", sha256=hashlib.sha256(source).hexdigest(), bytes=len(source))
            metadata.setdefault("downloaded_at_utc", datetime.fromtimestamp(source_path.stat().st_mtime, timezone.utc).isoformat())
            metadata.pop("download_error", None)
        except HTTPError as error:
            metadata.update(download_status="unavailable", download_error={"http_status": error.code, "body": error.read(3000).decode(errors="replace")})
        except Exception as error:
            metadata.update(download_status="error", download_error={"type": type(error).__name__, "message": str(error).split("?")[0]})
        metadata["recorded_at_utc"] = datetime.now(timezone.utc).isoformat()
        write_json(metadata_path, metadata)
        records.append(metadata)
        print(f"{position}/{len(ordered)} {version} {metadata.get('agent_name', '?')} {metadata['download_status']} {metadata.get('bytes', 0)}", flush=True)

    manifest = {
        "snapshot_started_at_utc": datetime.fromtimestamp(min((raw / (name + ".json")).stat().st_mtime for name in ("suites", "top", "races-history")), timezone.utc).isoformat(),
        "archive_run_started_at_utc": run_started,
        "archive_finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_base_url": BASE,
        "scope": "All public completed/cancelled race records plus all public top-history entries; active races are not declared winners.",
        "top_snapshot": top,
        "suites": suites,
        "races": races,
        "top_history": top_history["entries"],
        "agents": records,
    }
    write_json(ROOT / "manifest.json", manifest)
    print(json.dumps({"races": len(races), "top_events": len(top_history["entries"]), "unique_versions": len(records), "downloaded": sum(r["download_status"] == "downloaded" for r in records)}), flush=True)


if __name__ == "__main__":
    main()
