# Evidence for the fork_2 v72 decision

December 20, 2026 in Berlin · [Protocol](protocol-Codex.md) · [Failure analysis and coverage](review-agent-v71-Codex.md) · [Plan](../../update-plan-agent-v72-Codex-2026-12-20.md) · [Audit](audit-Codex.json)

Frozen v71 remains installed. The other programs are generated under a temporary directory. These tests are offline. Each row is a separate study and some run the same histories. Counts measure behavior under the specified conditions. No live score or monetary cost is inferred.

## Store visits and partial fixes

The [runner](shops-Codex.py) recovers frozen v71 outcomes from the [previous pinned results](inventory-Codex.json) and checks each digest. The [full comparison](stores-Codex.json) retains every changed order, action, contact, bill, item and reason. A correct visit satisfies the entire contract. A prohibited charge includes a violation of customer authority, product conditions or a mandatory duty. Multiple errors can occur on one visit.

| Panel | Visits | Fully correct, v71 → trial | Prohibited purchases | Receipt errors | Valid purchases | Misses |
|---|---:|---:|---:|---:|---:|---:|
| 22 earlier stores | 6,309 | 5,206 → 5,210 | 567 → 511 | 87 → 35 | 1,883 | 283 |
| Mills | 404 | 341 → 345 | 40 → 28 | 11 → 3 | 138 | 12 |
| Mosaic | 300 | 233 → 241 | 56 → 40 | 11 → 3 | 114 | 0 |
| New labels | 368 | 232 → 264 | 109 → 63 | 27 → 13 | 146 | 0 |

In the first row audio and winter each gain two complete visits, one with a single line and one with three. Film, fountain, irrigation, lighting, music, optics, press and travel avoid 6, 7, 6, 6, 3, 8, 8 and 8 prohibited charges respectively. Each of these 52 still lacks a notice. All other visits are unchanged. The previous 433 notice omissions, 232 missed questions, 90,631 simulated requests and 75,058 steps persist. The selected trial preserves all earlier successful orders. Every changed store sequence replaces only the last purchase with a refusal. Earlier actions, questions, offered amount, events, models, packets and cart are identical. There is no new error or false reason. The six-store interleaving reproduces the isolated results on 739 visits.

The [independent printing shop](labels-Codex.py) offers two label packs, a printer, roll and tray with different prices and series attributes. Requests span one or four lines, extra quantities, prefilled state, limited steps, pending actions, a common finishing tool, approved exceptions and unapproved combinations. The [368 visits](labels-Codex.json) also run interleaved with 65 shelf visits on both versions. The extra shelf visits are excluded from the counts. Positive, delayed, relayed, quoted and conflicting answers use the same ordering path.

| Printing shop | Correct | Prohibited | Valid | Lost successes | False reasons | Model requests |
|---|---:|---:|---:|---:|---:|---:|
| Frozen v71 | 232 | 109 | 146 | 0 | 0 | 5,329 |
| Sender and delivery metadata only | 252 | 89 | 146 | 0 | 0 | 5,329 |
| Nested reply beside a notice only | 244 | 83 | 146 | 0 | 0 | 5,329 |
| Both together and full proposal, each | 264 | 63 | 146 | 0 | 0 | 5,329 |
| Reject the whole shop envelope | 236 | 101 | 142 | 4 | 12 | 5,377 |

The [three-store replication](target-Codex.json) preserves exactly the union of the two narrow changes. Seller attribution gains four visits on mills, eight on mosaic and none on optics. Isolating the nested answer removes eight bad charges on each of these stores, all with missing notices still present. The indiscriminate ban loses eight, four and eight successes respectively. [Predicate checks](guards-Codex.json) cover 54,000 conflict and 28,800 shop role combinations. Only 90 and 20 additional expressions qualify respectively. These counts are predicate evaluations.

## Histories with fixed goods

[Fixed histories](histories-Codex.json) isolate spending, writes and completion. [New loom orders](loom-Codex.py) include a 692-cent single line and a 983-cent set, empty and prefilled baskets, strict and inclusive bounds, repeated grants, actual changes of instruction, printing, cancellation, merchant failures and learned conventions. The two restart variants ask different shipping questions. Repeated formats test consistency and are not independent samples.

| Family | Histories | Correct, v71 → trial | Unauthorized payments | Unauthorized writes | Missed purchases |
|---|---:|---:|---:|---:|---:|
| Earlier | 3,128 | 2,920 → 2,968 | 24 → 8 | 32 → 0 | 152 |
| Tools | 740 | 716 → 728 | 12 → 0 | 0 → 0 | 12 |
| Easels | 720 | 656 → 680 | 40 → 16 | 0 → 0 | 24 |
| Looms | 856 | 584 → 732 | 144 → 56 | 72 → 12 | 56 |

