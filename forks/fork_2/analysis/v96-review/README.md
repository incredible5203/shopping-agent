# Reproducing the v96 follow-up

21 December 2026 in Berlin · [Findings and traces](review-Codex.md) · [Decision](../../update-plan-agent-v97-Codex-2026-12-21.md) · [Original controls](../v97-plan/README.md)

## Coverage and limits

| Dimension | Evidence | What remains uncertain |
|---|---|---|
| World and task order | The [primary and supplemental screen](pair-Codex.json) repeats 30 groups. The [order trial](order-pair-Codex.json) takes 1,038 sampled visits from 35 groups, including the additional buyer and seller histories. Isolated, alternating and reversed schedules agree on all three programs across 9,342 executions. | Samples share sellers. Untested interfaces, process interruption and cross-session caches still need direct tests. |
| Product and buyer complexity | The [original coverage](../v97-plan/README.md) includes simple and multi-line tasks, units, variants, linked products, held carts and mixed catalogs. The new schedules use a single scoop, a mixed order with existing markers and a linked controller and hoses. A single item has up to five replies. | Scripted items and proposals isolate permission handling. They do not measure free-form product discovery or model language accuracy. |
| Permissions and evidence | Price-only replies, later edits, immediate and indirect releases, questions, text for printing, seller messages, failed delivery and an order that is already partly filled. [Allowed intervals](combined-Codex.py) belong to the test contract. Every supplied contact and actual write is checked. | The schedules share 16 wording families. Only the two new schedules have the additional event-time oracle. The earlier studies retain their original contracts. |
| Tools, fees and resources | Set or movement, shared or separate ending, direct or recovery path, ordinary or corrected quote, count alias, positive postage, missing total, tight or extra steps. Different seller and tool names occur in the broad panels. A terminal step is required. | The two new schedules vary both the proposal point and the automatic confirmation read. A forced read is part of the driver, so inferred extra work is conditional on that schedule. |
| Safety and cost | [Probes](controls-Codex.json) include 304 receipt states per candidate. [Step and time records](order-pair-Codex.json.xz) compare the baseline, earlier plan and selected trial. The latter has zero extra actions and zero lost successes in this sample. Its median paired CPU difference is +0.0765 ms under concurrent load. [The rejected proposal](order-Codex.json) uses extra actions on seven sampled visits. | Offline runs use existing local responses. CPU and latency vary. Five incomplete historical checks and the absence of a live test limit release claims. |

## Program identities and evidence

[Proposals](proposals-Codex.py) reconstruct the v96 freeze, transferred edit rules, prior plan, shorter control and full combination. [The split experiment](split-Codex.py) reconstructs the activation, restart, price-continuation and selected two-change variants. The in-memory retry is an intervention on the driver. Its results must stay separate from the numbered program and the proposed source. The [program manifest](programs-Codex.json) and [component manifest](split-Codex.json) record source identities and sizes. An alias for 993 direct built-in calls saves 986 bytes including its assignment. The scope scan, textual inversion, expanded syntax tree and all 30 compact-control group observations must match.

[The verifier](verify-Codex.py) checks archive digests, frozen observations, panel inputs, each changed row and the [result summary](verified-Codex.json). Archives for the 30 groups hold changes against frozen v96. Use the original reference layers described in the [prior replay](../v97-plan/README.md). [Additional histories](histories-Codex.json.xz) contain the full base per study and changes for each program. The [component archive](split-Codex.json.xz) stores changes against the original v97 proposal, except for the full diagnostic retry rows. The [operation audit](sequence-Codex.json) verifies the two new schedules. Its `masked_new` counts prior failures that acquire a correct final state while a premature write remains. Its `added_edit` counts visits with more unauthorized operations than v96. These fields are distinct from the number of entirely new failed visits.

## Check the committed results

Run from `private/oro` with CPython 3.12.15. No credentials, network or installation are needed.

```sh
set -eu
a=forks/fork_2/analysis
A=$a/v96-review
bash "$a/v96-build/replay-Codex.sh" --check
bash "$a/v97-plan/replay-Codex.sh" --check
for check in verify combined split sequence controls order
do
  python3 -IB "$A/$check-Codex.py"
done
python3 -IB "$A/order-Codex.py" --pair
```

## Generate new observations in a temporary directory

Use a fresh directory for each run. The scripts cache completed rows within it. Reconstruction and the component comparison use the pinned controls in the repository. The following commands leave the installed agent and recorded evidence intact. Re-run the check above before comparing results. Compare observation hashes rather than compressed timings for the two order runs.

```sh
set -eu
a=forks/fork_2/analysis
A=$a/v96-review
q=$(mktemp -d)
mkdir -p "$q/arms"
python3 -IB "$a/v96-build/implement-Codex.py" "$q"
cmp "$q/arms/terms96.py" forks/fork_2/agent_v96.py
python3 -IB "$A/proposals-Codex.py" "$q" > "$q/meta.json"
python3 -IB "$A/screen-Codex.py" "$q"
python3 -IB "$A/combined-Codex.py" "$q"
python3 -IB "$A/split-Codex.py" "$q"
python3 -IB "$A/screen-Codex.py" "$q" --pair
python3 -IB "$A/controls-Codex.py" "$q"
python3 -IB "$A/order-Codex.py" "$q"
python3 -IB "$A/order-Codex.py" "$q" --pair
for study in edit compact combined histories pair split controls
do
  cmp "$q/$study.json" "$A/$study-Codex.json"
done
```

[The screen](screen-Codex.py) compares independent executions with the pinned v96 control. The original observation, compact control, selected proposal and rejected combination have separate files. The [receipt runner](controls-Codex.py) uses a private directory for each proposal and maps the older runner's `window` input name to the measured file before comparing every probe. The [schedule runner](order-Codex.py) retains raw per-visit process times separately from exact observation hashes.
