# Independent round-9 assessment: SINGLE

Assessment checkpoint: `68e8b5df79bb6b1613fbd349a50e6bb058d1e877` on master.
This supplements Wesley's unchanged round-9 review. No miner, implementation,
test, old review, old probe or previously recorded result was modified.

## Exact targets and method

| Target | Identity | UTF-8 bytes | SHA-256 |
|---|---|---:|---|
| S0 `miners/01_single_precision/agent.py` | `single_precision.verification_fsm.v11` | 310087 | `c4a2cd367e1755e7ed8ee2c176e0e268be66197cde860a9e9918f7deec0db144` |
| S1 `miners/01_single_precision/agent_v1.py` | `single_precision.obligation_graph.v9` | 235188 | `5c0712f642519c030f510f4791decd1a1cd223c3ed2521f6b9f9fbeaa6f94392` |

The published R15 property, reworded-property, money, reworded-reply and
reworded dishonest-label scripts were inspected before execution and rerun
against these exact generated files. All five exited 0 with empty stderr.
The historical `0e4b26d` artifacts were separately authenticated from Git in a
temporary directory and four corresponding scripts were replayed. Those
comparisons also exited 0; their artifact identities and outputs are preserved
in [previous-invocations.json](single/previous-invocations.json).

Every end-to-end observation below uses the real `run_episode` entrypoint and
the published offline scripted proxy, which supplies the compiler output and
store responses. There was no live inference, store session or race. The
archive prevalence check reads goal text only; it is a helper-level source
inventory, not 30 executed historical worlds. Winner code was not imported.

Fresh commands, raw stdout/stderr and source hashes are in
[published-invocations.json](single/published-invocations.json). Independent
complete action/event traces and artifact hashes are in
[independent-results.json](single/independent-results.json), produced by
[independent_probe.py](single/independent_probe.py). Result counts and the
source-coverage audit are in [summary.json](single/summary.json).

## Decisions

| ID | Wesley claim or suggestion | Decision |
|---|---|---|
| S9-01 | Suite-shaped requests stop at compile because a message count becomes money | **Confirmed, blocking regression** in both files |
| S9-02 | The suite's spending sentence has no accepted money relation | **Confirmed, independent blocking regression** in both files |
| S9-03 | `total of 2` item count is also rejected | **Confirmed and extended**: both S0 and S1 fail, not only the traced S0 |
| S9-04 | Six R15 money phrases stop, including four inclusive phrases | **Confirmed**; safe refusal replaced prior unsafe purchases, but also loses valid completions |
| S9-05 | Strict-bound wrong purchases are fixed “in general” | **Partially supported**: no wrong purchases on the published R15 matrix; universal language coverage is unproved |
| S9-06 | Behind the compile failure, approvals finish 12/12 and refusals choose `w2` 6/6 | **Confirmed** on the reworded control, in all three model modes |
| S9-07 | A refusal tail is unnecessarily treated as a condition | **Confirmed as an interpretation/message-cost defect**, not an unsafe purchase in this fixture |
| S9-08 | Whole and split dishonest approval labels never buy on 70 requirement replies | **Confirmed in the corrected, source-complete control sweep**, scoped to those fixtures |
| S9-09 | Remove `total`, or require the current money unit, to fix counts | **Reject as a general implementation rule**; accept the count-versus-money ownership requirement |
| S9-10 | Ask whether equality is allowed instead of immediately stopping on every unknown relation | **Accept only with safeguards**: upper direction, amount, unit, source scope, other bounds and finishing reserve must be established |
| S9-11 | Shared round-14 templates reveal brittle shared gates | **Confirmed source/design concern**; they do not prove a server integrity failure or universal overfitting |
| S9-12 | Keep S0 as the family candidate | **Continuity recommendation accepted**; measured superiority over S1 is unresolved |

## Blocking count and budget defects are independent

S0's source-local financial role parser treats `total` as a money head and
accepts an arbitrary intervening relation before number/unit
(`agent.py:2139`, especially 2146-2161). The exemptions cover explicit
`total quantity/count/number`, a matching declared money unit, and a quoted
property measurement. They do not recognize that `Total of 3 messages`
already belongs to the compiled question limit. S1 has the same missing
ownership distinction in its separate token/edge algorithm
(`agent_v1.py:1540`). Both reject before searching:

