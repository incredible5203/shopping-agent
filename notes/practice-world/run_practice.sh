#!/usr/bin/env bash
# Sealed run of one agent file in ORO's practice world, through ORO's own local runner
# (public/oro commit 6b1342b, copied to the runner directory named in runner.lock).
# The policy and the runner contract are in README.md next to this script.
#
#   run_practice.sh AGENT_FILE LABEL   full 30-task run. PAID: the agent's model calls and the
#                                      shopper classifier's calls go to the OpenRouter key.
#                                      Only the coordinator starts it, with the user's approval.
#   run_practice.sh --self-check       Docker-only checks. Reads no key, creates no .env and
#                                      makes no model call.
#
# Settings (environment):
#   PRACTICE_MAX_WORKERS  tasks run at once (default 30, the network's SANDBOX_MAX_WORKERS)
#   PRACTICE_TIMEOUT      seconds; the runner's LOCAL_TIMEOUT, which bounds each task AND the
#                         whole sandbox (default 300, the network's per-task limit)
#   PRACTICE_KEY_FILE     default /home/wesley/.oro-openrouter-key
#   PRACTICE_KEY_USAGE    1 (default) reads the key's cumulative usage before and after the run
#                         from OpenRouter's free GET /api/v1/key, to measure total spend; 0 skips
#   PRACTICE_USAGE_SETTLE_SECONDS  wait before the "after" reading (default 60)
#
# Exit status: 0 completed and clean; 1 the runner reported a run error (outputs copied when a
# run directory exists); 2 a precondition failed (nothing paid was started unless stated);
# 3 key material was found in an output; 130/143 interrupted.
set -euo pipefail
umask 022

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOCK="$HERE/runner.lock"
RUNS="$HERE/runs"

die() { printf 'run_practice: %b\n' "$*" >&2; exit 2; }
note() { printf 'run_practice: %b\n' "$*" >&2; }
lock_get() { awk -v k="$1" 'index($0, k "=") == 1 { print substr($0, length(k) + 2); exit }' "$LOCK"; }

[[ -f "$LOCK" ]] || die "missing $LOCK"
RUNNER="${PRACTICE_RUNNER:-$(lock_get runner_dir)}"
RUNNER_ROOT="$(dirname "$RUNNER")"
COMMIT="$(lock_get commit)"
PACK_REL="$(lock_get pack_path)"
PACK_SHA="$(lock_get pack_sha256)"
PACK_SIZE="$(lock_get pack_size)"
SANDBOX_ID="$(lock_get 'image.ghcr.io/oro-ai/oro/sandbox:stable')"
TEST_IMAGE="oro-local-test:local"
KEY_FILE="${PRACTICE_KEY_FILE:-/home/wesley/.oro-openrouter-key}"
MAX_WORKERS="${PRACTICE_MAX_WORKERS:-30}"
TIMEOUT="${PRACTICE_TIMEOUT:-300}"
KEY_USAGE="${PRACTICE_KEY_USAGE:-1}"
SETTLE="${PRACTICE_USAGE_SETTLE_SECONDS:-60}"
OVERRIDE="$RUNNER_ROOT/compose.pinned-run.yml"
COMPOSE_UP=""

# Nothing from the caller's shell may reach compose's interpolation: the key comes only from
# the run's .env, and the images, pack and output paths only from 6b1342b's compose file.
CLEAN_ENV=(env -u OPENROUTER_API_KEY -u CHUTES_API_KEY -u INFERENCE_PROVIDER -u SANDBOX_MODEL
  -u IMAGE_TAG -u SANDBOX_IMAGE -u LOCAL_ENV_PACK_PATH -u LOCAL_OUTPUT_ROOT -u LOCAL_MAX_WORKERS
  -u LOCAL_TIMEOUT -u LOCAL_TEST_IMAGE -u LOCAL_SEARCH_SERVER_IMAGE -u COMPOSE_PROJECT_NAME
  -u COMPOSE_FILE -u COMPOSE_PROFILES -u COMPOSE_ENV_FILES)