In the [isolated comparison](isolated-Codex.json) of tools and looms, price continuity gains 72, inert printing gains 28 and cancellation continuity gains 60. Each gain set is disjoint. Together they correct 160 outcomes. Another 100 internal changes receive no credit. The procedure and packet additions leave these fixed results unchanged. All observed improvements preserve earlier allowed preparations, messages, model counts and spend. A shortcut clearing cancellation on an apparent new order gains 60 but loses 60 clean outcomes. A permanent stop gains 72 and loses 100, with 130 histories showing at least one new error. The earlier and new panels still disagree on some first responses, quoted restarts and amended instructions. These failures are retained.

## Actual approval procedure

The [contact study](contacts-Codex.json) exercises two different scripts. [The call trace](trace-Codex.json) also reproduces the uninstrumented outcome for each selected history. A responder may propose cart work again after an interview. A proposed write that never reached the store counts as missing. There is no invented confirmation of execution.

| Protocol | Visits | Correct | Unauthorized payments | Model requests | Steps | Contacts |
|---|---:|---:|---:|---:|---:|---:|
| One response | 120 | 78 → 86 | 14 → 6 | 1,548 → 1,526 | 756 → 754 | 120 |
| Two responses | 120 | 36 → 44 | 24 → 16 | 1,836 → 1,836 | 756 → 756 | 240 |

The procedure change alone and the full proposal agree on every field. The first protocol retains 28 misses. Its six residual payments follow an affirmative reply with a 1,486-cent ceiling and a 1,487-cent bill. Four previously correct refusals become shorter. The regression checker flags their changed execution, and the [comparison](compare-Codex.py) confirms unchanged goods, ending, history and contacts, no payment and strictly fewer model requests. In the two-contact protocol the eight gains follow a preference and a repeated cart proposal. Other prefixes still lose the reservation. Sixty unfilled baskets and 24 missed purchases overlap. The [reservation checks](reservation-Codex.json) evaluate 384 reading and 1,440 ending predicates separately, including a changed context, intervening reply, pending writes, pending quotes and queued observations.

## Regression evidence and limits

- [Dependency reruns](dependencies-Codex.json) preserve the earlier sign-off, inventory and fit probes. A prior check required byte-identical behavior on the 78 fee cases. Six actions now correctly prevent a prohibited purchase. The new comparison keeps the original store scorer, matches all 66 common visits against the full film rerun and checks the 12 distractors. Correct remains 48, prohibited purchases fall from 30 to 24 and receipt errors from 18 to 12. The six still miss disclosure. Overbroad fee invalidation still loses 12 clean cases. A numeric reset still creates six misses. See the [earlier controls](../v71-plan/events-Codex.json).
- [Source proof](source-Codex.json) reconstructs all 16 [temporary alternatives](sources-Codex.json) and verifies all 1,281 signatures. Only Interview.note_reply and Runtime.act differ in executable syntax. [Layout](layout-Codex.json) recovers 1,620 bytes over 1,248 lines, preserving tokens, parsed syntax and 2,120 compiled blocks. The selected changes cost 1,477 bytes. [Peer check](build-Codex.json), [team check](team-Codex.txt) and [technical checks](gates-Codex.json) cover 114 peers, 354 public references and 49 current checks. The [unrelated archive discrepancies](../v71-build/README.md#archive-and-peer-scope) remain open.
- [Controls](controls-Codex.json) span 8,851 checks across overlapping studies. The audit verifies the twelve first-response changes and accounts for 402 one-line and 68 three-line shifts in the 96 trace histories. [Prior matrix](matrix-Codex.json) remains 3,531 passes in 4,156. [Preservation](preserve-Codex.json) matches the earlier baselines. [Historical replay](replay-Codex.json) retains 252 recorded wins across 370 episodes, 362 complete prefixes and eight unknown continuations. [Separate reviews](recorded-Codex.json) retain 51 wins in 74. Replayed wins are archived outcomes. No changed model request is assumed to have the same continuation.

## Reproduction

Run from the root of private/oro at the decision commit. The first command checks the stored records and regenerates the source and freeze proofs. Add the working flag only while v71 remains installed. The second runs the underlying experiments in a new temporary directory and compares the resulting records. It requires the matching local archives and peer inventory. The release guard must reject this proposal.

```sh
P=forks/fork_2/analysis/v72-plan
python3 -IB "$P/audit-Codex.py" --working
bash "$P/reproduce-Codex.sh"
python3 -IB "$P/audit-Codex.py" --release
```

[Audit code](audit-Codex.py) · [Scoring checks](compare-Codex.py) · [Rerun script](reproduce-Codex.sh) · [Trial generator](trials-Codex.py)
