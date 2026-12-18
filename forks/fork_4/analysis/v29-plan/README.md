# Offline v29 decision evidence · December 18, 2026

[Decision and rollback gates](../../update-plan-agent-v29-2026-12-18.md) · [Frozen control](../../agent_v28.json) · [Trial manifest and results](out/verified.json)

`KVFRCAQ` is a disposable candidate built from commit `328b968c628b1f4b8fa84424a1e4badc6107b1f5`. The [builder](candidate29.py) writes trial agents under `/tmp/oro-f4-v1/v29-plan`. The common gate uses a temporary path under this analysis directory. Neither operation installs the candidate. No paid inference or submission is part of these scripts.

## Experiments and interpretation

| Driver | What it establishes |
| --- | --- |
| [Layout](layout29.py) and [dependency index](out/anatomy.json) | K changes horizontal spacing. Compare token text, lines and compiled behavior, with an inverted guard as a negative control. The graph records methods, readers and writers before and after the combined change. |
| [Paired cases](study29.py) and [independent stores](stores29.py) | Each family runs in its own interpreter. `base.rows` contains the entire v28 result. Overlay the selected arm's `changes` by task key to reconstruct all trial rows. Each result includes source SHA-256, canonical row digest, action changes and separate gains and losses. Compare wire commands even when a score is unavailable. |
| [Chain](chain29.py) and [refusal costs](denial29.py) | Change the first or second group at the buffering boundary. Compare every changed fresh refusal to the actual v28 direct denial sequence, including requests, cost and terminal action. |
| [Matrix](matrix29.py) | Rerun 50 v28 and trial pairs against the [previously selected digests](../v28-plan/out/final-panels85.json). Preserve the 35 earlier drivers with their original references. [The result](out/matrix85.json) stores remaining adverse keys by family. |
| [Retained controls](retained29.py) and [common controls](controls29.py) | Keep original expectations, old challenge arms and actual historical control bytes. Only the selected input is substituted in older comparisons. The v28 and v29 transport, cart, status-contract and timing comparisons use the new pair. [Static](out/static.json) and [shared](out/gate.json) checks use the disposable bytes. |
| [Recovery](recovery29.py) | Use [the v26 paid task labels](../v26-eval/paired.csv) and copies of the local store. Recreate actions up to the final decision. Compare only previously seen unread products, leave the original cart untouched and score a proposed basket separately under hypothetical approval. No inference suffix is reused. |

The initial files have no prefix. `q-` repeats confirmation cases with the positive evidence requirement. `chosen-` repeats all 17 families using the final selection. The arms are local to this study. Older retained drivers keep their original names and meanings. K is layout, V scoped withdrawal, W broad withdrawal, F fabric, R consecutive validated reads, D unrestricted gap, L inferred gap after failure, C rejected-group confirmation, A accepted-group confirmation, U unrestricted confirmation and Q positive basket evidence. E removes the end exception, H checks feasibility and B attempts a deterministic notice. X handles a late transport marker and Y a wider payment status. The combinations with X, B or without required Q are rejected.

Use [joint](out/chosen-joint.json), [cross](out/chosen-cross.json) and [independent confirmation](out/chosen-fresh-confirmation.json) together. The joint family has graded and ungraded observations. The latter include four changed wires, each withholding an unsupported question. The confirmation family separates adverse attempts from unverified orders. In [settlement](out/fresh-settlement.json) `new_exit` counts all forbidden exits for that arm, including baseline violations. Compare changes against `base` to find incremental harm. In [ending](out/fresh-ending.json) completion without demonstrated delivery is an adverse result even if the simulator ends. No totals from these overlapping tests are added to the [paid score](../v26-eval/README.md).

## Original failures and preservation

* [The prefix](out/prefix.json) retains 13/15 original keys. The strict assertion still rejects `approval` and `events_digest`. [The earlier permission rows](out/earlier.json) preserve four completed refusals and two blocked seeded attempts without completion credit. [Two event reasons](out/events.json) also differ from the old reference. All differences exactly match the [v28 audit](../v28-plan/README.md).
* Of 35 inherited drivers, 29 match their original normalized results. `extended22`, `intersections`, `permission22` and `scope22` retain the v28 differences. The original `challenge` (153) and `payment15` (578) assertions still fail. Their observed hashes match v28 exactly. [The matrix driver](matrix29.py) accepts only the expected assertion site, selected arm, hash and count. [Verification](verify.py) checks the full saved differences and every paired digest.
* [Older histories](out/history.json) retain 65/74 exact including 40 credited orders and four credited declines. The remaining nine stop before reusing a changed model request. The [accepted-group](out/accepted.json) and [rejected-group](out/coverage.json) reconstructions on 540 different task prefixes use a seeded local runtime. They do not reconstruct the original model plan. [Cart ownership](out/carts.json) and [read-only alternatives](out/recovery.json) are separate measurements.
* The runner explicitly loads the v28 physical driver by filename to avoid an older module of the same name. The selected trial is injected for source identity as well as file loading in the historical scope driver. Failed setup attempts are excluded. Results require positive control hashes and successful reruns.

## Reproduction

Run at the planning commit from the private repository. The saved audit needs the pinned Git history and tracked evidence. It regenerates the trial, recompares the saved row overlays and checks the manifest, original failures, eligibility groups, costs and hashes without contacting a store.

```bash
set -euo pipefail
z=forks/fork_4/analysis/v29-plan
bash -n "$z/reproduce.sh"
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
```

For full regeneration use a disposable checkout with the same local simulation fixtures, peer inventory and older recordings available. Run `bash forks/fork_4/analysis/v29-plan/reproduce.sh` there. Its optional argument is the old recording directory, defaulting to `../../local-runs/fork4-v2-2026-12-17/paid`. The [script](reproduce.sh) replaces the saved experiment outputs. Shared peers and timings can change. Run one regeneration at a time because temporary filenames are shared. The plan does not authorize a live run or a release.
