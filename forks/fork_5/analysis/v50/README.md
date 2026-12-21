# fork_5 v50 release verification

[Numbered code](../../agent_v50.py) · [Frozen record](../../agent_v50.json) · [Race 60 decision](../../update-plan-agent-v50-after-race60-Codex-2026-12-21.md) · [Original experiment](../v50-race60/README.md) · [Source checks](source.json)

The release measures **898,258 UTF-8 bytes**, SHA-256 `d08a301f81d3b2baf0de9ceb72dcec2aa9645e593fa029877416ab2298be16f2`. The strict limit leaves 1,741 usable bytes, or 1,652 with the historical 89-byte instrumentation. [Verification](verify.py) checks the source, distribution, numbered file, build commit, all 50 earlier release pairs and the unchanged decision inputs. The release has no paid run or submission. The last user-reported submission remains [v45, jasmine v3](../../../../notes/submissions/fork5-v45-ridge-hot1-2026-12-20/README.md). Its public main-race record has zero recorded actions in 180 runs. The exact startup failure is unknown.

## Why the originally selected bytes failed review

| Stage | Finding and decision |
|---|---|
| Baseline | [v49](../../agent_v49.json) has 899,114 bytes. The [planning commit](../../update-plan-agent-v50-after-race60-Codex-2026-12-21.md) is `2fb4dc61ac9203ef9d0e5794967d8c42086bf258`. [pin50.py](pin50.py) feeds its generator the original v49 bytes in isolation. |
| First working trial | `d9aced506b937cc09cda420bd6a00e1f12f01348` installed CNDRIVK exactly. This passed the 774 planned episodes. The [historical record](legacy50-rejected.json) shows that the incomplete-role hold also lost an already directed purchase and a safe refusal. The notice rule blocked six valid dispatches after delivery. Additional request and reply probes sent 26 orders against outstanding instructions. Reject this trial. |
| Second working trial | `f3145db1578e2b73b54ad640070778b57c5df90c` restored the independently proved paths and protected against more missed instructions. A rule for “check … with me” also caught “Please check my glaze preference with me” after the preference was delivered. This lost 24 of 72 correct long product runs, across all three product families. Two unconditional waiver forms still prevented four orders across the two stores. [Second-trial replay](wording50.py) · [full results](wording.json.xz). |
| Release | `229fdb70f446acbac9081e6ae39fc424a88d3d9e` narrows this check to transaction subjects, including the price, cart, shipping or seller. It ignores two complete waiver clauses only for the test of a missed approval request. The original request, active duties, checkout checks and approval expiry still apply. The 24 product losses and four waiver holds are recovered. |

[correction50.py](correction50.py) generates these alternatives. Layout changes preserve the parsed trees and compiled constants, instructions, exceptions and closures. The initial Runtime change preserves 2,040 compiled units. The additional indentation adjustment from CartGate through Ending preserves all 2,043 units of the first trial. No prompt or model configuration changed. The evidence below uses the final physical files. Checkpoints from the stopped intermediate suites are excluded.

## Five changed functions

