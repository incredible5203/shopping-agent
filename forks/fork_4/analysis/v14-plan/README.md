# Offline evidence for the fork_4 v14 decision

[Plan and thresholds](../../update-plan-agent-v14-2026-12-18.md) · [Frozen control](../../agent_v13.json) · [Machine checks](out/verified.json) · [Source index](out/anatomy14.json)

**The only selected trial is DKATVRHL**, 857,045 bytes, SHA-256 `7c24ce08f72cc7987f66f6e6f1fd25d51233b44658a041c6b98790b25e200654`. These scripts generate private temporary Python files from v13 at `c1376095a243d3b2492145590bbf4e4775344099`. They do not update a production path or version record. No paid run, remote call, submission or release is part of the experiments.

## Reading the evidence

| Question | Experiment | Evidence |
|---|---|---|
| Which definitions, callers and state change? | [composer](candidate14.py), [index](anatomy14.py) | [before and after](out/anatomy14.json), with class bases and affected method and field references |
| When can a first purchase or repeat be wrong? | [D, K and A](approval/README.md) | [isolated and combined](approval/approval.json), [adverse alternatives](approval/alternatives.json), [final pairs](approval/comparison.json), [older objects](approval/replay.json) |
| When would a decline cause harm? | [T, V and R](receipt/README.md) | [four panels](receipt/comparison.json) including the full-stop and premature-stop counterexamples, [v13 ending controls](receipt/retained.json) |
| What survives an edit or a delayed step? | [H and L](transfer/README.md) | [820 new histories, 4,302 focused and 6,831 broader checks](transfer/aggregate.json) |
| Which shapes do the guards actually reach? | [scope](scope14.py), [widening trial](widen14.py), [recorded callers](reach14.py) | [288 controlled histories](out/scope14.json), [108 five-tool variants per arm](out/widen14.json), [interface](out/interface.json), [recorded prefixes](out/reach14.json) |
| Why does a reserved message create new failure modes? | [reservation](choice14.py), [topic and amount](topic14.py) | [29 + 71 + 13 checks and historical replay](out/choice14.json), [36 crossed cases and original 29](out/topic14.json) |
| Were other outcomes preserved? | [standard controls](controls14.py), [retained experiments](recheck14.py) | [selected](out/DKATVRHL.json), [rejected](out/DKBVHL.json), [history](out/history-DKATVRHL.json), [authority](out/authority.json), [stock](out/supply.json), [replacement](out/reversal.json), [406](out/prior.json), [153](out/intersections.json), [billing and dispatch](out/replay.json) |
| What is the cost of the new checks? | [shared gate](out/gate-DKATVRHL.json), [static reach and team comparisons](out/originality-DKATVRHL.json) | [paired 21-case timing](out/timing.json), second paired result in the selected control report |

Input histories overlap across sets. Never add their outcome counts or extrapolate a main-race score. The central shop scripts call the ordinary entry point with deterministic replies. Some independent continuations deliberately propose a next action through the live dispatcher. These are reachability tests. No blocked proposal or withheld decline earns purchase credit. Recorded replies stop at the first differing request. Published control data in this directory contain synthetic messages, aggregate counts and hashes. The recorded transcripts, independently locked cases and independent drivers remain outside Git. Their reports can be checked for identity and consistency here. Regenerating them needs the protected originals.

## Trial identities and exclusions

The [composer](candidate14.py) does one checked factoring of the first-delivery branch and then applies [approval](approval/approval14.py), [exit](receipt/exit14.py) and [carry](transfer/carry14.py) edits in that order. R is an extension of V. The first H lacked the customer allowance recheck. The current composer names this earlier behavior X. The archived root control labeled `DKBVHL` corresponds to `DKBVXL`, digest `370fbbf391d7470da5055efc0c62c44cc865dbd2d2dabae52ec0435c56e2d0d9`. The early static report labeled `DKATVHL` corresponds to `DKATVXL`, digest `3851c5dcdf352a5d92f21627dcc743fba04341a89edfb5f1dacb3129f08c275f`. Use the digest to disambiguate earlier labels. When H changed, incomplete scans and comparisons of the superseded temporary file failed their byte pin and were discarded. Every final control ran under the distinct `DKATVRHL` path.

The older exact instruction trace required all method counts to stay identical. It detected a pure `simple_view` read in the new A path. [The v14 harness](controls14.py) independently verifies A and the combined arm against the original trace. It permits exactly one additional read in each of ordinary/3, ordinary/4 and ordinary/8, verifies all other fields and checks all 16 post-attempt rows unchanged. The earlier guard remains intact in its own folder.

## Local reproduction

Run from the private repository at this revision with CPython 3.12 and enabled assertions. The default verification reads the frozen pair, the pinned local public interface and stored evidence. It executes no public archive. The verification expects the working pair to be v13. After later implementation, run it from an isolated export of the planning revision alongside the same public checkout.

```bash
set -eo pipefail
f=forks/fork_4
g=$f/analysis/v14-plan
arm=DKATVRHL
paid=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$g/verify.py" | cmp - "$g/out/verified.json"
python3 -IB "$g/candidate14.py" base DKBVXL DKATVXL DKA TVR HL "$arm"
python3 -IB "$g/anatomy14.py" | cmp - "$g/out/anatomy14.json"
for test in scope14 widen14 topic14
do
  python3 -IB "$g/$test.py" | cmp - "$g/out/$test.json"
done
```

The following additional commands read already recorded local calls. The retained checks use the same local fixtures as the v13 build. They create disposable results under `/tmp/oro-f4-v1/v14-plan`. Run one producer per named file at a time. Review timing and scheduling variation separately.

```bash
for test in reach14 choice14
do
  python3 -IB "$g/$test.py" "$paid" | cmp - "$g/out/$test.json"
done
for test in prior intersections interface replay authority supply reversal
do
  python3 -IB "$g/recheck14.py" "$test" "$paid" | cmp - "$g/out/$test.json"
done
python3 -IB "$g/recheck14.py" timing "$paid"
for test in panels prefixes matrix interactions decisions limits trace history collect scan
do
  python3 -IB "$g/controls14.py" "$arm" "$test" "$paid"
done
python3 -IB "$f/analysis/v1-build/originality.py" "/tmp/oro-f4-v1/v14-plan/$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
  python3 -IB "$g/controls14.py" "$arm" static
```

The frozen v13 gate retains its 408 comparisons. The candidate gate found 409 after another line added a versioned peer. The local originality survey was repeated against that inventory and covers 99 records with 85 distinct hashes. A current scan must review new peers and the underlying findings. A count change alone cannot establish a regression.
