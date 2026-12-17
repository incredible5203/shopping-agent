# Reproduce the isolated fork_3 v11 experiment

[Decision and limitations](../../build-log-agent-v11.md) · [Plan](../../update-plan-agent-v11-2026-12-16.md) · [Summary](out/summary.json) · [Independent public checks](independent/README.md)

Run from `private/oro` with Python 3.12 and assertions enabled. Use a fresh scratch directory. The builder refuses to replace an existing source or place it inside the fork. The archived local checkout is optional. The first build below reconstructs the parent through the historical builders. An identical copy at the pinned parent digest may be used for all subsequent builds.

```bash
set -eu
B=forks/fork_3/analysis/v11-build
W=$(mktemp -d)
P="$W/parent/agent.py"
S="$W/final/agent.py"
N="$W/clean/agent.py"
mkdir -p "$W/parent"
python3 -IB "$B/../v10-build/build.py" --stage checkout "$P" > "$W/parent/build.txt"
python3 -IB "$B/build.py" --stage neutral --parent "$P" "$N" > "$W/clean.log"
python3 -IB "$B/build.py" --parent "$P" "$S" > "$W/final.log"
cmp "$B/out/build.txt" "$W/final.log"
python3 -IB "$B/build.py" "$W/repeat/agent.py" > "$W/repeat.log"
cmp "$S" "$W/repeat/agent.py"
python3 -IB "$B/compare.py" "$N" "$S"
```

The [build record](out/build.txt) lists the UTF-8 size and SHA-256 after each edit. The neutral stage ends after `cleanup`. The earlier label `space` includes the equivalent annotation edits and constant aliases. The optional A, B and C targets are cumulative. T applies only the terminal change to neutral. Core combines C and T. Evidence and schedule test recovery and scheduling independently on core. Checkout includes both and a last pass removing identical helpers and unused writes. [Source comparisons](compare.py) use the existing v8 recovery checker with content-based caching and temporary source and distribution paths. The original source and frozen versions are never rewritten.

## Public verification

```bash
python3 -IB "$B/public_checks.py" "$N" "$W/clean/public" --neutral
python3 -IB "$B/public_checks.py" "$S" "$W/final/public"
python3 -IB "$B/inventory.py" "$P" "$N" "$S" > "$W/final/inventory.json"
python3 -IB "$B/shared_checks.py" "$P" "$N" "$S" > "$W/final/shared.json"
python3 -IB "$B/call_check.py" "$P" "$S" > "$W/final/calls.json"
cmp "$B/out/calls.json" "$W/final/calls.json"
```

The [public runner](public_checks.py) keeps the raw exits of the five historical independent readers. Two require review and must reproduce the archived rows exactly. The [D30 adapter](d30.py) checks the original driver hash and changes only its pinned source size and digest. The new independent reviewers use the three unchanged public expectation panels. The [call check](call_check.py) observes Python function entries by source path, compares four reports with ordinary runs, and records the first observed fixture for each routine. Direct controller checks include a message through the interview engine created by the buyer. This checks the actual shared state.

## Local history and aggregate evidence

The earlier readers require the authorized local replay archive. No live model or store service is used. Each historical invocation writes to an isolated local result directory. A review exit is retained only when the original reader completed and produced a matching report. [The final reconciliation](report.py) compares the whole replay, archive and detached audit to the tracked v10 files with only the source identity removed. Trace comparison also normalizes the source line suffixes on call routes.

```bash
python3 -IB "$B/history.py" "$N" archived replay suite
python3 -IB "$B/history.py" "$S" archived audit trace replay suite
python3 -IB "$B/report.py" "$W" > "$W/summary.json"
cmp "$B/out/summary.json" "$W/summary.json"
```

The [D43 record](out/interfaces.json) is aggregate evidence from a separate operator. It binds the driver, four control sources, final source and both adapters. The report reads only those permitted totals and transitions. It does not invoke protected evaluation. A different source requires a new independent measurement. Later changes elsewhere in the working tree can also change the live team comparison. Check the recorded [exact team inputs](out/extras.txt) before interpreting a changed comparison.

The working repair and the retained release candidate are outside this experiment. No paid run, frozen version or submission is authorized by these instructions.