# compose runs from the runner directory: the compose file sets HOST_PROJECT_DIR=${PWD}, which
# the runner uses to mount the agent file into the sandbox container.
compose() {
  (cd "$RUNNER" && "${CLEAN_ENV[@]}" LOCAL_MAX_WORKERS="$MAX_WORKERS" LOCAL_TIMEOUT="$TIMEOUT" \
    SANDBOX_IMAGE="$SANDBOX_ID" docker compose -f docker-compose.yml -f "$OVERRIDE" "$@")
}

remove_env() {
  if [[ -e "$RUNNER/.env" ]]; then
    shred -u "$RUNNER/.env" 2>/dev/null || rm -f "$RUNNER/.env"
  fi
  [[ ! -e "$RUNNER/.env" ]]
}

cleanup() {
  local status=$?
  if [[ -n "$COMPOSE_UP" ]]; then compose --profile test down >/dev/null 2>&1 || note "compose down failed"; fi
  remove_env || note "could not delete $RUNNER/.env: delete it by hand"
  exit "$status"
}

preflight() {
  [[ -d "$RUNNER/.git" ]] || die "runner copy not found: $RUNNER"
  [[ -f "$OVERRIDE" ]] || die "missing $OVERRIDE"
  local head dirty sha size line name want got
  head="$(git -C "$RUNNER" rev-parse HEAD)"
  [[ "$head" == "$COMMIT" ]] || die "runner HEAD is $head, not $COMMIT"
  dirty="$(git -C "$RUNNER" status --porcelain)"
  [[ -z "$dirty" ]] || die "runner copy differs from $COMMIT:\n$dirty"
  sha="$(sha256sum "$RUNNER/$PACK_REL" | cut -d' ' -f1)"
  size="$(stat -c %s "$RUNNER/$PACK_REL")"
  [[ "$sha" == "$PACK_SHA" && "$size" == "$PACK_SIZE" ]] || die "pack is $sha ($size bytes), expected $PACK_SHA ($PACK_SIZE)"
  while IFS= read -r line; do
    name="${line#image.}"; name="${name%%=*}"; want="${line#*=}"
    got="$(docker image inspect -f '{{.Id}}' "$name" 2>/dev/null || true)"
    [[ "$got" == "$want" ]] || die "image $name is ${got:-missing}, expected $want (see README.md, Rebuilding)"
  done < <(grep '^image\.' "$LOCK")
  if [[ -n "$(compose --profile test ps -q 2>/dev/null)" ]]; then
    die "the runner's services are already running (another run?); stop them with: (cd $RUNNER && docker compose -f docker-compose.yml -f $OVERRIDE --profile test down)"
  fi
}

# Scan files and directories for the key or key-like material. Prints file names and the kind of
# match only, never the matched text. Exit 1 when anything matched.
scan_for_key() {
  local key_file="$1"; shift
  python3 -I - "$key_file" "$@" <<'PY'
import os, re, sys
key = open(sys.argv[1], "rb").read().strip()
if len(key) < 20:
    sys.exit("key file is too short to scan for")
windows = {key[i:i + 16] for i in range(len(key) - 15)}
generic = {
    "openrouter-key-shape": re.compile(rb"sk-or-v1-[0-9A-Fa-f]{16,}"),
    "sk-or-token": re.compile(rb"sk-or-[A-Za-z0-9_-]{20,}"),
    "bearer-sk": re.compile(rb"(?i)bearer\s+sk-[A-Za-z0-9_-]{8,}"),
    "env-assignment": re.compile(rb"(?:OPENROUTER|CHUTES)_API_KEY\s*[=:]\s*[\"']?[A-Za-z0-9_-]{8,}"),
}
files = []
for target in sys.argv[2:]:
    if os.path.isdir(target):
        for root, _dirs, names in os.walk(target):
            files += [os.path.join(root, n) for n in names]
    elif os.path.isfile(target):
        files.append(target)
hits = 0
for path in sorted(files):
    if os.path.islink(path) or not os.path.isfile(path):
        continue
    try:
        data = open(path, "rb").read()
    except OSError as exc:
        print(f"UNREADABLE {path} ({type(exc).__name__})")
        hits += 1
        continue
    kinds = []
    if key in data:
        kinds.append("exact-key")
    elif any(w in data for w in windows):
        kinds.append("key-fragment-16")
    kinds += [name for name, rx in generic.items() if rx.search(data)]
    if kinds:
        hits += 1
        print(f"HIT {path} ({', '.join(kinds)})")
print(f"key scan: {len(files)} files, {hits} with key material")
sys.exit(1 if hits else 0)
PY
}

