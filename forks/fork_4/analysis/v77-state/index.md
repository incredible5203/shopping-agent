# Follow a variable into a decision

Use this [review](README.md) with the [frozen source](../../agent_v76.py). The archived CSV files use UTF-8. A vertical bar separates lists inside one cell. The read-only lookup below joins the tables directly. Run in Bash at the private ORO Git root. The default query follows the merchant currency, the comparison function and the transport step. Use `set -- Heron.named_terms CartLines.field_answer terms` before the block to follow the preference map and its local aliases. A name such as `Heron.step` refers to a property implemented by `Runtime.step`, while the stored counter is `_EnvLane.step`.

```bash
python3 -IB - "$@" <<'LOOKUP'
from pathlib import Path
import csv,sys
z=Path('forks/fork_4/analysis/v77-state/out')
def read(k):return list(csv.DictReader((z/(k+'.csv')).open()))
functions={r['function']:r for r in read('dependencies')}
fields={r['variable']:r for r in read('fields')}
access,observed,bindings=map(read,('access','observed','bindings'))
def show(name):
    if name in functions:
        d=functions[name]
        print(name,d['area'],'line',d['line'])
        for key in ('reads','writes','possible_write','callers','calls'):print(' ',key,d[key]or '-')
        for r in access:
            if r['function']==name:print(' ',r['line'],r['operation'],r['variable'])
    elif name in fields:
        d=fields[name]
        print(name,'setup',d['setup']or 'deferred or conditional','areas',d['functions_by_area'])
        for r in sorted((a for a in access if a['variable']==name),key=lambda a:int(a['line'])):
            f=r['function']
            print(' ',r['line'],r['operation'],f,functions.get(f,{}).get('area','module'),r['receiver'])
        for r in observed:
            if r['variable']==name:print('  observed',r['line'],r['caller'],r['operation'],r['episodes'],r['groups'])
    else:
        matches=[r for r in bindings if r['name']==name or r['scope']+'::'+r['name']==name]
        assert matches,'Use a qualified field, qualified function or lexical name'
        for r in matches:print(r['scope'],r['name'],r['kind'],r['owner'],'param',r['parameters'],'writes',r['writes'],'reads',r['reads'],'deletes',r['deletes'])
for arg in sys.argv[1:] or ['Heron.money','CartGate.currency_ok','_EnvLane.step']:show(arg)
LOOKUP
```

## How to join the records

1. [Lexical bindings](out/bindings.csv) records a scope, name, binding owner, kind and parameter, assignment, read and deletion lines. The scope suffix is the first line of the compiled code object, which can include a decorator. For closures join on owner and name. Local names such as term, charge and version can denote unrelated values. Module or external references include built-ins. The compiler can reuse slots for comprehensions. Line sets are references, not execution counts.
2. [Functions](out/functions.csv) uses the source-qualified definition as key. [The dependency table](out/dependencies.csv) joins each function to its field reads, writes, possible alias mutations, callers and callees. The primary area labels organize the review. A function can serve multiple features. The 24 property implementations are included in the function count.
3. [Fields](out/fields.csv) groups inherited Heron fields by their shared receiver. It keeps helper objects separate. The first occurrence can be a read. The setup column identifies writes in initialization methods and may be empty for later writes. [Access sites](out/access.csv) supplies the exact source line and operation. An assignment binds the field. An update reads and changes it. Mutate includes edits below the field and operations on its containers. Ensure denotes a dictionary default. A possible alias write must be checked against the owner at runtime.
4. [Dispatch](out/dispatch.csv) gives candidate caller and target pairs at the source line. The pass resolves method order, explicit parent calls, property access, constructors, callbacks referenced as values and the nine initialization calls in the loop. Its [class order](out/inventory.json) is taken from the loaded frozen class. A reference does not prove execution. [Other receivers](out/receivers.csv) retain expressions without a resolved target. Matching a field name suggests possible owners only. External calls, type changes, generic helpers and callbacks can escape static resolution.
5. [Observed fields](out/observed.csv) and [observed calls](out/observed_calls.csv) record distinct cases per site or edge in the 72 frozen visits. The observer records the receiver before an attribute operation. It captures attempts, including optional reads. It cannot certify that each operation succeeded. Calls between frames on the controller thread and accesses to instrumented objects complement each other. [State changes](out/timeline.json) include one store's detailed logs and paths from all three. Each entry supplies the number of wire actions, function, event, changes since the last observation and selected arguments or results. A delta belongs to an interval. Read the source and intervention before attributing it to a writer.

## Starting points

| Investigation | Field or property | First writer or reader to inspect | Reproduction |
| --- | --- | --- | --- |
| Listing, cart and quote | Heron.rows, Heron.money, Heron.charges, Heron.payable, Heron.unclear | CartLines.basket_effect → CartGate.cart_total and CartGate.currency_ok → CartGate.quote_matches | [Unit](out/unit.json), [order of fields](out/amount.json), [counterexamples](out/contrasts.json) |
| Purchase authority | Heron.version, Heron.consent, Heron.approved_scope, Heron.told_key, Heron.proven | CartGate.message_evidence → CartGate.due → Runtime.act | [27 changes](out/revisions.csv), [live attribute perturbations](out/attributes.json) |
| Required property | Heron.named_terms, Heron.named_rows, Heron.field_review, Heron.waiting_field | CartLines.field_terms → CartLines.field_answer → CartLines.field_conflict → CartLines.basket_ok | [Shared and copied maps](out/aliases.json) |
| Delivery and payment | _EnvLane.step, _EnvLane.count, Heron.step_rows, Heron.delivered_at, Heron.sale_ok, Heron.paid_now | _EnvLane.call → Runtime.act → CartGate.payment_recorded → Runtime.blocked | [Payment](out/payment.json) |
| Contact and cost | Heron.msg_used, Heron.replies, Heron.gate_stage, Heron.pending_us, _Ticket.hold | Runtime.issue → _ModelLane.carry → Runtime.check_bill → Runtime.account. HrCore.check_duties uses Runtime.ask and its cache. | [Repeated proposals](out/adaptive.json), [chains](out/chainsY.json) |
| Recovery | Heron.cart_lines, Heron.version, Heron.read_cache, Heron.replaced, Heron.block_reason | Loom.swap_checkout, Ending.rescue_plan, HrCore.carry_out | [Swap outputs](out/aliases.json), [unchanged fixed history](out/final-history.json) |