1. [Request.closing_pair](../../agent_v50.py#L2797) separates an anchored closing phrase from a complete order or refusal. It also recognizes explicit “by ordering the cart” versus “without an order” and corroborated refusal names ending in “now”. New paths require two independently supported directions, unique names, closed schemas, no parameters, no conflicting use and no supplied arguments. The reader proposes roles. Code checks them, repairs supported reversals, marks the extended path and requires a cart recheck where applicable.
2. [Request.split_ends](../../agent_v50.py#L2871) places otherwise exposed terminal names into `unassigned_end`. P restores an existing buy binding only if the two declared actions independently prove it. It restores an existing refusal after removing a preview only with a unique, directionally supported empty declaration. It creates no missing role. [Three historical cases, 120 fresh injections and 36 schema tests per variant](solo50-summary.json) · [paired evidence](solo50.json.xz). In the 120, slot one can also be a preview or conflict. Slot-one sends fall from 36 to zero. The 12 sends in the release are refusals.
3. [Runtime.dispatch_issue](../../agent_v50.py#L2141) holds extended orders when the brief missed approval, notification, price confirmation, cancellation or a required first contact. N lets a single recognized total report proceed to the normal signature and duty checks if the amount was reported. It confers no approval. W narrows the request guard as above. The existing pending, fee, availability, budget, cancellation and signature checks retain authority.
4. [Request.explicit_duties](../../agent_v50.py#L2536) covers additional no-question and no-message forms on these paths. A combines this with request-side protection before payment. [Runtime.act](../../agent_v50.py#L2199) retains the enforcement point for ordinary and emergency calls.
5. [Runtime.note_seen](../../agent_v50.py#L2321) checks delivered replies in separate clauses for renewed holds and stops after the shopper's product answer. L marks a late condition unresolved or closes further contact. This is conservative. A valid new authorization may still require a later recovery mechanism.

## Controlled evidence

| Check | Findings and limits |
|---|---|
| [Transfer panel](../v50-race60/formats.csv) · [paired cases](../v50-race60/cases.csv) | [Source](agent-transfer.json) and [distribution](dist-transfer.json) each reproduce the selected trial exactly. Of 774 overlapping sessions, first accepted actions grow from 345 to 747, confirmed endings from 285 to 687, and passes from 136 to 325. All previously active action sequences are preserved. The 402 additional completions yield 149 correct purchases, 40 justified refusals and 213 failed refusals. Final totals are 261 correct orders, zero wrong orders, 64 justified refusals, 362 failed refusals and 87 open sessions. The 90 shared-tool records remain unchanged. The panel repeats 23 designs with three scripted reading modes. Its labels cannot determine live performance. |
| [Role, schema and instruction probes](../v50-race60/safety.csv) | Each physical file matches 80 forced role tests, 144 declaration checks and 72 missed-instruction tests. With the forced empty cart, order calls fall from 18 to zero. These count attempted sends to a mock. Each file also matches 12 fresh-module sessions, 52 interleaved visits and 144 product sessions. The 72 ten-step cases decline without asking. All 72 thirty-step cases obtain a preference and buy correctly. |
| [Further shopper instructions](duties.csv) | Two separate-tool interfaces each see 20 new request clauses and 9 later replies. Of 44 order-hold cases, the first trial orders in 26. Request-side protection with W leaves six, L alone leaves 20, and the final combination leaves zero. Contacts on the four opening bans fall from 12 to zero. A later stop permits the first question and suppresses further questions. All 14 other controls still allow an order in the release, including four restored waivers. These small English fixtures cannot guarantee coverage of arbitrary instructions. |
| [Independent declarations and faults](challenge.json) | [challenge50.py](challenge50.py) exercises 286 sessions, 13 designs × two readers × eleven variants, plus 12 fault sessions. The five positive forms each preserve 16 correct orders, two correct refusals and eight failed refusals. The six unsupported forms send nothing. A rejected first call produces zero accepted steps. Rejected, malformed and pending endings are sent once. In 72 constructed emergency states there are ten refusals and no purchases. Two cursor probes permit only the one explicitly granted 3 USD charge. |
| [Inherited panel differences](suite50-changes.csv) | [Source](agent-panels.json) and [distribution](dist-panels.json) each cover 91 groups and 35,730 rows. Of those, 35,642 are identical to v49. The first divergence in all 88 changes is the directional pair rule, after identical initial requests and responses. Removing only that rule reproduces all 186 rows of the four affected groups and their traces. The 88 yield 19 correct purchases, 13 correct refusals, 55 failed refusals and one open stale-approval case. These include deliberate invalid-approval tests. Simulated model calls increase from 194 to 1,563 on those rows, with 1,516 store steps and 206 messages. [Full paired traces](suite50-differences.json.xz). |
| Broader risk | The unchanged [hard catalog panel](../v49-plan/catalog.csv) still has 360 wrong orders among 1,680 trials. The 774-session zero does not generalize to this panel. Approval recovery, missed questions, product evidence, ambiguous shared tools and unnecessary refusals need further work. |

## Historical and build checks

[Source history](agent-tests.json) · [Distribution history](dist-tests.json) · [Differences](legacy50delta.py) · [Nested continuation](legacy50tail.py) · [Verification rules](legacy50checks.py)

Both independent executions agree on all 243 group records. Of 241 ordinary groups, 210 match exactly and 17 differ only by source location. The 14 remaining strict differences include nine inherited exceptions and five reviewed changes with no lost order or refusal. The other two groups check the source comparison and 32 nested history records. The strict stops are retained. The source probe depends on the old indentation. Relocating it gives 34 of 34 cases. Separate continuation checks cover 1,079 decisions and 64 conditions. Across 54 path traces the verifier matches 132 unchanged line references, 1,146 shifted by nine and 957 shifted by 53, including 13 visits to the new guard before the original check. The five changed groups cover claim-only aliases, the cancellation diagnostic, notice-time basket checks, fee and malformed-receipt helper counts and an extra delivered-answer check. The original strict failures remain visible in the ledgers.

All 144 private offline tests passed. The [model-list snapshot](allowlist.json) from the [public provider list](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) includes all three model IDs among 63 entries. The per-episode ceiling remains 0.048855. The [shared gate](gates.json) and [input hashes](gate-inputs.json) cover 174 comparisons, with worst unpublished structural and prompt Jaccards of 0.37989 and 0.79613. The [separate comparison](audit.json) covers 570 paths and 548 distinct peer programs. All 1,138 definitions remain reachable. No new private function or paragraph match, identity finding or unparsed peer was accepted. [Additional copies](peer-copies.json) require identical bytes to a previously measured distribution.

## Reproduction

Use an isolated checkout of this release from private/oro, with Python 3.12 and assertions enabled. Use a fresh temporary directory for independent replay. The scripts use local scripted model responses. No archived competitor is executed. Do not overwrite any frozen record.

```sh
set -e
P=forks/fork_5/analysis/v50
python3 -IB "$P/verify.py"
T="$(mktemp -d)"
LAB="$T/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$LAB"
for F in agent.py dist/agent.py
do
    python3 -IB "$P/transfer50.py" "$F" "$LAB"
    python3 -IB "$P/challenge50.py" "$F" "$LAB"
    python3 -IB "$P/exercise50.py" "$F" --checkpoint "$T/history"
    python3 -IB "$P/panels50.py" "$F" "$LAB" "$T/panels"
done
python3 -IB "$P/duties50.py" "$LAB"
python3 -IB "$P/wording50.py" "$LAB"
python3 -IB "$P/solo50.py" "$LAB"
python3 -IB "$P/suite50.py" "$LAB"
python3 -IB "$P/verify.py"
python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```

The release builder runs `source`, `audit`, `gates` and `copies` before the final live inventory check. Its `freeze` command is a one-time operation on a committed build. The default verifier checks the recorded build after other forks advance. Use `--live` only with the corresponding peer inventory.
