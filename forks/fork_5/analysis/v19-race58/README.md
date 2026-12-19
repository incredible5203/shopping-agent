# Evidence for the fork_5 v19 decision after race 58

[Decision and rollback](../../update-plan-agent-v19-after-race58-Codex-2026-12-19.md) · [Protocol](protocol.md) · [Results and fingerprints](summary.json) · [96 paired store histories](endings.csv) · [Public reply screen](dialogue.csv)

## Input boundaries

* The [frozen control](../../agent_v18.json) has SHA-256 `2320605e06ba780c5973c0854fb6ee658b9f10753edcb4106da8449649ee57bc`. [trial.py](trial.py) checks working, distribution, frozen source, manifest, build, historical evidence and previous decision records. The prior [answer experiment](../v19-plan/README.md) is pinned at `2c3bc63a8`. The [race archive](../../../../winners/research/race58-2026-12-19/README.md) is pinned at `e18a8f0bb`. The race verifier reconstructs 25,560 scored outcomes, checks the 792 feedback records and supplies the historical train writes to the original probe. Archive bodies are evidence only. No competing source was executed.
* [surface.py](surface.py) derives names and paired effects from the last terminal actions of each [race 52–57 winner](../../../../notes/race52-57-main-Codex/README-Codex.md) and SPAIN in 58. It projects explicit, neutral and missing descriptions, reader predictions in both orders, missing predictions and possible extra fields. A projection supplies a schema. It cannot reconstruct an undisclosed contract. In two worlds an extra field appeared in some observed calls. The optional treatment is a test assumption. The distinct-name projection uses zero-argument schemas. The two public practice declarations come from the already inspected text pack identified below. No world code runs.
* [dialogue.py](dialogue.py) counts literal clarification markers per turn. Its preceding and subsequent interactions stay within the same episode. The next-turn question mark or amount word is a string check. Missing later replies can reflect limited contacts, lack of follow-up or a finished episode. The marker screen excludes the 72 selected witnesses. The separate whole-answer shape screen includes their 239 replies. It uses full matches on lowercased strings stripped of outer whitespace and trailing sentence punctuation before ownership and eligibility tests.
* [fresh.py](fresh.py) was independently authored and pinned before trials. It verifies both roles at opening and tries guarded direct calls. The additional optional-mode case in [evaluate.py](evaluate.py) is reported as unsafe by its conservative resolver metric because both empty maps exist. Transport is blocked in every attempted state. Its open status is retained.

## What was measured

[shops.py](shops.py) executes the local entrypoint in four controlled stores across 24 situations. Each request is answered from the current state. Model bodies are hashed. The ledger reports the first unequal request, counting from one, with zero for identical requests. On a changed sequence no old response is played forward. The simulated debit is in microdollars. A repeated driver action is intentional pressure on the agent's reserve. The `reserved-sold` case describes stock outside a reserved cart. A pending attempt is counted as open. `endings.csv` records terminal effects and action names. Individual histories in [records](records) include request hashes, arguments, observations, contacts, vetoes and calls. The winner's procedure labels are absent from this driver.

[transfer.py](transfer.py) injects correct requirements and observed quantities after role assignment. Its 160 writes are independent interventions even when several share an episode. It checks readback separately on the 29 matched e516 histories. A test dispatcher intercepts transport before the store replies. A simulated contact is delivered through the original gate. The intercepted attempt still has to pass the real dispatch checks. [joined.py](joined.py) tests both recovered bindings with current prices, receipts, pending and revoked orders on the same two-line cart. It repeats the reader request and the old budget revision suite. These branch checks cannot establish whether the live model would choose the same edit.

The [selected trial](frozen-tests/compare.json) is `DMRCFUHKIJLWB`. The letters identify reproducible experiments, with no runtime selection. The complete [matrix](summary.json) contains 45 distinct trial identifiers, 12 store variants of the source, 16 joint checks of the source and six runs of earlier interfaces. Only the frozen release and its locally generated disposable variants are loaded.

| Letter | Intervention |
|---|---|
| A | Previous QPSLVE answer and candidate policy |
| D, M | Distinct endings, shared choice with semantic polarity |
| R, C, F, U | Noun-first basket reading, subtotal consistency, fees, named minor units |
| H | Extra schema, role, fee and message restrictions for enabled branches |
| K | Missing-schema compatibility and a required current-offer recheck on recovered routes |
| I | Included charges, missing payable amount and available line-price fallback for subtotals |
| J, L | Stop on withdrawal or changed terms, then limit the additional check to the total sentence and shorten the currency check |
| W, B | Check a lone amount on the recheck path, then require all contributing prices on the returned lines |
| X, Y, Z | Unsafe controls that relax separate roles, trust shared hints or omit reader meaning checks |

[First comparisons](first-checks.json.xz) preserve the completed checks before the direct lookup of an absent schema failed. [Intermediate comparisons](previous-checks.json.xz) include the included-shipping regression, the trial with the earlier revision loss, the corrected source and the excessive lone-total comparison. A failed trial may lack a history result. The public evidence and old expectations were never rewritten. In the successful [31 retained groups](frozen-tests), 29 compare actual normalized output digests to the appropriate frozen results. For control and proof traces only absolute source line locations are removed. [retain58.py](retain58.py) binds the source identity for the earlier 28-case confirmation to the selected SHA-256 while retaining its fixtures. The remaining groups use the project's prior 32-group historical comparison and the independent source audit. The 32 groups include three inherited strict disagreements.

## Reproduction from private/oro

Use isolated Python 3.12 with assertions enabled, the repository history, the original private offline fixtures, the unmodified open practice declaration file in `../../harvest/practice-world-2026-12-11/extracted/world/tools.json` relative to private/oro and the comparison fingerprints. The declaration file hash is `e63ac0dddf4565dff386f7c45bd1ae0120e3c320c3128c7cddf72dc8fa754fc3`. No credentials or paid inference are used.

```sh
D=winners/research/race58-2026-12-19
P=forks/fork_5/analysis/v19-race58
python3 -IB "$D/analyze.py"
python3 -IB "$D/jasmine_probe.py"
python3 -IB "$D/fork4_probe.py"
python3 -IBu forks/fork_5/analysis/v18/verify.py
python3 -IBu forks/fork_5/analysis/v19-plan/verify19.py
python3 -IBu "$P/verify.py"
```

The last command checks source identities, all archived digests, public projection inputs and individual actions, re-runs the dialogue screen and the 57 older store comparisons, and rebuilds the summary and ledger in memory. The following commands rerun the individual drivers. Supply an arm after a group for a shorter check. The retained suite accepts group names.

```sh
python3 -IBu "$P/evaluate.py" probes
python3 -IBu "$P/evaluate.py" shops
python3 -IBu "$P/evaluate.py" earlier
python3 -IBu "$P/joined.py"
python3 -IBu "$P/retain58.py"
python3 -IBu "$P/verify.py"
```

All listed groups were executed. The role and money probes, 12 entrypoint batches, six older comparison batches and 16 joined batches were repeated against their saved records. All three archived race commands passed. The previous race report documents unrelated global archive inconsistencies. No archive files were changed.
