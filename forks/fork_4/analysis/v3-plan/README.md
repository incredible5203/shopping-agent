# fork_4 v3 planning experiments · December 17, 2026

[Plan and decision](../../update-plan-agent-v3-2026-12-17.md) · [Procedure](../../AGENTS.md) · [Earlier real-output audit](../v2-eval/README.md)

**VEPC is an implementation proposal.** All variants here are disposable derivatives of the private frozen v2. The working agent and distribution remain v2. The selected trial preserves the known unsafe anonymous-stock retry and submission remains on hold. The scripts use local test doubles or existing receipts. They do not execute the practice world, invoke a remote model, build into the distribution or assign new real-output grades.

## Comparisons

| Experiment | Observation | Boundary |
| --- | --- | --- |
| [16 combinations](selected.json) | Every subset of V, E, P and C matches v2 on all 523 earlier records, 21 relabeled stores, eight recovery settings, two reprice settings and nine suite hashes. | The 21 panels include repeated, seeded and ungraded inputs. The 523 rows include 20 known misses and 12 ungraded rows. A matching digest covers every field that the fixture emits. Raw prompts, unseen worlds and real latency are outside this comparison. |
| [Cart](cart/README.md) and [integrated cart](cart-integrated.json) | E eliminates ten exceptions on captured empty reads and eight in 17 synthetic receipt cases. P removes four malformed operations in isolated snapshots while preserving primary, shared and secondary searches. | Ten reads came from four episodes. The four probes start from separate states. The combined artifact matches EP, including the sixth-item failure. |
| [Choice](choice/README.md) and [combined tests](joint.json) | C retains 29 endings, 112 store calls and 13 state outcomes. Ten fewer scripted model requests, zero new unsafe actions. | These outcomes use fixed shopper responses and a mock reader. Reservation and generic substitution both lost valid decisions. |
| [Stock](stock/README.md) and [challenge](stock/challenge.json) | The initial 82-case panel improved from 50 to 82 with Q. The extra eight probes exposed four valid orders lost and two prohibited retries prevented. The narrower alternative lost one valid order. | The smaller VEPC trial matches v2 on both sets. No forced probe decline earns credit. [The larger integration](rejected-q-joint.json) shows why the initial results alone were insufficient. |
| [Ranking](ranking.json) | The seven variants each cover 24 synthetic choices and 60 recorded singles. Price alone lost six fit or review decisions. The loose enum heuristic improved two discard interpretations but confused an unrelated field. The readiness check gained six branch decisions and changed no recorded path. | The paired examples repeat two schema names. The synthetic measure requires the intended swap decision and removal classification. It does not test a completed order. No ranking change advanced. |
| [Strict histories](prefixes.json) and [individual changes](pathways.json) | VEPC preserved 44 credited and 21 failed complete histories. Four control runs stopped early. Eight trial prefixes differ, all originally failed. V alone changed none. | Replay ends on the first mismatch. One early mismatch is common. The other three early control stops are among the eight changed records. [VEPQC](rejected-q-prefixes.json) changed nine instead, including the stock retry. |

[panels.py](panels.py) calls the unchanged v2 fixture loaders. It requires the v2 control to match [the archived paired records](../v2-eval/offline/paired.jsonl) before comparing. The additional suites cover orders and corrections, interviews, carts, routing, interactions, reviewed swaps, alternate store interfaces, spending and the excluded question-order experiment. They overlap with the normalized panels. Report changed rows, valid-wire losses, spending and endings separately. Costs in scripted tests use their own fixed rates.

[recordings.py](stock/recordings.py) consumes the v2 receipts under an inline scheduler, seed 0, and a virtual clock. It verifies each model body before returning the associated response. It checks the shop step, requested action with arguments and reconstructed canonical observation. Recorded costs accrue only for accepted requests. [verify.py](verify.py) checks full lengths, endings, historical charges and credit against the audited ledger. No response after a mismatch can influence a result.

[pathways.py](pathways.py) observes the combined copy during the same 74 `agent_main` replays. CPython line events cover four new expression bodies, the receipt comparison, the dedicated-tool return and the choice return inside its existing decorator. The comparison line executed in 63 histories, including 40 credited ones. It also runs on nonempty or unpaid receipts. The early tool filter ran in 32 histories, including ten credited ones. Its 3,200 internal returns do not count as prevented store actions. The choice return ran 14 times in five failed histories. No metric here measures wall-clock savings.

