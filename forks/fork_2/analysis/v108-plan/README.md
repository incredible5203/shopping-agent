# Reproduce the fork_2 v107 analysis and v108 decision

[Freeze](../../freeze-agent-v107-Codex-2026-12-22.md) · [Test design](design-Codex.md) · [Diagnosis](review-Codex.md) · [Selected scope](../../update-plan-agent-v108-Codex-2026-12-22.md)

Run from `private/oro` with Python 3.12 and assertions enabled. Use the same checkout and archived controls. All trial programs run under a temporary directory. They leave the source, distribution and version files unchanged. No wallet, online service or new model request is needed.

## Check archived evidence

The decision program reconstructs the source in memory. It verifies the local rename, changed methods, trial digests, individual paired outcomes, repeated cases, original test expectations and the file inventory. Supply `--installed` only while the working and distribution files still equal v107. The compressed records contain JSON or tab-separated rows as indicated in each filename.

```bash
set -eu
a=forks/fork_2/analysis
d=$a/v108-plan
python3 -IB "$a/v107-build/verify-Codex.py" --frozen
python3 -IB "$d/decision-Codex.py"
for step in index profile routes
do
  python3 -IB "$d/$step-Codex.py" --check
done
for step in transition timing repeat branches causes objections gates
do
  python3 -IB "$d/$step-Codex.py"
done
python3 -IB "$d/gates-Codex.py" --close
for name in sample combined selected final closing-words
do
  python3 -IB "$d/dialogue-Codex.py" "$name"
done
for mode in '' --stop --bound --close
do
  python3 -IB "$d/price-Codex.py" $mode
done
for mode in '' --audit --close
do
  python3 -IB "$d/holdout-Codex.py" $mode
done
```

Look up a specific field with `python3 -IB "$d/index-Codex.py" Loom.pay_term`. Use `--flow` with the exact scope name for the bytecode analysis. The profile covers observed visits and the index also contains code that these visits do not reach. Measured counts of repeated cache reads may differ. The repeat check limits that difference to the three recorded owner lookup sites.

## Regenerate in a disposable checkout

Regeneration writes local evidence, so use a separate checkout with the same retained data. The `both` treatment is the initial combined proposal. The additional wording panel exposed gaps. The `guard` treatment covers negative commands and questions, but still consumes extra requests. The final choice is `close`. The cost of the new terminal signal is measured separately in `end`. The program names are confined to the harness.

```bash
set -eu
a=forks/fork_2/analysis
d=$a/v108-plan
q=$(mktemp -d)
u=$q/study
mkdir -p "$q/repeat" "$q/final-arm/arms"
python3 -IB "$d/profile-Codex.py"
python3 -IB "$d/profile-Codex.py" --repeat "$q/repeat"
python3 -IB "$d/repeat-Codex.py" "$q/repeat" --capture
for name in index ledger first routes
do
  python3 -IB "$d/$name-Codex.py"
done
python3 -IB "$d/transition-Codex.py" --capture
python3 -IB "$d/timing-Codex.py" --capture
for name in trials stop recheck refusal
do
  python3 -IB "$d/$name-Codex.py" "$u"
done
python3 -IB "$d/dialogue-Codex.py" sample "$u" base107 pause short cap preference joint allthree waiver
python3 -IB "$d/dialogue-Codex.py" combined "$u" base107 minimal preference wide bundle
python3 -IB "$d/dialogue-Codex.py" selected "$u" base107 live stop fast both
python3 -IB "$d/dialogue-Codex.py" final "$u" base107 phrase scope speech safe guard
python3 -IB "$d/dialogue-Codex.py" closing-words "$u" base107 end close
python3 -IB "$d/price-Codex.py" "$u" base107 cap wide joint
python3 -IB "$d/price-Codex.py" "$u" base107 stop fast both --stop
python3 -IB "$d/price-Codex.py" "$u" base107 phrase deny ask scope speech safe guard --bound
python3 -IB "$d/price-Codex.py" "$u" base107 end guard close --close
for mode in '' --audit --close
do
  python3 -IB "$d/holdout-Codex.py" "$u" $mode
done
for name in causes branches objections
do
  python3 -IB "$d/$name-Codex.py" "$u"
done
for arm in both guard close
do
  python3 -IB "$d/screen-Codex.py" "$u" "$arm"
done
cp "$u/meta.json" "$q/final-arm/"
cp "$u/arms/close.py" "$q/final-arm/arms/"
records=${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid
for arm in both close
do
  test "$arm" = close && v=$q/final-arm || v=$u
  test "$arm" = close && flag=--close || flag=
  python3 -IB "$d/full-Codex.py" "$u" "$arm"
  for name in retained legacy sellers
  do
    python3 -IB "$d/retention-Codex.py" "$v" "$name" --capture $flag
  done
  bash "$a/v74-plan/retain-Codex.sh" "$v" "$arm" team build
  python3 -IB "$d/compat-Codex.py" "$v" "$records" $flag
  python3 -IB "$d/gates-Codex.py" "$v" --capture $flag
done
python3 -IB "$d/decision-Codex.py" --capture
```

The retained worker modules use their original algorithms and path context, with independent module names so the process pool can locate each function. The first retention attempt shared a path variable with the imported fixture. A later attempt lacked an importable worker name. Both issues were corrected and the affected suites rerun. The shop comparison checks the eight expected gains individually against the separately collected agent observations. Its first reporting check rejected every difference, including those gains. The corrected check rejects any additional difference. The compatibility adapter maps two old page-test references to the pinned source’s current serializer. It changes no agent code or expected result. The builder may see a larger comparison set in a later checkout.

The price studies execute `agent_main` with scripted local responses. Conversation studies drive the retained buyer and seller harnesses. Recorded model traffic is confined to its matching historical requests. These are separate evidence types. The cost columns count calls, simulated proposals or recorded requests according to the panel. They do not measure paid cost or new race performance.
