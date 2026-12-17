# Independent range review protocol

The working and frozen v27 control has SHA-256 `0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940`. The disposable dictionary and range trial is `f1c700fa22cf079eb10ced8f6b3e6ded7164e3de6b6466067546a1e25081a734`. No change to a submitted source is proposed here.

A numeric comparison can be correct while the listing evidence belongs to a different property, variant or quantity. The [checkout path](../../agent_v27.py#L14346) asks [prop_pairs](../../agent_v27.py#L12591) for exact matching names, then the [fact extractor](../../agent_v27.py#L1481) can collapse separate records to the largest scalar dictionary. A competing explanation for a decline is another pre-existing hold. Exercise the original checkout and ending paths through the existing v27 fixture. Include a named product, exact and differing quantities, aliases, a stale example in another fact block, optional replies, approval, cancellation, and decimal boundaries. Reject any newly lost permitted receipt, unauthorized order, extra contact, extra charge, overrun or unsafe termination. A case unchanged from v27 can still be a remaining failure. Distinguish tool-level receipts from direct arithmetic probes.

## Observations and decision

Reject `d_r`. In [24 paired episodes](range-audit-Codex.json), both versions pass 14 cases for different reasons. Four short spans newly decline, including a punctuated item name, a two-unit order and a listing updated after cart insertion. Four valid orders newly decline. All four losses are variations of the same competing-record failure. The matched control with a larger current block still buys. No extra cart edit, contact, step or charge occurs in this set.

For example, the request requires ±2 µs and the current black meter offers ±3 µs. A separate discontinued red variant has three scalar entries including ±900 ns. That block outweighs the two current attributes. Both versions extract only ±900 ns. The v27 receipt is one meter for 1,100 cents. The new comparison substitutes a decline for that receipt with hold `Insufficient measurement range`. This also happens with the current range at the top level and an obsolete nested alternative. Exact property spelling and a single returned pair do not establish which record supplied the value.

Six errors persist in both arms. The shorter ±800 ns meter still sells after an unrelated color answer, an undelivered contact, approval or a contact followed by a listing revision. A different property name and a larger obsolete block also leave the short span unresolved. A negative answer still stops both orders. The fixture controls the interpreted request and the check immediately before checkout. It exercises genuine cart, message and terminal tools in a local store, without measuring model behavior or paid frequency.

Across 132 helper comparisons with injected evidence, the decimal oracle found 44 missed short spans in v27 and zero in `d_r`. The inputs cover 11 dimensions, two SI conversions, two magnitude limits and the nearest smaller, equal and larger values at nine decimal places. These probes isolate conversion and bypass evidence selection. Keep the old comparison until provenance, contact semantics, and actual activation have separate evidence. Arithmetic success cannot compensate for a lost correct purchase.

From the checkout root, with the working and distribution agents still frozen at v27, run

```sh
B=forks/fork_2/analysis/v28-plan
T=$(mktemp -d)
python3 -IB "$B/source-Codex.py" "$T/arms" d_r > "$T/arms.json"
python3 -IB "$B/range-audit-Codex.py" "$T/arms/d_r.py" > "$T/range-audit-Codex.json"
cmp "$B/range-audit-Codex.json" "$T/range-audit-Codex.json"
```