key_usage() {
  python3 -I - "$KEY_FILE" <<'PY'
import json, sys, urllib.request
key = open(sys.argv[1], encoding="utf-8").read().strip()
request = urllib.request.Request("https://openrouter.ai/api/v1/key",
                                 headers={"Authorization": "Bearer " + key, "User-Agent": "practice-runner/1"})
try:
    with urllib.request.urlopen(request, timeout=20) as response:
        usage = (json.load(response).get("data") or {}).get("usage")
    print(f"{float(usage):.6f}" if isinstance(usage, (int, float)) else "")
except Exception as exc:  # only the type: an error text could echo request details
    sys.stderr.write(f"run_practice: key usage lookup failed ({type(exc).__name__})\n")
    print("")
PY
}

# Aggregate-only report (the sealed policy): score, failure-category counts, spend,
# requirement-violating orders and wrong declines. Reads the runner's own outputs as data.
write_report() {
  python3 -I - "$@" <<'PY'
import collections, json, sys
(summary_path, episodes_path, sandbox_path, out_path, meta_json) = sys.argv[1:6]
meta = json.loads(meta_json)

def norm(category):
    return None if category is None else str(category).replace("_", " ").strip().lower()

summary = json.load(open(summary_path))
categories = collections.Counter()
for task in summary.get("tasks") or []:
    outcome = task.get("outcome") or "completed"
    categories[norm(task.get("category")) or ("correct" if outcome == "completed" else outcome)] += 1

violating_orders = wrong_declines = 0
try:
    rows = [json.loads(line) for line in open(episodes_path) if line.strip()]
except OSError:
    rows = []
for row in rows:
    episode = row.get("episode") or {}
    verdict = episode.get("verdict") or {}
    if norm(verdict.get("category")) == "request not met":
        if episode.get("terminal_reason") == "order":
            violating_orders += 1
        elif episode.get("terminal_reason") == "decline":
            wrong_declines += 1

agent = collections.Counter()
try:
    for line in open(sandbox_path):
        if not line.strip():
            continue
        usage = json.loads(line).get("_shadow_inference_usage")
        if isinstance(usage, dict):
            for name in ("inference_cost_usd", "inference_total", "inference_success", "inference_failed",
                         "inference_cost_missing", "prompt_tokens", "cached_tokens", "completion_tokens"):
                value = usage.get(name)
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    agent[name] += value
except OSError:
    pass

before, after = meta.pop("key_usage_before_usd", None), meta.pop("key_usage_after_usd", None)
delta = round(after - before, 6) if isinstance(before, float) and isinstance(after, float) else None
agent_cost = round(agent["inference_cost_usd"], 6) if agent else None
report = {
    "schema": "oro-private.practice_report.v1",
    "aggregate_score": summary.get("aggregate_score"),
    "status": summary.get("status"),
    "task_count": summary.get("task_count"),
    "category_counts": dict(sorted(categories.items())),
    "requirement_violating_orders": violating_orders,
    "wrong_declines": wrong_declines,
    "spend": {
        "agent_inference_cost_usd": agent_cost,
        "agent_inference_calls": agent.get("inference_total"),
        "agent_inference_failed": agent.get("inference_failed"),
        "agent_cost_missing_calls": agent.get("inference_cost_missing"),
        "agent_prompt_tokens": agent.get("prompt_tokens"),
        "agent_completion_tokens": agent.get("completion_tokens"),
        "key_usage_before_usd": before,
        "key_usage_after_usd": after,
        "key_usage_delta_usd": delta,
        "shopper_and_other_usd": round(delta - agent_cost, 6) if delta is not None and agent_cost is not None else None,
        "note": "key_usage_delta covers every call on the key in the window (agent, shopper classifier, and any other user of the key)",
    },
    "run": {**meta, "run_id": summary.get("run_id"), "pack_sha256": summary.get("pack_sha256"),
            "world_id": summary.get("world_id"), "agent_sha256": summary.get("agent_sha256"),
            "error": summary.get("error")},
}
with open(out_path, "w") as handle:
    json.dump(report, handle, indent=2, sort_keys=True)
    handle.write("\n")
print(json.dumps({k: report[k] for k in ("aggregate_score", "status", "task_count", "category_counts",
                                         "requirement_violating_orders", "wrong_declines")}, sort_keys=True))
print(json.dumps({"spend": report["spend"]}, sort_keys=True))
PY
}

