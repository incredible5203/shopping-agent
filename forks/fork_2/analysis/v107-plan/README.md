# Reproduce the fork_2 v106 review and v107 decision

[Freeze](../../freeze-agent-v106-Codex-2026-12-22.md) · [Initial test design](design-Codex.md) · [Diagnosis and coverage](review-Codex.md) · [Decision](../../update-plan-agent-v107-Codex-2026-12-22.md)

Use Python 3.12 with assertions enabled from `private/oro`. These programs operate on local fixtures and recorded observations. No network request, inference key, wallet or submission is needed. The trial sources live in a temporary directory. They are never installed. A visit belongs to one or more panels. Compare results inside a panel only.

## Check the records

The decision check reconstructs the disposable sources in memory, verifies the source boundary, checks the evidence hashes and adjudicates changed payments. Add `--installed` while the working and distribution files both contain v106. The other checks reconstruct the indices and rescore individual records.

```bash
set -eu
a=forks/fork_2/analysis
d=$a/v107-plan
python3 -IB "$d/decision-Codex.py"
python3 -IB "$d/index-Codex.py" --check
python3 -IB "$d/profile-Codex.py" --check
python3 -IB "$d/routes-Codex.py" --check
for step in repeat transition timing fees branches path prior retained negative wording gates
do
  python3 -IB "$d/$step-Codex.py"
done
python3 -IB "$d/wording-Codex.py" --chain
for setname in contrast extended sequence
do
  python3 -IB "$d/experiment-Codex.py" "$setname"
done
```

[Functions](functions-Codex.tsv), [variables](variables-Codex.tsv.xz), [fields](state-Codex.tsv) and [checked reads](conditional-Codex.tsv) use frozen line numbers. [First errors](ledger-Codex.tsv), [timing](timing-Codex.tsv) and [paired state traces](path-Codex.tsv) show why a final receipt alone is insufficient. The compressed records are XZ-compressed JSON unless marked TSV. The sequence archive stores the inputs, the control and changes from the control by arm, group and key. Unchanged keys inherit their control observation. Earlier v106-build and v106-plan records remain required to recover long historical panels.

## Regenerate in an isolated checkout

These commands intentionally rewrite evidence in this directory. Use a disposable checkout of this commit and a fresh scratch directory. The profile may vary in internal catalog lookup counts. Keep both runs and investigate any additional site or transition changes. The test scripts use earlier builders by relative path. The historical independent checks need the existing private offline v24 records. Set `ARCHIVES` to their parent when the default path differs.

```bash
set -eu
a=forks/fork_2/analysis
d=$a/v107-plan
q=$(mktemp -d)
mkdir -p "$q/repeat" "$q/carry/arms"
python3 -IB "$d/profile-Codex.py"
python3 -IB "$d/profile-Codex.py" --repeat "$q/repeat"
python3 -IB "$d/repeat-Codex.py" "$q/repeat" --capture
for step in index ledger first routes
do
  python3 -IB "$d/$step-Codex.py"
done
python3 -IB "$d/transition-Codex.py" --capture
python3 -IB "$d/timing-Codex.py" --capture
python3 -IB "$d/trials-Codex.py" "$q/test"
python3 -IB "$d/experiment-Codex.py" contrast "$q/test"
python3 -IB "$d/experiment-Codex.py" extended "$q/test" base106 reply last joint
python3 -IB "$d/fees-Codex.py" "$q/test"
python3 -IB "$d/branches-Codex.py" "$q/test"
python3 -IB "$d/sequence-Codex.py" "$q/test"
python3 -IB "$d/experiment-Codex.py" sequence "$q/test" base106 reply neutral chain
python3 -IB "$d/path-Codex.py" "$q/test" base106 reply last chain
python3 -IB "$d/negative-Codex.py" "$q/test" base106 reply neutral chain
python3 -IB "$d/wording-Codex.py" "$q/test"
python3 -IB "$d/wording-Codex.py" "$q/test" --chain
python3 -IB "$d/prior-Codex.py" "$q/test"
cp "$q/test/meta.json" "$q/carry/"
cp "$q/test/arms/chain.py" "$q/carry/arms/"
python3 -IB "$d/retained-Codex.py" "$q/carry"
for step in screen full
do
  python3 -IB "$d/$step-Codex.py" "$q/test" reply
  python3 -IB "$d/$step-Codex.py" "$q/carry" chain
done
for step in legacy sellers
do
  python3 -IB "$d/$step-Codex.py" "$q/test" --capture
  python3 -IB "$d/alternative-Codex.py" "$step" "$q/carry" --capture
done
records=${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid
bash "$a/v74-plan/retain-Codex.sh" "$q/test" reply team build
bash "$a/v74-plan/retain-Codex.sh" "$q/carry" chain team build
python3 -IB "$d/compat-Codex.py" "$q/test" "$records"
echo gates >> "$q/test/ok"
python3 -IB "$d/alternative-Codex.py" compat "$q/carry" "$records"
echo gates >> "$q/carry/ok"
python3 -IB "$d/gates-Codex.py" "$q/test" "$q/carry" --capture
python3 -IB "$d/decision-Codex.py" --capture
```

The compatibility adapter resolves two older page-test references to the renamed private serializer on a digest-pinned trial. It leaves the original expectations and source untouched. Five historical suites are still partial. The [reply-only checks](gates-reply-Codex.json) and [combined checks](gates-chain-Codex.json) record those results separately from the current checks. The number of comparison sources can increase as new versions enter the repository.