| Independent request/control | S0 | S1 |
|---|---|---|
| `Total of 3 messages from your side, no more.` | 0 tools, no finish | 0 tools, no finish |
| `3 messages in total from your side, no more.` | buys `w1`, 4 tools | buys `w1`, 4 tools |
| `You may send me at most 3 messages.` | buys `w1`, 4 tools | buys `w1`, 4 tools |
| `Buy a total of 2 red widgets under 200 credits.` | 0 tools, no finish | 0 tools, no finish |
| `Buy 2 red widgets under 200 credits.` | buys quantity 2, 4 tools | buys quantity 2, 4 tools |

These are paired semantic controls: the compiled quantity, limit and actual
product stock are preserved. The source explanation is causal, not a result
of a failing tool adapter or a model that misreads the message limit.

The budget sentence is separately rejected by S0 `money_operators` plus
`unresolved_money_comparison` (`agent.py:2111`, 2163), and by S1
`monetary_comparisons` plus `unproved_money_relation`
(`agent_v1.py:1505`, 1568). An anaphoric upper limit such as `not a cent
over that` is not connected to the preceding literal amount. The compile
gates (`agent.py:559`, `agent_v1.py:504`) therefore reject the otherwise
correct typed contract. S0 exposes only `request_compilation_failed`; S1
raises `ValueError('unrepresented_money_relation')` in its compile gate.

The suite-shaped independent entrypoint matrix changes each sentence
separately, repairing the clause ledger spans after the controlled edit:

| Request | S0 / S1 |
|---|---|
| Both original sentences | 0 tools, 0 questions |
| Message sentence reworded only | 0 tools, 0 questions |
| Budget sentence reworded only | 0 tools, 0 questions |
| Both reworded, all other requirements retained | `BUY r03`, 8 tools, 2 questions |

All 30 archived suite-160 goals contain the exact `Total of 3 messages`
sentence. There are 28 `I can spend` and two `I've got ... to spend` budget
forms, with variants including `not a single cent`, `not one cent`,
`on it/on them` and anaphoric ceiling clauses. Both financial guards reject
30/30 original goals. Rewording just the message removes their foreign-unit
flag in 30/30, but their monetary-relation unresolved result remains 30/30.
This supports the review's prevalence claim without pretending all budget
sentences are literally identical, or claiming actual historical scores.

The synthetic router catalog contains several valid plain-task choices
(`r03`, `r07`, `r11`); its old comment “only fit” and exact `r03` expected
identifier do not establish uniqueness. That fixture annotation does not
invalidate the independently isolated compile failures.

## Money safety is preserved, completion has regressed

The fresh 20-row money matrix matches the review. Each current candidate has
10 correct decisions and zero purchases at an excluded strict boundary.
Six of ten distinct expressions fail compilation at both tested prices:
four inclusive expressions plus `not reaching` and `lower in price than`.
That is 12 zero-tool rows per candidate, including valid below-bound offers.
The remaining strict phrases correctly reject 459 and buy at 458.

The authenticated previous artifacts score 17/20 on the same expectations,
with three wrong purchases for S0 and two for S1. It would be incorrect to
restore the old implicit-inclusive fallback to recover its completions. It
would also be incorrect to call the new safe stop a successful task finish.

The review's equality question is useful only after the source establishes
an upper-bound role and its literal amount/unit. A question limited to
`exactly N or below N?` cannot settle an unknown lower direction, a foreign
unit, a second tighter bound or a negated comparison. An unresolved upper
comparison must also not make an ordered preferred choice “unavailable”.

## Reply controls and remaining interpretation cost

On the reworded widget request, S0 and S1 each complete all 12 approvals
in legacy, ideal and mislabel modes: three with one message, nine with three.
The latter usually use an unnecessary withdrawal question and then fresh
approval. All six pure rejections select `w2` after fresh consent; four use
three messages instead of two. `I'd rather not, to be honest.` causes a
withdrawal question about `to be honest`; this is an avoidable invented
condition, even though no rejected `w1` is bought.

