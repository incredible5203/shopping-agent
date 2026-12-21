# Reproducing the v104 review and v105 decision

22 December 2026 in Berlin · [Frozen control](../../agent_v104.json) · [Failure analysis](review-Codex.md) · [Approved scope](../../update-plan-agent-v105-Codex-2026-12-22.md) · [Questions before selection](design-Codex.md)

Run in private/oro at this commit with isolated Python 3.12 and assertions enabled. Check the original numbered file, the two source copies at its build commit, the static indexes, traced comparisons, trial selection and gate bindings.

```bash
bash forks/fork_2/analysis/v105-plan/replay-Codex.sh --check
```

For full remeasurement use a separate checkout with the same local archives and comparison corpus. Omit the switch. [The driver](replay-Codex.sh) creates a temporary directory, regenerates the analysis captures and leaves all experimental agents there. CPU times and a small set of repeated catalog reads may vary. No network inference, submission or release installation is part of the driver.

## Following an observation

* [The state table](state-Codex.tsv) gives field names, writers, readers, features, runtime counts and source locations. [Function rows](functions-Codex.tsv), [scoped variable rows](variables-Codex.tsv.xz), [conditional reads](conditional-Codex.tsv) and the [compressed flow graph](flow-Codex.json.xz) provide reverse lookup. Use the command examples below for a single field and a local variable.
* [Primary failures](ledger-Codex.tsv) give the first seller call and methods for each visit. Select the same panel and key in [cases](cases-Codex.json.xz) and the joined panel/key in [nested observations](ledger-Codex.json.xz). The nested array stores entry and return snapshots. Use the recorded end index to distinguish the callee from the next proposal. [The matched pair](first-Codex.json) and [call routes](routes-Codex.json.xz) expose the corresponding success.
* [Chronological failures](timing-Codex.tsv) count actual tool actions against completed buyer turns. [Schedules](schedules-Codex.md) group those histories and the trial outcomes. [Branch comparisons](branches-Codex.json) contain the turn number, cart rule, pause, active amount, payment-wait turn and mandate in that order. [Detailed branch records](branches-Codex.json.xz) include the buyer inputs and each observed visit.
* [Trial generation](trials-Codex.py) constructs every arm independently of the installed agent. Use [matched comparisons](contrast-Codex.json), [compound answers](buyer-Codex.json), [individual changes](effects-Codex.tsv) and [coverage](coverage-Codex.md) together. The broad report matcher is retained as a rejected control. [The selection](verified-Codex.json), [process CPU](cpu-Codex.json) and [build checks](gates-Codex.json) are bound to the same trial.
* The [store screen](screen-scoped-Codex.json) and [chronological comparison](full-scoped-Codex.json) each retain differences from the v104 observations. [Seller studies](sellers-Codex.json) and [product studies](products-Codex.json) retain the original buyer expectations and quote checks.

```bash
J=forks/fork_2/analysis/v105-plan
python3 -IB "$J/index-Codex.py" Loom.cart_pause
xz -dc "$J/variables-Codex.tsv.xz" | grep -w active
```

All panels are local and overlap. The draft candidate improves a specific permission path. The earlier order, charge and tracking defects outside that path are still open.