## Size, execution and originality

- [room.py](room.py) and [views.py](views.py) expand new definitions back into their exact calling expressions. The AST comparisons verify counts and bindings. An inverted budget predicate must fail. Earlier broad substitutions also changed a larger arithmetic comparison and a chained Boolean expression. Those replacements were dropped. The selected V uses three free functions and one live property with 14, 19, 9 and 12 reads respectively. No caching, model or configuration change was used to fit.
- [Core R](core.json) and [R with singular stock](rejected-stock.json) fit by extracting methods but [11](rejected-core-static.json) and [18](rejected-stock-static.json) unexplained matches blocked them. [An early view design](rejected-views-static.json) with a generic goal accessor had five. The larger [depth-eight combination](rejected-q.json) cleared the [static check](rejected-q-static.json) and failed new behavior tests. The selected [depth-one static report](static.json) covers the exact 899,314-byte hash. Read-only builder checks are in [joint.json](joint.json).
- The static comparison uses the peers listed in each report. A later checkout may have additional peers. Rerun against the then-current corpus on the actual build. The planning scan cannot authorize release. Protected independent gates remain outstanding. All reviewed inputs here are development tests.

## Reproduction from `private/oro`

Use CPython 3.12 with assertions enabled. The stored fixture digest includes the full interpreter build string. The first command checks the source and distribution at the planning commit, frozen files on disk and all reconstructed matrix digests. Add `--live` to also require the current source and distribution to remain v2.

~~~sh
set -eo pipefail
D=forks/fork_4/analysis/v3-plan
python3 -IB "$D/verify.py"
python3 -IB "$D/room.py" | cmp - "$D/room.json"
python3 -IB "$D/views.py" | cmp - "$D/views.json"
python3 -IB "$D/choice/probe.py" --verify
python3 -IB "$D/stock/controls.py" | cmp - "$D/stock/controls.json"
python3 -IB "$D/stock/challenge.py" | cmp - "$D/stock/challenge.json"
python3 -IB "$D/joint.py" | cmp - "$D/joint.json"
python3 -IB "$D/joint.py" --rejected-q | cmp - "$D/rejected-q-joint.json"
~~~

The matrix writes Python modules only under `/tmp/oro-f4-v1/v3-research` and prints its directory to standard error. Capture that path to reuse the same artifact in the next commands. The cache option is omitted for a fresh comparison.

~~~sh
t=$(mktemp -d)
arms=(v2 V E P C EP EC PC EPC VE VP VC VEP VEC VPC VEPC)
python3 -IB "$D/matrix.py" --depth 1 --arms "${arms[@]}" --guards "${arms[@]}" \
  > "$t/selected.json" 2> "$t/location"
cmp "$t/selected.json" "$D/selected.json"
trial=$(head -1 "$t/location")/VEPC.py
python3 -IB forks/fork_4/analysis/v1-build/originality.py "$trial" --workers 3 > "$t/static.json"
~~~

The next commands need the original private recording directory. The scripts read it locally. Keep raw shopper and model conversations outside Git.

~~~sh
paid=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$D/stock/recordings.py" "$paid" "$trial" | cmp - "$D/prefixes.json"
python3 -IB "$D/pathways.py" "$paid" | cmp - "$D/pathways.json"
python3 -IB "$D/cart/check_cart.py" "$paid" "$trial" | cmp - "$D/cart-integrated.json"
python3 -IB "$D/ranking.py" "$paid" | cmp - "$D/ranking.json"
python3 -IB "$D/choice/census.py" "$paid" | cmp - "$D/choice/paid.json"
python3 -IB "$D/stock/focus.py" "$paid" | cmp - "$D/stock/focus.json"
python3 -IB "$D/stock/recordings.py" "$paid" | cmp - "$D/stock/recordings.json"
~~~

To regenerate a discarded matrix, use its saved `depth`, the ordered `arms` keys and only the keys with non-null `suite_hashes` for `--guards`. The reviewer can reconstruct all past variants from the frozen source even after the working copy advances. The old static comparison corpus remains a dated snapshot.