self_check() {
  preflight
  [[ ! -e "$RUNNER/.env" ]] || die "$RUNNER/.env exists (a run in progress or a crashed run): delete it first"
  echo "ok  runner $RUNNER at $COMMIT, tracked files unchanged"
  echo "ok  pack $PACK_SHA ($PACK_SIZE bytes)"
  echo "ok  images match runner.lock"
  if [[ -f "$KEY_FILE" ]]; then
    echo "ok  key file present: $(stat -c '%A %U %s bytes' "$KEY_FILE") (content not read)"
  else
    echo "WARN key file $KEY_FILE is missing: a run would stop before starting"
  fi

  docker run --rm --network none "$SANDBOX_ID" >/dev/null \
    || die "the sandbox image (pinned id) did not answer --help"
  echo "ok  sandbox image (pinned id) runs its --help offline"
  docker run --rm --network none --entrypoint /app/.venv/bin/python "$TEST_IMAGE" \
    -m subnet.local_generated_validator --help >/dev/null \
    || die "the runner image did not answer --help"
  echo "ok  runner image answers --help offline"
  docker run --rm --network none --read-only --tmpfs /tmp:rw,size=256m \
    -v "$RUNNER/$PACK_REL:/pack/env-pack.tar.gz:ro" -w /app --entrypoint /app/.venv/bin/python "$TEST_IMAGE" -c '
from pathlib import Path
from subnet.validator import env_pack_loader
from subnet.local_generated_validator import select_tasks
d = env_pack_loader.load_delivery(Path("/pack/env-pack.tar.gz"), expected_delivery_id=None, cache_root=Path("/tmp/d"))
m = d.pack.manifest
print("ok  pack verified offline by oro-env-runtime: signature, contract %s, kind %s, %d tasks, %d indexes"
      % (m.get("runtime_contract"), m["delivery"]["kind"], len(select_tasks(d.pack)), len(d.pack.indexes)))' \
    || die "the runner's runtime refused the pack"

  trap cleanup EXIT
  trap 'exit 130' INT
  trap 'exit 143' TERM
  COMPOSE_UP=1
  compose --profile test up -d --wait test-search-server test-proxy >/dev/null 2>&1 \
    || die "test-search-server/test-proxy did not become healthy"
  echo "ok  test-search-server and test-proxy healthy"
  compose run --rm -T test --help </dev/null >/dev/null 2>&1 || die "compose run test --help failed"
  echo "ok  compose run test --help"
  local out rc
  set +e
  out="$(compose run --rm -T test --agent-file README.md </dev/null 2>&1)"; rc=$?
  set -e
  if [[ $rc -eq 2 && "$out" == *"set OPENROUTER_API_KEY or CHUTES_API_KEY in .env"* ]]; then
    echo "ok  without .env the runner stops at the key check (exit 2): agent path, pack and mounts pass"
  else
    die "unexpected runner answer without a key (exit $rc)"
  fi
  compose --profile test down >/dev/null 2>&1; COMPOSE_UP=""
  echo "ok  services stopped"

  local tmp fake
  tmp="$(mktemp -d)"
  fake="sk-or-v1-$(head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n')"
  printf '%s\n' "$fake" > "$tmp/key"
  printf '{"note": "clean"}\n' > "$tmp/clean.json"
  printf 'prefix %s suffix\n' "${fake:20:24}" > "$tmp/planted.txt"
  set +e
  out="$(scan_for_key "$tmp/key" "$tmp/clean.json" "$tmp/planted.txt")"; rc=$?
  set -e
  rm -rf "$tmp"
  if [[ $rc -eq 1 && "$out" == *"HIT $tmp/planted.txt"* && "$out" != *"HIT $tmp/clean.json"* ]]; then
    echo "ok  key scanner finds a planted fragment of a synthetic key and passes a clean file"
  else
    die "key scanner self-test failed"
  fi
  echo "self-check passed: no key read, no .env written, no model call"
}

