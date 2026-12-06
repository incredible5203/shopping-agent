"""Collect public, already-released evidence without submitting or invoking LLMs."""

from __future__ import annotations

import concurrent.futures
import datetime
import gzip
import hashlib
import json
from pathlib import Path
import time
import urllib.error
import urllib.request


ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
BUNDLES = Path("/tmp/oro-zero-score-log-bundles")
BASE = "https://api.oroagents.com"
VERSIONS = {
    "free": "06b15a8d-a3e6-7b9b-8000-30a38726712f",
    "win": "06b15a8f-5d86-7c97-8000-1191fc298807",
    "mind": "06b15a90-6e9f-76a1-8000-a4a644aeddb0",
}


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def write_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def fetch_json(path, body=None):
    request = urllib.request.Request(
        BASE + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Accept-Encoding": "gzip", "Content-Type": "application/json"},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = response.read()
                if response.headers.get("Content-Encoding") == "gzip":
                    payload = gzip.decompress(payload)
                return {
                    "observed_at": now(),
                    "method": request.get_method(),
                    "path": path,
                    "http_status": response.status,
                    "response": json.loads(payload),
                }
        except urllib.error.HTTPError as error:
            if error.code not in (429, 502, 503, 504) or attempt == 2:
                raise
            time.sleep(attempt + 1)


def collect_index(task):
    name, version, kind = task
    target = RAW / name / (kind + ".json")
    if target.exists():
        return json.loads(target.read_text())
    record = fetch_json(f"/v1/public/agent-versions/{version}/{kind}")
    write_new(target, record)
    return record


def collect_feedback(task):
    name, episode = task
    target = RAW / name / "feedback" / (episode + ".json")
    if target.exists():
        record = json.loads(target.read_text())
        if record["response"].get("diagnostics_state") == "available":
            return name, episode, True
        raise RuntimeError("Existing unavailable diagnostic needs a new observation")
    record = fetch_json(f"/v1/public/episode-results/{episode}/feedback")
    write_new(target, record)
    return name, episode, record["response"].get("diagnostics_state") == "available"


def collect_logs(task):
    name, version, run = task
    metadata = RAW / name / "log-downloads" / (run + ".json")
    if metadata.exists():
        return json.loads(metadata.read_text())
    body = {
        "artifact_type": "EVAL_LOGS_BUNDLE",
        "agent_version_id": version,
        "eval_run_id": run,
    }
    try:
        presign = fetch_json("/v1/public/artifacts/download-url", body)
    except urllib.error.HTTPError as error:
        record = {
            "observed_at": now(),
            "request_path": "/v1/public/artifacts/download-url",
            "request_body": body,
            "presign_http_status": error.code,
            "response": json.loads(error.read()),
            "download_url_persisted": False,
            "download_attempted": False,
        }
        write_new(metadata, record)
        return record
    # Do not persist bearer-style presigned URL query strings in Git or stdout.
    url = presign["response"]["download_url"]
    target = BUNDLES / name / (run + ".bundle")
    target.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=45) as response:
        payload = response.read(32 * 1024 * 1024 + 1)
        if len(payload) > 32 * 1024 * 1024:
            raise RuntimeError("Log bundle exceeds collection limit")
        download_status = response.status
        content_type = response.headers.get("Content-Type")
    with target.open("xb") as handle:
        handle.write(payload)
    record = {
        "observed_at": now(),
        "request_path": presign["path"],
        "request_body": body,
        "presign_http_status": presign["http_status"],
        "expires_at": presign["response"].get("expires_at"),
        "download_url_persisted": False,
        "download_http_status": download_status,
        "content_type": content_type,
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "temporary_bundle_path": str(target),
        "note": "Inspect for secrets before preserving readable logs in Git.",
    }
    write_new(metadata, record)
    return record


def collect_run_detail(task):
    name, _version, run = task
    target = RAW / name / "run-details" / (run + ".json")
    if target.exists():
        return
    record = fetch_json(f"/v1/public/evaluation-runs/{run}")
    write_new(target, record)


def main():
    index_tasks = [(n, v, k) for n, v in VERSIONS.items() for k in ("runs", "problems")]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(collect_index, index_tasks))
    episodes, runs = [], []
    for name, version in VERSIONS.items():
        index = json.loads((RAW / name / "problems.json").read_text())["response"]
        for result in index["generated_results"]:
            identity, items = result["identity"], result["items"]
            assert identity["detail_released"] is True
            assert items["persisted_item_count"] == items["expected_item_count"]
            runs.append((name, version, identity["eval_run_id"]))
            for item in items["items"]:
                episodes.append((name, item["episode_result_id"]))
    episodes = sorted(set(episodes))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        outcomes = list(pool.map(collect_feedback, episodes))
    print(json.dumps({"feedback_count": len(outcomes), "available": sum(x[2] for x in outcomes)}), flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(collect_run_detail, runs))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        logs = list(pool.map(collect_logs, runs))
        for result in logs:
            print(json.dumps({
                "run": result["request_body"]["eval_run_id"],
                "log_presign_status": result["presign_http_status"],
                "downloaded_bytes": result.get("bytes", 0),
            }), flush=True)
    write_new(ROOT / "collection.json", {
        "completed_at": now(), "versions": VERSIONS,
        "feedback_count": len(outcomes), "available_count": sum(x[2] for x in outcomes),
        "log_bundle_requests": len(runs),
        "log_bundles_downloaded": sum(x["presign_http_status"] == 200 for x in logs),
        "paid_calls": 0, "wallet_access": False,
    })


if __name__ == "__main__":
    main()
