# Evidence for the fork_5 v25 decision · 19 December 2026

[Scope and acceptance](../../update-plan-agent-v25-Codex-2026-12-19.md) · [Frozen control](../../agent_v24.json) · [Protocol](protocol.md) · [Machine-readable results and input hashes](summary.json)

The shipped version remains v24. This directory contains disposable experiments, measurements, and a specification for the next build. No competitor implementation was run. No external inference, paid evaluation, public practice or submission was used.

## Reproduction

Run in the private repository at this decision commit with Python 3.12 and assertions on. The first command requires the seven local, read-only call logs and the qualifying replica labels pinned in [recorded.json](recorded.json). The remaining commands use the checked-in observations and prior replay data. Original logs and messages have not been copied into this directory. The old schedules include three known strict-comparison differences, `earlier`, `edges` and `panel`. Check the mapped outcomes in `retained.checks`, not the presence of the word "matched" in individual progress lines.

```sh
Q=forks/fork_5/analysis/v25-plan
python3 -IBu "$Q/recorded25.py"
python3 -IBu "$Q/compare25.py"
python3 -IBu "$Q/trial25.py" v24 scoped
python3 -IBu "$Q/trial25.py" FPLS
python3 -IBu "$Q/judges25.py"
python3 -IBu "$Q/verify25.py"
```

[Core](core25.py) checks the source, layout and bytecode. [Variants](variants25.py) assembles the proposals in memory. [Runner](trial25.py) checks old schedules, changes of order and runtime traces. [Verifier](verify25.py) compares current and frozen copies with the recorded commits and checks the audit, behavioral ledgers and manifest. Default mode compares without regenerating evidence. `--record` is for developing new evidence only. The original freeze is independently reproducible from the [release notes](../v24/README.md).

## What the files measure

| Evidence | Unit, reference and boundary |
| --- | --- |
| [Recorded replies](recorded.csv) · [Extraction](recorded25.py) · [Counts](recorded.json) | 2,233 field decisions from seven qualifying replica runs in another fork. Verify the raw request digest and response position with run and row. Empirical orders match the exact task, sorted listing IDs and quantities. A single observed category is required. The order can be a proposal. Judging this proposal says nothing certain about a later order. The model sees a processed requirement ledger. Its omissions may be shared by both checks. |
| [Sensitivity](sensitivity.json) · [Calculation](compare25.py) | Approval, refusal, error and deferral by first or last observed vote, support threshold and last two runs. `refused_right` denotes a good basket rejected. `refused_wrong` denotes a bad basket rejected. Always-yes and always-no expose selection bias. Repeated support is a count of historical labels, not a count of independent customers. The last two runs reuse tasks. They are a sensitivity check. |
| [Independent store cases](cases25.py) · [Full comparisons](coverage.csv) | 6,174 paired rows in 46 groups including 272 new controlled stores and 120 final review probes. Preserve the goal, catalogue, request limits and reference answer across arms. Change the brief, shape, cost, field, tool contract or combination. Scripted models respond to current state. The first changed request is one-based, with zero meaning none. Store actions, observed stock, actual basket, fee, contacts and terminal action are separate. |
| [Alternatives](arms.csv) · [Results by arm](data) | 3,696 comparisons reusing many of the same inputs. F, P, L and S are the four selected changes. Lowercase forms are deliberately broader or incomplete alternatives. `precedence` tests records directly. It has no checkout and is excluded from that ledger. The fifth rejected alternative is `override`. No lower-case variant or override belongs in a release. |
| [Final review experiment](judges25.py) | The same 12 scenarios with one or two lines receive five controlled CHECK responses through the entrypoint. Outcomes come from the simulated store. `loaded` includes an unobservable debit of 50 after the last visible state. Equality of visible pairs is asserted. The simulated debit is a diagnostic bound. No claim is made about a real store imposing it. |
| [Function dependencies](dependencies.json.xz) · [Observed callers](methods.csv) · [Traces](data/FPLS/paths25.json.xz) | 1,133 functions and 528 state fields in v24, plus 12 calls starting at `agent_main` that together reach all five changed methods. A static edge does not establish a dispatched action. The trace table includes only changed functions. |
| [Answer outcomes](answers.csv) · [Discovery](discovery.csv) · [Order changes](data/FPLS/order25.json.xz) | 1,298 customer decisions, 1,344 observations of discovery and retention, and 57 reused-module executions checked against 12 isolated launches per arm. Grouped, reversed, interleaved and skewed schedules exercise state isolation. These counts overlap other ledgers. |

## Interpretation limits

For the five new store panels, `correct` means a compliant payment, `held` a justified nonpayment under the fixture, `wrong` an invalid payment, `charged` a fee violation without an order and `miss` a remaining failure without an order. A miss may reflect forbidden access to the necessary evidence. No inference that refusal was avoidable follows from the reference catalogue alone. Count unauthorized debits and budget violations separately as they can overlap wrong payments. Older panels keep their original definitions, including pending and unknown. The CHECK panel uses the inherited `correct` flag for valid holds and orders. See `independent.judges` for the separate counts.

A literal price objective is graded separately from the order. The conditional, negated, optional, revised and ranking controls principally test whether a parser wrongly changes the objective. Their general non-cheapest checkout test checks requested quantities by category. It cannot certify every alternative ranking or logical branch. The approval, stock and ordinary order controls exercise the inherited procedure. Scripts use deterministic model costs and a fixed clock, with dedicated timing tests inherited from v23. Provider latency, new languages, all currency formats, arbitrary tool naming and actual scoring remain unmeasured.

The five panels contain repeated combinations. [Sensitivity](sensitivity.json) groups them by both runs' input and inventory hashes, visible observations, model request histories and reference constraints. It retains 240 different pairs out of 272 and verifies consistent classification within each group. This is a duplicate check, not an independence guarantee. Do not combine these data with race scores or with the historical model sample.
