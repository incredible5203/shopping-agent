# Independent family external validation

The final generated agents passed **211 offline entrypoint contracts**: 105 for
single precision, 105 for multi optimizer, and one equivalent positive trace for
the unchanged mixed control. There were no failures, errors or skipped cases.
The artifact run completed in 9.95 seconds. Exact commands, file hashes,
individual scenario outcomes and trace metrics are in
[artifact-contracts.json](artifact-contracts.json); raw pytest evidence is in
[artifact-contracts.xml](artifact-contracts.xml). The earlier 187-case source-only
checkpoint is retained separately in `source-contracts.json` and
`source-contracts.xml`; it does not describe the final artifacts.

Single precision is 119,033 bytes, SHA-256
`d4c6b2e66f922a80a68a66a89c6039067e6c19d868ad89083d1c203ed528e4be`.
Multi optimizer is 116,147 bytes, SHA-256
`787bf830b87d9d5567b54cfbe87a00073b32c0a3a75e71ff6f3f44299210dcdf`.
Each generated file exactly matches its independent source. The mixed control
remains 272,012 bytes, SHA-256
`71e26ed46429e72c15c760314adb71fcd1c7466208fa5a94daa3edc67abd4394`.

The contracts cover ordinary named-kind purchases, hard predicates, exact SKUs
and quantities, final payable costs and declared charges, vouchers, per-item
catalog scope, BM25 uncertainty, competitive pruning, joint seller and stock
constraints, current approval and revisions, field binding, opening authority,
observed hidden needs, supplied numeric conversions and number formats,
references, procedural dependencies, actual cart updates, material store events,
provider/model controls and bounded idempotent delivery. Inferior competitors
remain membership-unknown in the MO2 case; a better unknown competitor still
blocks unsupported optimality. Store-profile tests verify changed inspection
order in actual tool calls, with hard conditions retained. Actual three-page
catalogues must preserve the same scope and total and reconcile all observed
IDs before proving an optimum. Missing or repeated cursors, changed totals and
contradictory scope echoes remain unresolved. Additional boundary cases cover
negative voucher thresholds, nested quote argument paths, actual read/message
effects, unscoped 403 shape rejection and indeterminate empty dispatches.

## Equivalent generic-item control

This one ordinary positive store/request is supplied to all three actual
entrypoints. The independent runtimes revalidate current offers before finishing.
These are scripted trace counts, not measured inference latency, billing or race
scores.

| Family | Inference calls | Environment steps | Finished | Purchased |
|---|---:|---:|---|---|
| single_precision | 6 | 4 | True | True |
| multi_optimizer | 3 | 4 | True | True |
| mixed_adaptive | 5 | 3 | True | True |

The single runtime uses more scripted inference calls than the preserved control
in this trace. The multi runtime uses fewer inference calls and one additional
store step. This comparison does not establish a general cost or performance
advantage. Model extraction quality, server acceptance, competition results and
future external price changes are not certified by these tests.

## Limited paired pre-refactor checks

Each family's own development artifact from Git commit `9fff25e` is read as
data. The test verifies normalized AST equality with the unchanged current
mixed artifact, then executes that preserved artifact with the original family
argument. The historical family artifact and archived winners are not executed.
One generic-item purchase and one out-of-stock case per family have the same
purchase/non-purchase outcome before and after the rewrite.

| Family and scenario | Previous calls / steps | Current calls / steps | Previous finished | Current finished | Purchased |
|---|---:|---:|---|---|---|
| single_precision, purchase | 5 / 3 | 6 / 4 | True | True | True |
| single_precision, out of stock | 15 / 2 | 4 / 2 | False | False | False |
| multi_optimizer, purchase | 5 / 3 | 3 / 4 | True | True | True |
| multi_optimizer, out of stock | 15 / 2 | 2 / 3 | False | True | False |

These four checks establish only those outcomes. The multi runtime explicitly
declines the known stock failure; the previous control stops unfinished. They
do not establish broad functional equivalence or general cost/performance gains.

No network provider, wallet, live environment, paid evaluation or archived winner
agent was executed. Every model and store response was supplied in memory.
