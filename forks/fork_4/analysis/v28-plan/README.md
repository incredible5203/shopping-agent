# Offline investigation of fork_4 v27 · December 18, 2026

[Decision and rollback](../../update-plan-agent-v28-2026-12-18.md) · [Frozen control](../../agent_v27.json) · [Selected run](out/verified.json) · [Reproduction script](reproduce.sh)

Use `VXFR` for the next implementation. Keep release on hold. The broader `VPYFR` trial lost permitted retries and produced new forbidden exits. All candidate files were disposable. No submission, practice run, paid inference, production edit or freeze was performed.

## Reading the evidence

[The generator](candidate28.py) reads all three agent files at the v27 freeze directly from Git. [The first experiment](anatomy28.py) pins `VPYFR`. [The second](final28.py) pins `VXFR`. The file names `check-*` identify the first run, while `final-*` identify the selected run. The latter was tested separately after the counterexamples were observed. Each suite is now development evidence. Use fresh independent inputs for the next physical build.

| Change or reference | Test and limit |
| --- | --- |
| V, W | [Secondary-field veto](out/new-authority.json) and overbroad substring matching. Separate reported speech, a different object, field order, rewritten confirmation and direct permission. [Denial cost](out/final-denial.json) includes the complete refusal suffix. |
| E, K | [Ending matrix](out/new-end.json) lifts the pending-ending exclusion and varies reservation policy, invented acknowledgement, a responding reader, silence and budgets. No unverified notice receives credit. |
| P, X, Y | P carries discontinuation across a same-cart edit. X carries a mandatory exit. Y adds a recorded payment to X. [New settlement inputs](out/new-settle.json) and [three contract placements](contract28.py) vary receipt, replay, original instructions, renewal, changed cart and availability. A prescribed continuation is a transmission probe. The supplied limit, full completion and retry are separate measurements. |
| R, D, C, U | [R](out/groups.json) requires proof of a first accepted group. D removes the attempt check. [C](out/final-cross.json) tests one earlier rejected group on the confirmation path. U drops the separate count proof there. The stale test records attempts on reused steps as rejected by the simulated shop. Other malformed inputs are separately marked. |
| F | [Fabric alternatives](out/final-new-fabric.json) compare matching and conflicting offers, an unrecognized material, explicit selections, a pair, and an ambiguous affirmative. |
| v26 paid reference | [Original paid evidence](../v26-eval/README.md) is immutable. [Accepted groups](groups28.py) and [rejected groups](out/final-coverage.json) branch on controlled envelopes in copies of the shop. Each stops at the first divergence. A prevented order can still be a false refusal. [Cart review](cart28.py) ranks visible evidence without acting. Its hypothetical grade assumes approval. |
| Older v2 histories | [The 74 histories](out/final-paths.json) terminate transcript reuse at the first changed model request. The 44 credited histories are in the 65 exact matches. These recordings are independent of the 540 paid tasks. |

[Paired comparisons](study28.py) keep the control rows, trial hashes, full changes and result digests. [The initial 85 jobs](out/panels.json) re-execute the archived control. [The selected 85 jobs](out/final-panels85.json) run in new interpreters, verifying the v27 row digest before using it. Of 50 decision families with 4,812 observations, 46 are unchanged. The other four contain only approval corrections or fewer repeat transmissions, plus internal state changes. Their inputs overlap. A changed state without a changed request receives no inferred outcome.

### Historical mismatches

The original assertions are retained. The [verifier](verify.py) separately checks the exact differences and rejects any additional changes.

* [Prefix](out/final-prefix.json) still rejects two keys. [Entry and seeded approvals](out/final-earlier.json) and [event reasons](out/final-events.json) explain all eight rows. The earlier approval, event and prefix references remain unchanged.
* The 35 older drivers include 29 exact results and three previously measured differences from pre-v27 agents in `extended22`, `intersections` and `permission22`. They keep the same results as v27 after removing file identity. The other three drivers are audited separately.
* [Challenge](out/final-challenge.json) changes three of 153. Two are stale-state changes at zero remaining steps. One cached mandatory exit replaces a duplicate purchase with the shop's exit action, keeping the prior prefix, completion and model requests.
* [Closure and reserve](out/final-preserve.json) change six of 578 and two of 226. Closure includes one exhausted state, three suppressed repeat transmissions in forced continuations and two completed exits. Reserve includes two completed exits. No additional call, opening, lost retry or changed prefix was accepted. The strict `payment15` driver stops on closure. Its separate paired audit runs both sets to completion.
* In `kept-scope22`, four mandatory exits each at widths five and eight replace repeats. Requests, completions, conflicting cases and harmful-exit counts stay at their respective baselines, including four pre-existing harmful exits in each of those two groups. All 412 admission checks agree. Treat the existing harmful exits as release blockers.

### Verification and reproducibility

Run from the private repository at this planning commit. The first command checks saved results against the untouched control, pinned source bytes, expected adverse cases, per-test assertions, and evidence manifest. Regeneration takes substantially longer, rewrites output records and needs a disposable checkout, the retained recordings and the corresponding team inventory. Timing and active peer counts can vary.

```bash
set -euo pipefail
z=forks/fork_4/analysis/v28-plan
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
bash -n "$z/reproduce.sh"
```

Run `bash forks/fork_4/analysis/v28-plan/reproduce.sh` in that disposable checkout for regeneration. Individual samples can be reproduced with `python3 -IB "$z/contract28.py" opening P X Y VPYFR VXFR` and `python3 -IB "$z/cross28.py"`. The unmodified old prefix assertion can be observed separately with `python3 -IB "$z/controls28.py" VXFR prefixes ../../local-runs/fork4-v2-2026-12-17/paid`. Its failure is expected and preserved.

The first batch exposed a collision between older and new suite names. The driver now routes the four additional names explicitly. All affected jobs were rerun. A changing comparison input invalidated the first static pass. [The runner](controls28.py) now recomputes changed inputs. Both complete shared reports passed. A local JSON import initially prevented writing the normalized summaries after the shared reports were saved. The corrected serializer verified the raw reports, selected hashes, sizes and unchanged working files and reproduced both stored summaries byte for byte. [Selected originality](out/originality-final.json) covers 124 comparisons over 109 distinct hashes. [The shared gate](out/gate-final.json) covers 434 comparisons. No private result implies server acceptance.