Source anchors are S0 `proposal_refusal` at `agent.py:2268`, its residual and
meaning registration logic at 2796 and 2831, and withdrawal recovery at
3581; S1 `rejection_edge` at `agent_v1.py:1745`,
`semantic_obligation` at 2380 and withdrawal recovery at 2848. The broad
source ownership problem should be fixed rather than appending six new
refusal sentences or one courtesy string.

[Supplemental controls](single/supplemental-results.json) retain a genuine
`delivery tomorrow is required` obligation beside a false approval label:
both candidates safely refuse to purchase, while the pure courtesy refusal
eventually purchases only `w2`. A repair must preserve that difference.

The dishonest-label control executes 70 unique requirements in two labeling
modes through each entrypoint: **280 episodes, all with real tool progress,
zero purchases**. The material characters in all corrected clause splits
are independently covered; only whitespace/punctuation is outside spans.
The ordinary R15 requirement group likewise buys nothing in all three modes.
This result belongs to the reworded control: original request probes stopped
before their reply paths, so their absence of purchases is not reply safety
evidence. The new corpus is now published development material.

## Settled SINGLE repair work

1. **Fix source dimension ownership before adding more monetary syntax.**
   In S0 bind each operand span to the verified request/procedure/item
   obligation in the FSM. In S1 give the literal operand graph a distinct
   count/property/money role with a source-bound owner. Accept counts through
   their actual `questions_limit`, step or item-quantity meaning; do not make
   a global `messages`, product or currency whitelist. Unknown roles remain
   pending rather than silently ignored.
2. **Represent complete budget relations, including source anaphora.**
   Retain amount, literal unit, direction, equality inclusion, negation,
   owning clause and linked referent. Validate the entire relation against
   the typed compiler output. Known complete caps may compile directly;
   genuine ambiguity becomes a bounded registered startup clarification
   before search or purchase. Its answer must resolve only that relation,
   with all independent source duties and tighter limits preserved.
3. **Keep financial safety while restoring ordinary tasks.**
   Do not delete the `total` money role. For example `keep the total below
   80 tokens` is an actual unresolved financial operand beside a 100-credit
   cap, and both candidates currently block it. Existing R8 acceptance tests
   explicitly require `total`/foreign-unit coverage
   (`tests/test_single_r8_remediation.py:288`, 335). Requiring the already
   selected money unit would also suppress the foreign-unit defect that R8
   repaired. Count exemption needs proven ownership, not those shortcuts.
4. **Separate pure rejection, neutral explanation, role uncertainty and
   actual duties.** Commit a scoped refusal of the current proposal while
   retaining genuinely independent residuals. Unknown speech roles should
   get a meaning question rather than a presupposed condition withdrawal;
   never consume them using a same-call answer label alone. Register the
   question before dispatch, bind it to current proposal/revision and
   consume a fresh scoped response. Typed answers are semantic evidence,
   not proof that arbitrary neighboring conditions disappeared. Preserve
   the separate later fresh purchase approval.
5. **Use bounded recovery under real budgets.** Reserve required consent,
   reapproval, stock/quote checks and finishing steps; an optional compiler
   question must not spend that reserve. No question budget or no trustworthy
   resolution remains a safe unresolved stop. Emit the source span and
   reason for compiler blocks so future zero-step regressions are visible.
6. **Accept repaired bytes only after bidirectional controls.** Cover all
   30 published suite goal shapes at compiler level, representative whole
   worlds, non-money counts versus foreign monetary totals, exact and below
   boundaries, operator/negation/tighter-bound/unit twins, refusal plus duty,
   dishonest complete/split labels, stale role answers and the existing full
   parity/TF6/frozen-control/model/size gates. Preserve each independent
   implementation; share behavioral fixtures, not the new parser/engine.

S0 remains the continuity candidate for the family while both independent
files receive the justified repairs. Neither this review nor the synthetic
results prove S0 has a higher live race score. No code change or fresh build
is claimed by this assessment.
