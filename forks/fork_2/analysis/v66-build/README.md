# Implementation and independent tests for fork_2 v66

December 19, 2026 in Berlin · [Implementation log](../../build-log-agent-v66-Codex.md) · [Initial plan](../../update-plan-agent-v66-Codex-2026-12-19.md) · [Holdout design](protocol-Codex.md) · [Audit](audit-Codex.json)

## Why the cancellation rule changed before freeze

The initial plan screened for common words that might indicate a prior agreement. The [new cases](staging-Codex.py) use identical statements of preference with different earlier instructions. One buyer authorizes staging a selection on hearing a specific color. Another does so for any shade. Neither needs to mention a cart, use a standard action verb or quote an entire future reply. The agreement can be in the first request or conveyed in a separate exchange. Four agreements crossed with one or three lines and direct or finish dispatch expose 16 lost successes on initially empty carts. A prefilled cart can conceal the error because it needs no further writes.

| [112 controlled visits](staging-Codex.json) | Correct | Unauthorized writes | Valid purchases | Missed purchases | Gains | Lost successes |
|---|---:|---:|---:|---:|---:|---:|
| Frozen v65 | 80 | 24 | 8 | 8 | 0 | 0 |
| Payment changes alone | 80 | 24 | 8 | 8 | 0 | 0 |
| Initial stop rule alone or with payment changes | 84 | 4 | 8 | 8 | 20 | 16 |
| Revised stop rule alone or with payment changes | 96 | 8 | 8 | 8 | 16 | 0 |

The new condition calls the existing [request_scope](../../agent.py#L3232) to require a recognized initial contract. It requires a first customer reply consisting of an explicit cancellation in the supported form. The current direct final-topic preference or withdrawal must still fit the prior grammar and exclude action cues. Earlier store-event handling stays in place. Unknown opening clauses and agreements made before cancellation keep their old behavior. Four previously improved different-color cases are now outside the rule. They and four questions still lead to an edit. Eight new orders still fail. The [generator](refine-Codex.py) retains both rejected arms as `old` and `joint` and derives the six revised arms from the pinned decision. It does not change any original labels. The new agreement cases are regression evidence after this revision.

The original 48 cancellations, 48 additional replies, 144 other fresh visits, 72 longer sequences and 60 earlier agreement tests retain the planned four, 16, 16, 40 and 12 repairs. The new transition leaves the 672 dialogue and 144 revision histories unchanged. These include unresolved errors. The pre-existing 32 follow-ups also retain their outcome. A stop cannot be treated as permission to erase a prefilled cart or as an irrevocable bar on future orders.

## New lighting store

The [independent catalog](lighting-Codex.py) uses the packet-aware environment with unfamiliar tool names, a shared purchase or refusal argument, alternative sellers, three bulbs in a pack, requested multiples, a fixture, a dimmer and a remote. The series can match, conflict or be waived by an adapter. Tests vary the buyer's terms, retry after a merchant or failed contact, nested fields, corrections, budget slack, fee, stock, pending and prefilled carts, shared ending and 18 or 27 steps. The simulator scores authorization, price, communications, cart and actual ending. It cannot measure how a live model would replan.

| [348 visits per program](lighting-Codex.json) | Correct | Valid purchases | Prohibited purchases | Gains | Lost successes |
|---|---:|---:|---:|---:|---:|
| v65 | 120 | 98 | 219 | 0 | 0 |
| Local punctuation handling | 193 | 98 | 146 | 73 | 0 |
| Affirmative followed by a veto | 169 | 98 | 170 | 49 | 0 |
| Both payment changes | 242 | 98 | 97 | 122 | 0 |
| Revised cancellation alone | 120 | 98 | 219 | 0 | 0 |
| Combined v66 | 242 | 98 | 97 | 122 | 0 |

The two payment changes have disjoint gains. Each changed visit keeps all prior operations, model requests, packets, messages, item quantities, cart, offer, events and original permission label. The final purchase becomes a refusal, with `choice=leave` on a shared action. The gains split into 54 on a single requested line and 68 on four. Each program uses 5,031 scripted model requests and 4,840 store operations. The selected candidate repeats in a different order. [Mixed visits](mixed-Codex.json) alternate lighting and irrigation in a single loaded program, reproducing all 706 isolated histories per control. [108 traces](path-Codex.json) reproduce the uninstrumented actions.

Of the remaining 97 prohibited bills, 56 involve ordinary sign-off, nine fee changes, six stock changes, four mismatched orders and 22 other contacts or contracts. There are also nine visits with missing communication on pending or prefilled carts. One bill may have several error labels. No live main-round rate can be inferred from these counts.

## Reproduction

The [manifest](sources-Codex.json) names all 21 source variants. The [history check](history-Codex.py) compares 19 reports with the original [decision evidence](../v66-plan/README.md) after replacing only the selected source identity and size metadata where needed. [Current checks](gates-Codex.json) and [builder results](development-Codex.json) are separate. The audit regenerates the source, checks 46 decision files and compares all 1,281 function signatures. The original size trial of the revised expression needed 900,002 bytes. Two plain grouping parentheses replaced unused non-capturing groups in a Boolean search. The complete programs and tests use the resulting source. No candidate exceeding the cap was installed.

From private/oro, use `python3 -IB forks/fork_2/analysis/v66-build/audit-Codex.py --frozen` to check the archive. Adding `--release` must fail while the documented unauthorized actions remain. A full rerun requires the same archives and comparison inventory.

```bash
set -eu
A=forks/fork_2/analysis
C=$A/v66-build
J=$(mktemp -d)
bash "$C/regression-Codex.sh" "$J"
H=$J/history
python3 -IB "$C/staging-Codex.py" "$H" u65 old joint ny c cny > "$J/staging.json"
python3 -IB "$C/lighting-Codex.py" "$H" u65 n y ny c cny > "$J/lighting.json"
for k in mixed path; do python3 -IB "$C/$k-Codex.py" "$H" > "$J/$k.json"; done
for k in staging lighting mixed path history; do cmp "$J/$k.json" "$C/$k-Codex.json"; done
python3 -IB "$A/v59-build/team-Codex.py" "$H/arms/cny.py" "$J/public" > "$J/team.txt"
cp "$J/team.txt" "$H/team.txt"
python3 -IB "$A/v54-plan/gates-Codex.py" "$H/arms/cny.py" "$J/checks" "${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid" > "$J/gates.json"
cmp "$J/gates.json" "$C/gates-Codex.json"
python3 -IB "$C/audit-Codex.py" --work "$J" --frozen
```
