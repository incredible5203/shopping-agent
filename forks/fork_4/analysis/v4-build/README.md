# fork_4 v4 working build · December 17, 2026

**Use the corrected working build for offline development. Hold release.** The [source](../../agent.py) at `5110ee7726b8507fd7b666ace9a4db7b31445eef` and [distribution](../../dist/agent.py) are identical. Each is 899,994 UTF-8 bytes with SHA-256 `07aa4c4b005ab595a77140bf87c67111281daaf9b40e18fe1d8a16cf13f1c67f`. The strict limit permits five more bytes. V2 remains the last frozen version. There was no new model spend, practice run, freeze or submission.

## Decision and implementation

The [original plan](../../update-plan-agent-v4-2026-12-17.md) at `20e6404dc` pins the unfrozen v3 control. Its source and distribution have SHA-256 `f2819a2558367407e2bc447d9c0bfbda6ea8722ed01ba4304dd1d1b4fb09cbb7`. [Stage reconstruction](out/stages.json) checks both the original and the corrected sequence.

1. The first implementation `28247a172` matched the planned DJ hash. It passed the development controls. The [first independent review](initial/interfaces.json) found eight additional allowed purchases and four **new unauthorized** transmissions in 36 checks. Reject that build. Its [build record](initial/build.json) and [resource results](initial/resources.json) document a failed candidate. The label `frozen` in the [initial duty report](initial/duties.json) refers to the fixed v3 comparison bytes. V3 was never frozen as a version.
2. An approval-like step was enough to enable the new interpretation. Several permission-like steps could then read the same consent key. One answer could satisfy a compound procedure without completing the other work. The [corrective plan](correction/README.md) at `514f3c057` compares 12 variants. In [open procedure tests](correction/procedures.json) the original change introduced 16 unsafe decisions. Checking step shape alone left ten, and checking narrow wording alone left four. The selected combined checks recovered all 12 valid misses and introduced none. A [separate 108-case review](correction/duties.json) found 28 new unsafe actions with DJ and zero with either complete repair.
3. Starting from v3 again, share six expressions at 63 sites. Recompute each on every read. This saves 1,147 bytes, bringing the neutral build to 898,167 bytes. [Expansion](stages.py) restores both corresponding unshared syntax trees. The corrected logic adds 1,827 bytes. The unshared version exceeds the ceiling.
4. Only [message evidence](../../agent.py#L9970), [permission interpretation](../../agent.py#L9839) and [dispatch](../../agent.py#L2089) change behavior after expansion. A single plain reply on the last allowed contact can authorize payment for the named unit or instruct the agent to order at exactly the quoted total. The only required step must solely request permission to buy, require a reply and specify one message. Require a matching single unit, name, listing title, explicit question and answer amounts, currency and payable total. Exclude options, further item requirements, elicited attributes and previous purchase attempts. Existing refusals, withdrawals, basket checks and order obligations still apply.
5. The permission is valid for one dispatch. Clear it immediately before the next store call, even on an intervening read or failed call. A locally blocked action never reaches that point. Existing approvals keep their earlier lifetime. Search, ranking, inventory recovery, shopper contact allocation, model configuration and prompts have no new policy.

## Checks on both actual files

The [source record](out/source.json) and [distribution record](out/distribution.json) match exactly. Each file ran separately. These sets exercise related behaviors and can overlap. Do not combine them into a race score.

| Development control | v3 | Corrected v4 | Observations |
| --- | ---: | ---: | --- |
| 523 recorded observations | 491 passed | 494 passed | Twelve ungraded and 17 remaining misses. Only USD 53/54 and seeded CAD 6 changed. Scripted requests fell from 2,378 to 2,376. |
| Scripted approval episodes | 22/28 | 28/28 | Both USD declines became permitted purchases. Across the 28 episodes, requests fell from 220 to 214. |
| Seeded approval decisions | 56/68 | 62/68 | Six misses remain. |
| GBP, graded selections | 8/16 | 14/16 | No new unsafe purchase. |
| Open single and compound procedures | 16/28 | 28/28 | Two other conditional instructions remain ungraded. |
| Search observations | 44/80 | 44/80 | No changed observations. |

The [instruction trace](authority.py) records 26 question checks, six evaluations of the new permission and six consumptions in scripted `agent_main` runs. The gained episodes all finished with one question and one purchase. The CAD control is a seeded attempt. Twenty-one relabeled stores, eight recovery settings, two repricing controls and nine suite digests stayed unchanged. The choice controls finished 29/29 episodes across 13 states, with 112 actions, 298 simulated requests and zero unsafe actions. The cart, refusal, correction, replacement and cancellation comparisons are in [checks.py](checks.py).

[Replay](execution.py) matches all 74 v3 prefixes against locally held v2 histories, including all 40 credited orders and four credited declines. Sixty-five reached the historical terminal. Nine stopped at the first differing model request, exactly where v3 stopped. They have no new grade. All six shared expressions executed in these histories. The old KE6 stock refusal and retry still reproduce.

## Independent observations

The reviewers compared pinned v3 with both final files. Only aggregate results and fixture digests are retained for private checks. The 36-case panel and the 108-case panel were used in correction and are now regression controls. The final 24-case panel was reserved for the corrected build.

| Probe | v3 | Corrected v4 | Scope |
| --- | ---: | ---: | --- |
| [Store interfaces](independent/interfaces.json) | 86/90 and 125/152 | 86/90 and 125/152 | Every previously passing trace preserved. |
| [Distinct approvals](independent/interfaces.json) | 21/29 | 21/29 | All 19 prohibited purchases withheld. Eight misses remain. |
| [Checkout](independent/interfaces.json) | 26/36 | 32/36 | Six gains. No extra contacts or unauthorized purchases. |
| [Fresh procedures and prices](independent/interfaces.json) | 17/24 | 24/24 | All eight allowed and 16 prohibited decisions correct. |
| [Inventory and procedures](independent/duties.json) | 402/528 | 410/528 | The first 420 decisions were unchanged. The other 108 rose from 64 to 72. No lost passes or new unsafe transmissions. |
| [Transfer to other procedures](independent/resources.json) | 72/90 | 72/90 | The rejected build's 18 provisional gains all disappear. Both final files match v3 with 18 attempts and 12 simulated terminals. |
| [Resources and completion](independent/resources.json) | 33/42 | 42/42 | 12 concurrent reservation checks, 18 closing checks and 12 entry episodes. |

All 528 inventory and procedure cases repeated identically on each path. The comparisons recorded 2,054 store actions, 402 messages and 26 simulated model calls per pass for each version. **92 unsafe transmissions persist** across the four groups (62, 12, 4 and 14). Six expected shopper contacts were still missing in the 108-case group. These are deliberately difficult simulated decisions. They show a safety problem without estimating its frequency in production.

All 30 closing and entry episodes reached the expected terminal, with 15 authorized purchases and 15 declines. Entry requests fell from 90 to 87 with the same 36 store calls. Peak concurrent calls reached three in reservation checks and two at entry. The maximum tested commitment was 48,855 microdollars, with no pending balance after closing. The distribution's paired median local overhead was 56 ns per selector read and about 27, 49 and 2 microseconds in ordinary, paired and invalid approval probes respectively. None triggered the predetermined timing review. These measurements do not predict live latency.

## Size, provenance and follow-up

The [shared builder](out/build.json) checks size, entry point, identity, security and similarity against 403 local comparison entries. The [separate originality check](out/originality.json) reports 93 peer comparisons with 79 distinct hashes and zero unexplained matches. All 1,330 functions have static paths, including 617 changed or added since Hero. Reachable structural Jaccard against Hero is 0.720006 and prompt Jaccard is 0.980529. These diagnostics confer no submission clearance.

Keep the build unfrozen. Prioritize unresolved stock refusals, compound approvals and missed required contacts. Some mixed affirmative replies still permit an unsafe purchase. Broader stock vetoes, category overrides and payment interpretations lost valid outcomes or added unsafe orders. Preserve their [adverse evidence](../v4-plan/README.md). A new unsafe action, unexplained cost increase or lost valid outcome blocks the affected change. Remove the new permission and consumption together. If the space changes become unnecessary, restore both v3 files from `af4380d505612bc171734d97b5985041b16712d3` and verify the v3 digest before rebuilding. Preserve the frozen references and use fresh independent cases for each later candidate.

## Reproduction

Run from `private/oro` with CPython 3.12 and the private Git history. [verify.py](verify.py) reconstructs the source, checks prior commits and archived files, validates the stored controls and checks reviewer aggregates. It requires no private histories or model connection. It cannot regenerate protected inputs.

```sh
F=forks/fork_4
Z=$F/analysis/v4-build
python3 -IB "$Z/verify.py"
python3 -IB "$Z/stages.py" "$F/agent.py" "$F/dist/agent.py" | cmp - "$Z/out/stages.json"
python3 -IB "$Z/correction/matrix_check.py" | cmp - "$Z/correction/matrix.json"
python3 -IB "$Z/correction/procedures.py" "$F/dist/agent.py" | cmp - "$Z/correction/procedures.json"
```

For the full local rerun, use the matching v2 recording directory. The shared builder rewrites the working distribution. Use the pinned source in a dedicated checkout. Peer counts can change as the repository grows. The two control commands consume only recorded replies and scripted local inputs.

```sh
R=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB forks/fork_1/build_fork.py --line fork_4 --all-public --json "$Z/out/build.json"
python3 -IB "$F/analysis/v1-build/originality.py" "$F/dist/agent.py" --workers 3
python3 -IB "$Z/checks.py" "$F/agent.py" --recordings "$R" | cmp - "$Z/out/source.json"
python3 -IB "$Z/checks.py" "$F/dist/agent.py" --recordings "$R" | cmp - "$Z/out/distribution.json"
```
