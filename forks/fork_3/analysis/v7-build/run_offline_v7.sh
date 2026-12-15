#!/bin/bash
# fork_3 v7 (copy of v6's run_offline_v6.sh): every offline check on the candidate forks/fork_3/agent.py, outputs to analysis/v7-build/out.
# The probe copies are regenerated for the candidate's SHA-256 first. No model, no store, no network.
# usage (from private/oro): bash forks/fork_3/analysis/v7-build/run_offline_v7.sh
set -u
B=forks/fork_3/analysis/v7-build
O=$B/out
V3=${V3_AGENT:-/tmp/claude-1000/s/716015162067/scratchpad/agent_v3.py}
SHA=$(sha256sum forks/fork_3/agent.py | cut -d' ' -f1)
[ "$(sha256sum $V3 | cut -c1-16)" = "58bf45d20fe4239a" ] || { echo "V3_AGENT is not v3's source"; exit 2; }
echo "candidate $SHA" > $O/offline_candidate.txt
mkdir -p $O/probes $O/probes4
python3 -I -B $B/probes/make_probes_v6.py $SHA > /dev/null
python3 -I -B - "$SHA" <<'PY'
import re, sys
from pathlib import Path
sha = sys.argv[1]
for f in ('gate', 'gate-native', 'cart', 'swap', 'exclusions'):
    p = Path('forks/fork_3/analysis/v7-build/probes') / f'{f}-v4review-on-v6.py'
    t = p.read_text()
    t = re.sub(r"(FORK / 'agent.py', ')[0-9a-f]{64}(')", r'\g<1>' + sha + r'\2', t)
    t = re.sub(r"(assert sha256\(V4.read_bytes\(\)\).hexdigest\(\) == ')[0-9a-f]{64}(')", r'\g<1>' + sha + r'\2', t)
    p.write_text(t)
PY
run() { local name=$1; shift; timeout 1800 "$@" > $O/$name 2> $O/$name.err; echo "$name rc=$?"; }
run guard_fixtures_v3_on_v6.out python3 -I -B forks/fork_3/analysis/v3-build/guard_fixtures_v3.py forks/fork_3/agent.py
run guard_fixtures_v4_on_v6.out python3 -I -B forks/fork_3/analysis/v4-build/guard_fixtures_v4.py forks/fork_3/agent.py
for f in gate gate-native cart swap exclusions; do run probes4/$f.jsonl python3 -I -B $B/probes/$f-v4review-on-v6.py $V3; done
run checks_v6.out python3 -I -B $B/checks/checks_v6.py
for f in receipts retry approval exclusions; do run probes/$f.jsonl python3 -I -B $B/probes/$f-Codex-on-v6.py; done
run probes/plan-probes.txt python3 -I -B $B/probes/plan-probes-Codex-on-v6.py
run probes/whole_cart_probe.out python3 -I -B $B/probes/whole_cart_probe-on-v6.py
run c3_labels_check.out python3 -I -B $B/checks/c3_labels_check.py forks/fork_3/agent_v5.py forks/fork_3/agent.py
run c3_cola_check.out python3 -I -B $B/checks/c3_cola_check.py forks/fork_3/agent_v5.py forks/fork_3/agent.py
W=notes/review-fork3-v4-wesley-2026-12-15
run exclusion_wordings_v6.out python3 -I -B $W/scripts/exclusion_wordings.py forks/fork_3/agent.py $V3 $W/out/absence_musts.out
run exclusion_on_labels_v6.out python3 -I -B $W/scripts/exclusion_on_labels.py forks/fork_3/agent.py $V3 /work/_tensor/oro/local-runs/anthony-2026-12-15/f3v4
run c2_replies_check.out python3 -I -B $B/checks/c2_replies_check.py forks/fork_3/agent.py
