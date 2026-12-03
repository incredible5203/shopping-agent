#!/usr/bin/env python3
"""Collect only publicly released child v4 race-33 feedback projections."""
import gzip
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
data = json.loads((ROOT / "race33-problems.json").read_text())
episodes = {}
for group in data.get("generated_results", []):
    if not group["identity"].get("detail_released"):
        continue
    for item in group["items"].get("items", []):
        if item.get("episode_result_id"):
            episodes[item["episode_result_id"]] = item

folder = ROOT / "feedback"
folder.mkdir(exist_ok=True)
errors = []
last_request = 0.0
for index, (episode, item) in enumerate(episodes.items(), 1):
    path = folder / (episode + ".json")
    if not path.exists():
        time.sleep(max(0, 2.2 - (time.monotonic() - last_request)))
        last_request = time.monotonic()
        try:
            request = Request(
                f"https://api.oroagents.com/v1/public/episode-results/{episode}/feedback",
                headers={"Accept-Encoding": "gzip", "User-Agent": "ORO-private-child-hidden-needs-research/1"},
            )
            with urlopen(request, timeout=40) as response:
                payload = response.read()
                if response.headers.get("Content-Encoding") == "gzip":
                    payload = gzip.decompress(payload)
                value = json.loads(payload)
            path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")
        except HTTPError as error:
            errors.append({"episode_result_id": episode, "http_status": error.code, "body": error.read(1000).decode(errors="replace")})
            if error.code == 429:
                time.sleep(min(55, max(2, int(error.headers.get("Retry-After", "15")))))
            print("unavailable", episode, error.code, flush=True)
    if index % 20 == 0:
        print("public feedback", index, "/", len(episodes), flush=True)

saved = {path.stem for path in folder.glob("*.json")}
result = {
    "agent_version_id": data["agent_version_id"],
    "race_id": "2d4b88b2-e324-4f00-b12f-d39c4612c6c1",
    "collected_at_utc": datetime.now(timezone.utc).isoformat(),
    "expected_released_episode_count": len(episodes),
    "downloaded_episode_count": len(saved & episodes.keys()),
    "complete": episodes.keys() <= saved,
    "errors": errors,
    "source_executed": False,
}
(ROOT / "feedback-collection.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result), flush=True)
