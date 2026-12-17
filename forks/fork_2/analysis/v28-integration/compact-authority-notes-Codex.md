# Size reduction inside the combined checkout trial

The [transform](compact-authority-Codex.py) takes the pinned `odank` reference from 903,212 to 902,894 bytes. These 318 bytes are independent of savings to the common agent. This isolated copy still needs 2,895 bytes removed to reach 899,999 bytes.

| Method | Bytes saved | Reason the decision is preserved |
| --- | ---: | --- |
| `Request.read_budget` | 37 | The split always returns at least one segment. Unpacking gives the order and a fresh list of remaining clauses. Removing an explicit budget from that private list keeps the order of every later condition. |
| `Request.request_scope` | 40 | A numerical ceiling and an inscription both continue without clearing a pending revision. The only intervening branch requires an exact waiting instruction, which cannot match the ceiling grammar. |
| `Interview.note_reply` | 241 | The price and mandate checks use the same normalized text, delivery envelope and whole question. The price update still precedes mandate changes. Empty normalized text cannot match the price grammar. The first-reply or released-mandate requirement, unit check and strict boundary stay intact. |

## Independent checks

The [checker](compact-authority-check-Codex.py) compares both complete sources. The AST outside the three bodies, method signatures, set of 2,289 string values and 443 formatted-string nodes matched. Reversing the three transforms produced identical bytes. The [report](compact-authority-check-Codex.json) pins both sources and records the digest of each group.

All 7,193 focused probes matched. These include 72 budget requests, 6,561 ordered four-clause sequences and 560 reply combinations across five mandate states, prior contact, question type, reply format and failed delivery. Three isolated mistakes were detected. Dropping the last budget clause changed 6 probes, omitting the neutral ceiling changed 1,314, and accepting a price after an ineligible prior reply changed 24.

The local store returned matching records on 962 checkout exercises, including one- and two-item paths, direct and finishing routes and prefilled carts. Eight injected quotes also matched. Both copies satisfied 872 of these 970 expectations. The same 98 misses remain, including 40 price revision cases. Matching behavior establishes preservation on this sample. It gives no assurance of full payment safety or live performance. No paid calls were made.

## Reproduce

Run from `private/oro` with Python assertions enabled. Both a direct run and a clean regeneration produced the archived report byte for byte.

```sh
I=forks/fork_2/analysis/v28-integration
P=forks/fork_2/analysis/v28-authority
T=$(mktemp -d)
python3 -IB "$P/trial-Codex.py" "$T/expanded" odank > "$T/manifest.json"
python3 -IB "$I/compact-authority-Codex.py" "$T/expanded/odank.py" "$T/compact.py"
python3 -IB "$I/compact-authority-check-Codex.py" "$T/expanded/odank.py" "$T/compact.py" > "$T/results.json"
cmp "$I/compact-authority-check-Codex.json" "$T/results.json"
```
