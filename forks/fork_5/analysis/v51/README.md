# fork_5 v51 verification · 2026-12-21

[Decision and prior controls](../../update-plan-agent-v51-Codex-2026-12-21.md) · [Frozen source](../../agent_v51.py) · [Manifest](../../agent_v51.json) · [Verifier](verify.py)

The 898,792-byte source and distribution match the reviewed MEF candidate in [source.json](source.json). SHA-256 is `1b421fc45aa15f6e573baecb15a74a84614dc8f204d5203ad82919f9bda417b3`. The strict limit leaves 1,207 usable bytes, or 1,118 with an 89-byte reserve. There was no paid evaluation or submission. All outcomes below come from controlled offline inputs. They cannot establish a change in race score.

## Changes and consequences

- M in [Request.split_ends](../../agent_v51.py#L2926) marks a shared tool with two explicit ending directions as unassigned if the two roles do not both point to it. Otherwise a generic call can order with the terminal flag false and bypass [Runtime.dispatch_issue](../../agent_v51.py#L2141). This check never invents a direction or grants permission.
- E and F in [Interview.hear_answer](../../agent_v51.py#L8401) allow a narrowly independent existing field with an empty reading and recognize a direct final correction such as “Not cotton. My fabric must be canvas.” The original item, answer, field, alternative and conflict checks constrain the correction. No model, prompt, fee or action limit changed.

| Paired evidence | Outcomes and costs |
|---|---|
| [Shared tools](../v51-plan/shared.md) • [Agent](agent-shared.json) • [Distribution](dist-shared.json) | Supported cases preserve 32 successes among 69. Of 100 mixed maps, 42 exposed attempts fall to zero. Another 24 recognized descriptions are protected. Twelve unrelated tools retain their behavior. A further 24 unfamiliar descriptions remain exposed. Forced purchases in 14 polarity probes fall from four to zero. In 144 older shared sessions, all 72 short runs still order incorrectly and all 72 long runs order correctly. |
| [Corrections](../v51-plan/factor.csv) • [Agent](agent-dialogue.json) • [Distribution](dist-dialogue.json) | Of 304 cases, hits rise from 160 to 224 with 64 gains, no losses and unchanged contact counts. Forty-eight retained hits take two or four more steps. In 72 constrained cases hits rise from 46 to 66. Forty adverse cases stay unchanged. |
| [Combined cases](../v51-plan/combined.csv) | In 192 paired runs, supported shared and separate tools improve from 36 to 56 and 32 to 52 hits. With both roles omitted, 64 unguarded purchases fall to zero. This removes 28 wrong purchases and 36 merchandise hits. All 64 remain open. Proposals increase from 64 to 1,672. Simulated spend rises from $0.548530 to $2.557380 total, peaking at $0.040500 per case against $0.048855. The lost hits and extra resources remain real limitations. |
| [Transfer](../v51-plan/routes.csv) • [Agent](agent-transfer.json) • [Distribution](dist-transfer.json) | Both runs retain all 774 v50 outcomes, comprising 261 correct orders, 64 correct refusals, 362 failed refusals and 87 open sessions. The same replay checks 80 role maps, 144 schemas, 72 missed duties, 12 isolated and 52 interleaved visits, 144 product sessions, 58 additional instructions, 298 adverse or fault cases, 72 emergency states and two cursor probes. Repeated designs and overlapping panels must be counted separately. |
| [91 groups](agent-panels.json) • [Distribution](dist-panels.json) • [56 differences](suite51-changes.csv) • [Single edits](suite51-arms.json) | Per file, 35,674 of 35,730 rows are unchanged. Each divergence starts with E in `hear_answer` after matching reader requests. Among 32 changed scored orders, 16 improve and 16 stay correct. Eight unscored orders and twelve state checks improve. Four visit records repeat a corrected design. All 40 changed orders use 18 instead of 14 steps, two contacts and 12 model calls. The simulated model total increases by 1,050 microdollars. The recorded charge goes from 1,200 to 2,200 on 24 corrections and stays 1,200 on 16. In the 96-case revision subset, 56 hits rise to 72. All 24 conditional replies are still missed. Each single edit was checked on 2,750 controls. |

## Integrity and replay

[Source history](agent-tests.json) and [distribution history](dist-tests.json) agree on 243 groups. Of 241 ordinary groups, 210 match exactly, 17 move by location only, and the same 14 strict differences as v50 remain. The [checks](legacy51checks.py) retain those differences and the [continuation](legacy51tail.py) covers 32 nested records, including 1,079 continuation decisions, 64 conditions and 34 relocated cases. Five location groups retain 4,148 line references and shift 4,616 by four lines. Three new lines are reached 22 times each. The historical comparison uses a fixed earlier inventory. These checks preserve the original strict results.

The four private test files below passed 144 tests. All three configured models appear in the 63-entry [provider snapshot](allowlist.json). All 1,138 definitions remain reachable. [Shared gates](gates.json) compared 178 peers, with highest unpublished structural and prompt scores of 0.379731 and 0.79613. The [separate audit](audit.json) covers 574 paths and 552 distinct programs with no new function or paragraph match. During verification another distribution changed. [The recheck](refresh.json) uses the same scorer on both versions, retains the old numbered file in the [original inventory](full-gate-inputs.json) and checks that the rankings and limits stand. The [final inventory](gate-inputs.json) includes the replacement. [One later numbered copy](peer-copies.json) matches a measured distribution and its committed build. The live comparison is run before freezing. Subsequent peer changes should be checked in a separate checkout.

From private/oro in an isolated checkout of this release with Python 3.12 and the private test dependencies, run the verifier first. Full replay rewrites the local ledgers, so use a disposable checkout. All model responses are scripted.

```sh
set -e
P=forks/fork_5/analysis/v51
python3 -IB "$P/verify.py"
T="$(mktemp -d)"
LAB="$T/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$LAB"
for F in agent.py dist/agent.py
do
    for PART in shared dialogue transfer
    do
        python3 -IB "$P/replay51.py" "$F" "$LAB" "$PART"
    done
    python3 -IB "$P/exercise51.py" "$F" --checkpoint "$T/history"
    python3 -IB "$P/panels51.py" "$F" "$LAB" "$T/panels"
done
python3 -IB "$P/suite51arms.py" "$LAB"
python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
python3 -IB "$P/verify.py"
```
