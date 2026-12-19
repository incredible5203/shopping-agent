# Cross-world decision evidence for fork_5 v20

[Decision and rollback plan](../../update-plan-agent-v20-Codex-2026-12-19.md) · [Prior protocol](protocol.md) · [Frozen control](../../agent_v19.json) · [Summary and input hashes](summary.json) · [Answer pairs](answers.csv) · [Shop pairs](endings.csv)

The only release input is the frozen v19 source. Its SHA-256 is `19c7d990e30505a47a127eb604d1e476ee7ceb2b67cb4551ac0e21adc50f3508`. [core20.py](core20.py) also checks the working and distribution files, build and freeze commits, original release record and prior evidence. [The inventory](dependencies.json.xz) lists direct references, callers and state for the 1,130 definitions and 520 fields. Class names on dynamic calls are conservative static approximations. The [selected trial](data/short-local-single-QPSLVE-safe-verified-cashREF-bound-fee/compare.json.xz) has 899,676 bytes and SHA-256 `7c1d03563733da412fee6e7d46b5b5556751b982de35bcd2534dbeaeaae7bf5e`. It is generated in memory. Keep the source, distribution, v19 snapshots and previous expectations intact.

## Reading the evidence

* [worlds20.py](worlds20.py) extracts the recorded traces of one historical winner per race from local files, with inputs pinned in [worlds20.json](worlds20.json). The comparison is conditional on visible pages and identifiable final baskets. Unknowns stay in their own rows. Neither missing category text nor matching carts identify the private intent. [Store strategy](../../../../notes/store-strategy.md) and [the historical product-inspection review](../../../../winners/notes/2026-12-03-REIGN.md) motivate provisional grouping and separate evidence per category.
* [profile20.py](profile20.py) supplies the brief, candidate rows and attempted cart. An observed dispatch is intercepted. [evolution20.py](evolution20.py) supplies a sequence of pages, order reversal, label disappearance and return, and a moved item. [spectrum20.py](spectrum20.py) starts with the proposed decomposition and inspects line preservation only. [scope20.py](scope20.py) isolates the competing classification and assignment changes. None estimates end-to-end search performance.
* [trial20.py](trial20.py) replays the prior answer, interface, purchase and stress drivers on new source bytes. The paired answer ledger has 1,298 row keys across reused scenarios. The independent 28 in [trace20.py](trace20.py) follow those decisions. Its earlier counterpart, `last`, is already inside the 1,298. In both sets a model reading, fixed tool suggestion or initial state may be supplied. The local responder runs again after any divergence. [The 14 traced pairs](trace.json.xz) have identical ordinary and traced records. Their `entry` value distinguishes the ten `agent_main` runs from four prepared probes.
* [products20.py](products20.py), [paircheck20.py](paircheck20.py) and [combined20.py](combined20.py) exercise the actual miner loop on scripted briefs and proposals. Read the [108 and 26 cases](products20.json), [60 title and availability cases](paircheck20.json) and 180 catalogue crossovers separately. [mixed20.py](mixed20.py) adds [48 deliberately difficult property controls](mixed.json.xz). The shop supplies synthetic alternatives and known eligibility. Its answer labels have no official grading authority. “Held” can mean payment was blocked, even where an ending was unavailable. “Pending” counts a sent unresolved transaction. Neither is counted as a successful order.
* [refresh20.py](refresh20.py) varies reservation status, partial locks, expiry, contact, price, stock, shape, step reserve and model recovery. [fee20.py](fee20.py) adds positive, zero-price, checkout-only and hidden billing twins. [Initial results](refresh20.json) and [fee results](fee20.json) include rejected experiments. The fee oracle is external. An attempt is a tool dispatch, with no actual payment. All costs and timing in these runs come from local drivers.
* The 1,147 shop rows combine eight panels only for lookup. Their labels have different meanings. `first_request` is the first different model request fingerprint, numbered from one, with zero for identical streams. The two concurrent initial calls use the harness's stable ordering. Empty end fields denote a fixture that only retains terminal effects. The answer ledger records whether the request sequence changed. Full keyed observations and responses retained by each driver are in [data](data). No changed request inherits a paid transcript response.
* [layout20.py](layout20.py) compares literal-preserving source layout by AST and compiled code. [rejected20.py](rejected20.py) records why the diagnostic local-annotation removal used in earlier ablations cannot be released. The word `space` and early bare trial labels identify that diagnostic baseline. `layout` and `short` use AST-equivalent spacing. `short` protects changed methods and explicitly return-annotated signatures. A first classifier call broke a zero-argument test double. The `single` change restores that contract for multi-line orders. `bound` prevents unequal stock and available-count substitution. The incomplete alternative runs and [failed comparisons](rejected.json) are negative evidence. Do not treat them as release controls.

## Reproduction from private/oro

Use the repository Python 3.12 environment with assertions enabled. These commands do not call live inference or modify a release.

```bash
P=forks/fork_5/analysis/v20-plan
A=short-local-single-QPSLVE-safe-verified-cashREF-bound-fee
python3 -IBu "$P/verify20.py"
python3 -IBu "$P/worlds20.py"
python3 -IBu "$P/evolution20.py"
python3 -IBu "$P/spectrum20.py"
python3 -IBu "$P/trace20.py"
python3 -IBu "$P/mixed20.py"
python3 -IBu "$P/rejected20.py"
```

The verifier recomputes the plan, source identities, caller map, paired outcomes, retained checks, input hashes and both CSV files from recorded data. To execute the selected source on the full panels as well, run the following. The historical comparison relies on the same pinned peer inventory and comparison cache as the v19 audit.

```bash
python3 -IBu "$P/trial20.py" "$A" paired
python3 -IBu "$P/trial20.py" "$A" more stores controls paths holdout edges proof
python3 -IBu "$P/trial20.py" "$A" older profile evolve products challenge pairs combined
python3 -IBu "$P/trial20.py" "$A" quotes refresh bill fees
python3 -IBu "$P/trial20.py" "$A" probes shops earlier joined oldstores prices reasons traces
python3 -IBu "$P/trial20.py" "$A" history stress compare
python3 -IBu "$P/trial20.py" v19 paired
python3 -IBu "$P/trial20.py" v19 older profile evolve products challenge pairs combined quotes refresh bill fees
python3 -IBu "$P/products20.py"
python3 -IBu "$P/paircheck20.py"
python3 -IBu "$P/refresh20.py"
python3 -IBu "$P/fee20.py"
```

For other recorded arms pass a directory name under `data` and the required result keys without `.json.xz`. For example, `python3 -IBu "$P/trial20.py" axis paired` replays the large classification regression. The four `profile-*.json.xz` files are the initial classification-only screen produced by [profile20.py](profile20.py). The historical chain preserves three inherited strict disagreements and checks the seven source-dependent digests and preceding public digest. Older line numbers move with edited source. The control and call traces are compared after dropping only their absolute locations. A changed `brand` path must equal the corresponding paired answer run. The old 96 stores, 78 price cases and 79 earlier quote cases must match exactly.

The [frozen verifier](../v19/verify.py) passed its 39 groups. The four private suites passed 144 tests using the dependency location described in [v19](../v19/README.md). These are separate from the reversible source tests. No archived miner, practice world, official grader or live model is executed by these scripts. An authorized future implementation still needs a committed-input build and a fresh current-peer audit.
