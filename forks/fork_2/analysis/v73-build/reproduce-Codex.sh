#!/usr/bin/env bash
# Run from private/oro at the v73 freeze with the original peers and local archives.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v73-plan
V=$A/v73-build
K=$(mktemp -d)
echo "Offline v73 evidence in $K"
# The plan's final comparison predates two archived peers. Run its unchanged studies,
# then use the build verifier to compare the enlarged peer set and new studies.
sed -e 's/^K=$(mktemp -d)$/K=$1/' -e '/^study audit /q' "$P/reproduce-Codex.sh" >"$K/decision.sh"
grep -Fxq 'K=$1' "$K/decision.sh"
grep -Fxq 'study audit "$P/audit-Codex.py"' "$K/decision.sh"
bash "$K/decision.sh" "$K"
python3 -IB "$V/darkroom-Codex.py" "$K" u72 bpqcsr s r sr broad >"$K/darkroom.json"
python3 -IB "$V/woodwork-Codex.py" "$K" u72 bpqcsr b p q c bpqc clear permanent >"$K/woodwork.json"
python3 -IB "$V/contact-order-Codex.py" "$K" >"$K/contact-order.json"
if python3 -IB "$P/audit-Codex.py" --release >"$K/release.txt" 2>&1; then
    echo "Unexpected release clearance" >&2
    exit 1
fi
python3 -IB "$V/verify-Codex.py" "$K" --working >"$K/validation.json"
cmp "$K/validation.json" "$V/validation-Codex.json"
echo "Verified v73"