run_one() {
  local agent="$1" label="$2"
  [[ "$label" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ ]] || die "label must match [A-Za-z0-9][A-Za-z0-9._-]{0,63}"
  [[ -f "$agent" && ! -L "$agent" ]] || die "agent file not found (or a link): $agent"
  [[ "$agent" == *.py ]] || die "agent file must be a .py file"
  grep -qE '^def agent_main\(' "$agent" || die "agent file has no top-level 'def agent_main('"
  [[ ! -e "$RUNS/$label" ]] || die "$RUNS/$label already exists: choose a new label"
  [[ -f "$KEY_FILE" ]] || die "key file not found: $KEY_FILE"
  [[ "$MAX_WORKERS" =~ ^[1-9][0-9]*$ && "$TIMEOUT" =~ ^[1-9][0-9]*$ ]] || die "PRACTICE_MAX_WORKERS and PRACTICE_TIMEOUT must be positive integers"

  exec 9>"$RUNNER_ROOT/.practice-run.lock"
  flock -n 9 || die "another practice run holds $RUNNER_ROOT/.practice-run.lock"
  preflight
  if [[ -e "$RUNNER/.env" ]]; then remove_env; note "deleted a stale .env left by an earlier run"; fi

  local base agent_dir agent_rel agent_sha console run_logs
  base="$(basename "$agent")"
  agent_dir="$RUNNER/agents/$label"
  [[ ! -e "$agent_dir" ]] || die "$agent_dir already exists: choose a new label"
  mkdir -p "$RUNNER/agents" && chmod 0755 "$RUNNER/agents"
  mkdir -m 0755 "$agent_dir"
  install -m 0644 "$agent" "$agent_dir/$base"
  agent_rel="agents/$label/$base"
  agent_sha="$(sha256sum "$agent_dir/$base" | cut -d' ' -f1)"
  run_logs="$RUNNER_ROOT/run-logs"
  mkdir -p -m 0700 "$run_logs"
  console="$run_logs/$label.console.txt"

  trap cleanup EXIT
  trap 'exit 130' INT
  trap 'exit 143' TERM

  # .env: the key from the key file, mode 600, never echoed (printf is a shell builtin).
  local key
  key="$(tr -d '\r\n' < "$KEY_FILE")"
  [[ "$key" =~ ^sk-or-[A-Za-z0-9_-]{20,}$ ]] || die "the key file's content does not look like an OpenRouter key"
  ( umask 077; printf 'OPENROUTER_API_KEY=%s\nINFERENCE_PROVIDER=openrouter\n' "$key" > "$RUNNER/.env" )
  chmod 600 "$RUNNER/.env"
  unset key

  local before_usage="" after_usage="" before_list started finished rc run_dir new
  [[ "$KEY_USAGE" == 1 ]] && before_usage="$(key_usage)"
  before_list="$(ls -1 "$RUNNER/logs/environment-runs" 2>/dev/null | grep '^local-' | sort || true)"
  started="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  note "run $label started $started UTC: $MAX_WORKERS workers, LOCAL_TIMEOUT $TIMEOUT s; console log $console"

  COMPOSE_UP=1
  set +e
  compose run --rm -T test --agent-file "$agent_rel" </dev/null >"$console" 2>&1
  rc=$?
  set -e
  finished="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  compose --profile test down >/dev/null 2>&1 || note "compose down failed"
  COMPOSE_UP=""
  remove_env || die "could not delete $RUNNER/.env: delete it by hand now"
  chmod 0600 "$console"
  note "run finished $finished UTC, runner exit $rc; .env deleted"

  new="$(comm -13 <(printf '%s\n' "$before_list") \
    <(ls -1 "$RUNNER/logs/environment-runs" 2>/dev/null | grep '^local-' | sort || true) | grep . || true)"
  if [[ -z "$new" ]]; then
    note "the runner produced no run directory (exit $rc); see $console"
    exit $(( rc == 0 ? 1 : rc ))
  fi
  [[ "$(printf '%s\n' "$new" | wc -l)" -eq 1 ]] || die "more than one new run directory:\n$new"
  run_dir="$RUNNER/logs/environment-runs/$new"

  if [[ "$KEY_USAGE" == 1 ]]; then sleep "$SETTLE"; after_usage="$(key_usage)"; fi

  local out="$RUNS/$label"
  mkdir -p "$out"
  [[ -f "$run_dir/summary.json" ]] && cp "$run_dir/summary.json" "$out/summary.json"
  [[ -f "$run_dir/episode_results.jsonl" ]] && cp "$run_dir/episode_results.jsonl" "$out/episode_results.jsonl"

  local meta
  meta="$(python3 -I -c 'import json, sys
a = sys.argv[1:]
num = lambda s: float(s) if s else None
print(json.dumps({"label": a[0], "agent_file": a[1], "agent_copy_sha256": a[2], "runner_commit": a[3],
  "runner_exit": int(a[4]), "started_utc": a[5], "finished_utc": a[6], "max_workers": int(a[7]),
  "local_timeout_s": int(a[8]), "sandbox_image": a[9], "run_dir": a[10], "console_log": a[11],
  "key_usage_before_usd": num(a[12]), "key_usage_after_usd": num(a[13])}))' \
    "$label" "$base" "$agent_sha" "$COMMIT" "$rc" "$started" "$finished" "$MAX_WORKERS" "$TIMEOUT" \
    "$SANDBOX_ID" "$run_dir" "$console" "$before_usage" "$after_usage")"
  if [[ -f "$out/summary.json" ]]; then
    write_report "$out/summary.json" "$out/episode_results.jsonl" "$run_dir/sandbox/sandbox_output.jsonl" \
      "$out/report.json" "$meta"
  fi

  local scan_rc=0 scan_out
  set +e
  scan_out="$(scan_for_key "$KEY_FILE" "$out" "$run_dir" "$console")"; scan_rc=$?
  set -e
  printf '%s\n' "$scan_out" >&2
  if [[ $scan_rc -ne 0 ]]; then
    local hit
    while IFS= read -r hit; do
      hit="${hit#HIT }"; hit="${hit% (*}"
      if [[ "$hit" == "$out/"* ]]; then rm -f "$hit"; note "removed copied file with key material: $hit"; fi
    done < <(printf '%s\n' "$scan_out" | grep '^HIT ' || true)
    printf 'Key material was found after run %s; see the scan lines in the wrapper output.\n' "$label" > "$out/KEY_SCAN_FAILED.txt"
    note "KEY MATERIAL FOUND: rotate the key and inspect the files listed above"
    exit 3
  fi
  note "outputs: $out (summary.json, episode_results.jsonl, report.json)"
  exit $(( rc == 0 ? 0 : 1 ))
}

case "${1:-}" in
  --self-check) [[ $# -eq 1 ]] || die "usage: $0 --self-check"; self_check ;;
  -h|--help|"") sed -n '2,23p' "$0" | sed 's/^# \{0,1\}//'; [[ -n "${1:-}" ]] ;;
  *) [[ $# -eq 2 ]] || die "usage: $0 AGENT_FILE LABEL | --self-check"; run_one "$1" "$2" ;;
esac
