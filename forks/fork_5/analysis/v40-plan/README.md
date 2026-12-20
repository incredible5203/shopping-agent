# fork_5 · Evidence for the v40 decision after freezing v39

20 December 2026 · [Decision and implementation order](../../update-plan-agent-v40-Codex-2026-12-20.md) · [Frozen control](../../agent_v39.json) · [Protocol](protocol.md) · [Checks and digests](summary.json)

The frozen source, distribution and versioned file at `025aefd8c5f0ca31364ea1574dc7567cb074c404` agree with build `4a8d3470e85cdbb7a3fea9f09a62736fceba4e65`. They weigh 899,891 bytes. The SHA-256 is `c686c0e284d5e6ec22e0ad8b3a20d17622787b5041439a7946d5f1609f5bf152`. All variations here are local experiments on those bytes. The only selected variant is R in [trial40.py](trial40.py). No version 40 file or build was created.

## Reading the files

| Question | Data and reproduction | Interpretation |
|---|---|---|
| Which functions consume a decision? | [251 entries](related.csv), [graph](dependencies.json.xz), [map40.py](map40.py) | 203 distinct functions in overlapping slices. The complete graph covers 1,138 definitions and 529 fields. Static edges include potential paths. A missing dynamic edge is possible. |
| What did shoppers do after a failed question? | [Nine worlds](worlds.csv), [1,805 next turns](followups.csv), [four shared tasks](paired-starts.csv), [field40.py](field40.py) | A next turn is the next visible shopper reply, possibly after intervening actions. A list is recognized only inside one English template. A plain next field must be a literal member of the previous list to count as narrowed. The field observation has no assigned treatment or visible original query. |
| What did v39 decide about an answer? | [answers40.py](answers40.py), [42 comparisons](answers.csv), [state40.py](state40.py), [66 transitions](state.csv) | Supply the parsed payload after hearing. For the 42 comparisons, keep the old fact and clear its scheduling flag before the second answer. The 66 transitions cross two owners, three label lists and 11 reply types with no observed twin fields. `remaining` describes the queue after filtering. Repeated facts, optional indifference, withdrawals and payment authority are different decisions. |
| Does the selected change generalize? | [Matched original panels](panels.json.xz), [transfer40.py](transfer40.py), [24 detailed histories](causes.json.xz), [causes40.py](causes40.py) | Recreate each of the 925 K records with frozen v39. The outer B/R keys identify the source being exercised. Original K labels inside each row are preserved for full equality. The 126 selection records are scheduling decisions. The 24 histories are a subset of the 72 product cases. |
| How do different words, orders and answers matter? | [360 variations per arm](wording.csv), [generator](wording.py), [256 further variations per arm](extra.csv), [generator](extra40.py) | The first design crosses 30 requests, three products, two planner orders and two tolerance policies. The reply phrasing follows their parity. The second crosses 16 requests, two products, two orders, two policies and both reply phrasings independently. The stored request is the varied clause. The generators also control surrounding text. |
| Could a better product still violate the request? | [1,152 duty trials](authority.csv), [counts](duties.csv), [authority40.py](authority40.py) | Grade is the script's product outcome. Count contact, scope and approval separately. For a required approval the correct question can omit the product field. The aggregate field flag is descriptive only. No credit for violating a ban or omitting a duty. |
| Which individual decisions changed? | [Changed rows for R](changes.csv), [by wording and arm](styles.csv) | Zero-based row within the named control. `order` denotes whether the requested label came first. The original product ledger lacks question text. See the traces for the actual messages. A successful strict recipient can force more work. Compare actions, order IDs, amount, fee, steps, calls and contacts before scoring. |
| Does remembering earlier contradictions help? | [15,360 purchase results](cart.json.xz), [by panel](baskets.csv), [cart40.py](cart40.py) | Each control must equal all previously recorded fields, including model requests and store actions. Each intervention runs the scripted policy from the beginning. `first` comes from the earlier model-request comparator. `different_contact` counts histories with different contact text or sequence. Each changed wrong basket is already counted as wrong. |
| Which older behaviors survived? | [243 groups](inherited-R.json), [legacy40.py](legacy40.py), [source transformations and identity](size.json) | Includes the 1,680 hard purchases and 880 other purchases. Do not count them again as independent data. There are 221 direct matches and 20 comparisons normalizing instrumentation locations. The history check retained the 32 earlier checks including the existing strict mismatches in `earlier`, `edges` and `panel`. The last group checks originality against the pinned 527 programs. |

The old [controlled transitions](../v39-plan/settlement.csv) and [18 equivalence pairs](../v39-plan/equivalence.csv) were regenerated and compared in full. The [v39 release verifier](../v39/verify.py) separately checks both physical files and all earlier version pairs. The [older failure traces](../v39-plan/after-v38/purchase.csv) explain the control decisions. Changed control results would invalidate that interpretation.

## How to reproduce

Use Python 3.12 with assertions enabled in the private repository at this decision commit. For ordinary verification use the two read-only commands below.

```sh
F=forks/fork_5
J="$F/analysis/v40-plan"
python3 -IB "$F/analysis/v39/verify.py"
python3 -IB "$J/verify40.py"
```

Regeneration writes study outputs. Use a disposable checkout of this commit with its pinned review archive, public records, earlier versions and peer cache available. A later peer inventory may lack an old program. Run a fresh comparison at build time. The review preparation verifies the original handoff and extracts data and the simulator. The only evaluated miner is the local fork or an ephemeral source generated from it.

```sh
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
python3 -IB "$J/trial40.py" --record
python3 -IB "$J/map40.py"
for driver in field40 answers40 state40 transfer40 causes40 wording extra40 authority40
do
    python3 -IB "$J/$driver.py" "$D" || exit 1
done
python3 -IB "$J/cart40.py"
python3 -IB "$J/legacy40.py" R
python3 -IB "$J/verify40.py"
```

[verify40.py](verify40.py) with `--record` regenerates the four summary tables and the decision digest after its assertions. Use the ordinary verification first. One command run can be CPU intensive. No network, paid model, platform score, wallet operation or submission is part of these experiments. Different test panels intentionally share histories, product layouts and scripted models. Some stubs see the synthetic target. They establish mechanism and regressions under controlled policies only.
