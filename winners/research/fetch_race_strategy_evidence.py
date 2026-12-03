"""Collect only released public per-race winner progress, preserving archive snapshots.

No competitor code is imported or executed; all responses are research data.
The recorded API winner can be a pooled leader rather than the raw race leader.
This collector deliberately does not resolve that separate identity question.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "race-progress"


def main() -> None:
    OUT.mkdir(exist_ok=True)
    manifest = json.loads((ROOT / "manifest.json").read_text())
    races = [r for r in manifest["races"] if r["status"] == "RACE_COMPLETE"]
    errors = []
    started = datetime.now(timezone.utc).isoformat()
    for index, race in enumerate(races, 1):
        target = OUT / (race["race_id"] + ".json")
        if target.exists():
            continue
        url = (
            "https://api.oroagents.com/v1/public/agent-versions/"
            + race["winner_agent_version_id"]
            + "/problems?race_id="
            + race["race_id"]
        )
        before = time.monotonic()
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                data = json.load(response)
            target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
            if index % 20 == 0:
                print(f"{index}/{len(races)}", flush=True)
        except Exception as exc:
            errors.append({"race_id": race["race_id"], "error": str(exc)})
            print(f"ERROR {race['race_id']}: {exc}", flush=True)
        time.sleep(max(0, 1.55 - (time.monotonic() - before)))
    summary = {
        "started_at_utc": started,
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "request_template": "GET /v1/public/agent-versions/{recorded_winner_agent_version_id}/problems?race_id={race_id}",
        "max_requests_per_minute": 39,
        "completed_races": len(races),
        "saved_responses": sum((OUT / (r["race_id"] + ".json")).exists() for r in races),
        "errors": errors,
        "identity_caution": "recorded API winner is not necessarily the highest raw single-race score",
    }
    (OUT / "collection.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
