# V14 checkout build and verification

[Build decision](../../build-log-agent-v14.md) · [Local snapshot](../../candidates/v14/record.json) · [Independent public tests](independent/README.md) · [D20](audit/README.md) · [D43 aggregates](out/interfaces.json)

The frozen file is the entire runnable agent. The deterministic builder needs Python and the isolated v13 source. Replaying all evidence also needs the earlier local fork_3 analysis directories, the pinned historical response archives and the independent operator. None of those inputs are required at agent runtime. The historical comparison gate records its disposable build path. Verify the digest against the retained file.

## Rebuild

Run from `private/oro`. Use an unused directory. The builder checks the parent SHA-256, compiles each stage, enforces the strict size limit and refuses to replace an output file.

```bash
set -e
F=forks/fork_3
G=$F/analysis/v14-build
P=../../local-runs/fork3-v13-2026-12-16/checkout/agent.py
D=$(mktemp -d)
python3 -IB "$G/build.py" "$P" "$D/agent.py" > "$D/build.txt"
python3 -IB "$G/build.py" "$P" "$D/dist/agent.py" > "$D/distribution.txt"
cmp "$D/build.txt" "$G/out/build.txt"
cmp "$D/distribution.txt" "$G/out/build.txt"
cmp "$D/agent.py" "$D/dist/agent.py"
cmp "$D/agent.py" "$F/candidates/v14/agent.py"
sha256sum "$D/agent.py"
```

[The build ledger](out/build.txt) shows the first shared refactor as `common`. N combines additional controller helpers and simplifies three reused routines. A binds receipt scope. B separates approval and stock duties. Q interprets quantity. C handles coverage and idle reads. D compares held and replacement baskets. E handles explicitly requested free wrapping. R checks product refreshes and depends on Q. The default order is `NABQCDER`. [The stage comparison](out/stages.json) includes a coverage-only run, a one-page limit and feature withdrawals. Removing Q also removes R. The 30 independent cases reused for these contrasts are development evidence. The 16 new cases in the final independent round stayed separate.

## Verify the public results

The gate uses the existing local public and team corpus. The exact comparator count can grow as new artifacts arrive. Do not execute historical sources downloaded for comparison.

```bash
B=$F/analysis/v11-build
H=$F/analysis/v12-build
A=$F/analysis/v13-build
M=$F/analysis/v13-review
T=../../local-runs/anthony-2026-12-16/f3v10/checkout/agent.py
K=../../local-runs/fork3-v12-2026-12-16/checkout/agent.py
S=$D/agent.py
SHA=$(sha256sum "$S" | cut -d' ' -f1)
python3 -IB "$B/compare.py" "$S"
python3 -IB "$G/build.py" "$P" "$D/base/agent.py" --stage neutral
python3 -IB "$A/local.py" "$T" "$K" "$D/base/agent.py" "$S"
python3 -IB "$B/shared_checks.py" "$T" "$P" "$S" > "$D/v13-shared.json"
python3 -IB "$B/inventory.py" "$P" "$D/base/agent.py" "$S" > "$D/v13-inventory.json"
python3 -IB "$G/verify.py" "$P" "$D/base/agent.py" "$S" > "$D/verification.json"
python3 -IB "$G/cold.py" "$S" "$SHA" > "$D/cold.json"
python3 -IB "$M/receipts/check.py" "$S" "$SHA" > "$D/receipts.json"
python3 -IB "$G/amount-tests/check.py" "$S" "$SHA" > "$D/amount.json"
python3 -IB "$G/basket-tests/check.py" "$S" "$SHA" > "$D/basket.json"
python3 -IB "$G/duty-tests/check.py" "$S" "$SHA" --out "$D/duty-full.json" > "$D/duty.json"
python3 -IB "$G/entries.py" "$P" "$S" > "$D/methods.json"
python3 -IB "$G/stages.py" "$P" > "$D/stages.json"
```

The v13 no-read reader retains its original field name `v13` for the tested digest. It contains the v14 hash here. The v13 public launcher preserves nonzero reader exits for review. The [summary](out/summary.json) compares those exits and earlier disagreements directly. No timing or mock cost is a live price estimate.

## Recorded responses and independent readers

Use `python3 -IB "$H/history.py" "$S" replay archived trace --jobs 5` for the completed historical panels. Run `suite` and `audit` individually with the same launcher. Retain the raw failure from each. Use `python3 -IB "$A/suite.py" "$S" > "$D/partial.json"` for the available subset. The [observer instructions](audit/README.md) describe the separate adapted audit and its parity check. Preserve all original assertions. The [independent public reviewer](independent/README.md) used hash-specific public evidence. The separate operator supplied approved totals and paired transitions only.

When the raw and adapted outputs are present, run `python3 -IB "$G/report.py" "$D" /tmp/oro-f3v13/pin "$D"` with the second argument replaced by the corresponding v13 evidence directory if needed. The reporter expects the controls and held outcome for this exact digest. The frozen agent can be checked without any temporary files via `python3 -IB "$G/check_freeze.py"`.
