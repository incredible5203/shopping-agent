# fork_2 v88 implementation evidence

21 December 2026 in Berlin · [Approved scope](../../update-plan-agent-v88-Codex-2026-12-21.md) · [Decision record](../../build-log-agent-v88-Codex.md) · [Result](validation-Codex.json)

## Identity and controls

[Reconstruction](implement-Codex.py) checks 81 tracked inputs against decision revision `d510aa3cd6ee14f0583bbb2414e454285e20612b`. It regenerates the source through both selected transformations, removes the two inserted lines, expands every private annotation and reverses the three modified source locations. The result must equal all 899,880 bytes of frozen v87. The [type check](../v88-plan/annotations-Codex.json) compares evaluated types and code while allowing the documented internal strings and module binding. The installed [builder result](development-Codex.json) matches the scratch build after substituting its destination.

The comparison inventory now includes two additional numbered paths for [the team check](team-Codex.txt), fork_4 v69 and fork_5 v50. The common builder read 142 paths using 140 unique content keys. The team check read 160 entries and accepted the same 354 public matches with zero additional overlap. The fork_4 distribution at the decision had changed to SHA-256 `ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc`. Both builders used this inventory. Use the other forks from the decision commit for exact path and content reproduction.

## What was rerun

* The [focused run](focus-Codex.sh) repeats the eight verb comparisons with their original sample sizes, six transfer arms, four protected-basket arms, five revision arms and the type checks. Every summary and compressed observation file matches the reviewed evidence. An early concurrent run had two different suites writing `transfer-terms88.json` in the same scratch folder. Its transfer comparison failed on mismatched keys. The transfer, protected-basket, revision and type checks were rerun in a dedicated directory and compared against the pinned files. The larger suite independently reproduced its own reference. The replay now always separates these outputs.
* The [retained tests](../v88-plan/retention-Codex.py) compare 1,410 edit visits, 60 interruptions, 594 dialogue, 776 weaving, two 840 hardware sets, 920 orchard and 560 spelling observations individually. The wording and movement cases include ambiguous examples. The [71 raw output digests](observations-Codex.json) additionally cover the general outcome and decision suites. The corresponding comparison checks 51 groups, 27 decision traces, 138 mixed, 74 stress and 14 minimal cases. Some suites overlap.
* The [historical check](history-Codex.py) compares 13 complete historical reports with the earlier validated run, including the 26 shops and the mixed-order replay. It checks all 470 source positions within 96 instrumented cases against the statements in both programs before comparing the trace digest. The five legacy reports keep the same failures. The 49 current local checks passed. The recorded replay used 74 archived cases, 1,392 requests and 2,569 actions. No fresh model call was made.
* The independent [Meridian experiment](meridian-results-Codex.md) has 3,072 contracts and 192 additional recipient controls. It records proposals, local blocks, actual shop calls, confirmed effects and contacts separately. The three orderings agree. The fixtures supply the purchase brief and action proposals. Discovery quality, real model behavior and live race performance remain unmeasured.

## Reproduction

Run in the repository containing `forks/` with CPython 3.12.15. The first four commands check committed records. For the last command use a disposable checkout of this freeze, the original recordings and the same peer inventory. The common builder recreates the working distribution there.

```sh
H=forks/fork_2/analysis/v88-build
python3 -IB "$H/implement-Codex.py"
python3 -IB "$H/meridian-Codex.py" --archive
python3 -IB "$H/meridian-stop-Codex.py" --archive
python3 -IB "$H/verify-Codex.py" --frozen
bash "$H/replay-Codex.sh"
```
