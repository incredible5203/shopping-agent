#!/usr/bin/env python3
"""Collect released historical race standings for raw/pooled comparisons."""
import gzip
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/race-details"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((ROOT / "manifest.json").read_text())
    # Reuse the six already observed contemporary standings.
    for path in (ROOT / "research/ken-public").glob("race*-details.json"):
        data = json.loads(path.read_text())
        target = OUT / (data["race"]["race_id"] + ".json")
        if not target.exists():
            target.write_bytes(path.read_bytes())
    records = []
    for position, race in enumerate([r for r in manifest["races"] if r["status"] == "RACE_COMPLETE"], 1):
        path = OUT / (race["race_id"] + ".json")
        if not path.exists():
            for attempt in range(4):
                try:
                    request = Request(f"https://api.oroagents.com/v1/public/races/{race['race_id']}", headers={"Accept-Encoding": "gzip"})
                    with urlopen(request, timeout=45) as response:
                        payload = response.read()
                        if response.headers.get("Content-Encoding") == "gzip":
                            payload = gzip.decompress(payload)
                        data = json.loads(payload)
                    path.write_text(json.dumps(data, indent=2) + "\n")
                    break
                except HTTPError as error:
                    if error.code == 429 and attempt < 3:
                        time.sleep(max(5, int(error.headers.get("Retry-After", "15"))))
                    else:
                        raise
                finally:
                    time.sleep(1.7)
        data = json.loads(path.read_text())
        assert data["race"]["race_id"] == race["race_id"]
        records.append({"race_id": race["race_id"], "suite_id": race["suite_id"], "race_number": race["race_number"], "path": str(path.relative_to(ROOT)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        print(position, race["suite_id"], race["race_number"], len(data.get("qualifiers", [])), flush=True)
    (OUT / "index.json").write_text(json.dumps({"collected_at_utc": datetime.now(timezone.utc).isoformat(), "snapshot_scope": "Completed races in the original December 3 manifest; source endpoints queried again for released standings.", "records": records}, indent=2) + "\n")


if __name__ == "__main__":
    main()
