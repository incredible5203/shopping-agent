"""Archive released raw-score leaders separately from the original leader snapshot."""
import gzip
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def main():
    original = json.loads((ROOT / "manifest.json").read_text())
    archived = {a["agent_version_id"]: a for a in original["agents"]}
    versions = {}
    for race in original["races"]:
        path = ROOT / "research/race-details" / (race["race_id"] + ".json")
        if not path.exists():
            continue
        data = json.loads(path.read_text())
        scored = [q for q in data.get("qualifiers", []) if q.get("race_score") is not None and not q.get("is_discarded")]
        if not scored:
            continue
        best = max(q["race_score"] for q in scored)
        for qualifier in scored:
            if qualifier["race_score"] == best:
                version = qualifier["agent_version_id"]
                entry = versions.setdefault(version, {"identity": qualifier, "races": []})
                entry["races"].append({"race_id": race["race_id"], "suite_id": race["suite_id"], "race_number": race["race_number"], "raw_score": best})
    last_request = 0.0
    def api(route, payload=None):
        nonlocal last_request
        for attempt in range(4):
            time.sleep(max(0., 1.05 - (time.monotonic() - last_request)))
            last_request = time.monotonic()
            request = Request("https://api.oroagents.com" + route, data=json.dumps(payload).encode() if payload is not None else None, headers={"Content-Type": "application/json", "Accept-Encoding": "gzip"})
            try:
                with urlopen(request, timeout=40) as response:
                    raw = response.read()
                    return json.loads(gzip.decompress(raw) if response.headers.get("Content-Encoding") == "gzip" else raw)
            except HTTPError as error:
                if error.code == 429 and attempt < 3:
                    time.sleep(max(5, int(error.headers.get("Retry-After", "15"))))
                else:
                    raise
    records = []
    for index, (version, evidence) in enumerate(versions.items(), 1):
        row = {"agent_version_id": version, **evidence}
        if version in archived:
            row.update(status="original_archive", source_path=f"agents/{version}/agent.py", sha256=archived[version]["sha256"])
        else:
            folder = ROOT / "research/raw-leaders" / version
            folder.mkdir(parents=True, exist_ok=True)
            try:
                metadata_path = folder / "metadata.json"
                if metadata_path.exists():
                    metadata = json.loads(metadata_path.read_text())
                else:
                    metadata = api("/v1/public/agent-versions/" + version)
                    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n")
                source_path = folder / "agent.py"
                if not source_path.exists():
                    artifact = api("/v1/public/artifacts/download-url", {"artifact_type": "AGENT_CODE", "agent_version_id": version})
                    with urlopen(artifact["download_url"], timeout=60) as response:
                        source = response.read(2_000_001)
                    if len(source) > 2_000_000:
                        raise ValueError("unexpected source larger than 2 MB")
                    source_path.write_bytes(source)
                source = source_path.read_bytes()
                row.update(status="downloaded", source_path=str(source_path.relative_to(ROOT)), bytes=len(source), sha256=hashlib.sha256(source).hexdigest(), metadata=metadata)
            except HTTPError as error:
                row.update(status="unavailable", error={"http_status": error.code, "body": error.read(3000).decode(errors="replace")})
            except Exception as error:
                row.update(status="error", error={"type": type(error).__name__, "message": str(error).split("?")[0]})
        records.append(row)
        print(index, len(versions), row["identity"]["agent_name"], row["status"], flush=True)
        (ROOT / "research/raw-leader-source-manifest.json").write_text(json.dumps({"collected_at_utc": datetime.now(timezone.utc).isoformat(), "scope": "All tied raw-score maxima in re-queried released standings; discarded versions excluded. Not the historical incumbent winner field.", "complete": len(records) == len(versions), "expected_versions": len(versions), "records": records}, indent=2) + "\n")


if __name__ == "__main__":
    main()
