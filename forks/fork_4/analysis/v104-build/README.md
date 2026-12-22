# fork_4 v104 local build

22 December 2026 · [Approved scope](../../update-plan-agent-v104-2026-12-22.md) · [Recipe](replay.md) · [Evidence manifest](out/verified.json) · [Panel results](out/panels.csv) · [Keyed comparison](out/ledger.csv.xz)

**Local freeze only. Release remains on hold.** No inference credentials, real merchant, paid evaluation or submission were used. All counts below concern simulated actions. A transmitted order with an affirmative fixture label does not prove a settled purchase or a live score.

## Identity and change

The [v103 control](../../agent_v103.py) at `d49ea49c844dc293a310e1d71d86ca50fa0a37c9` has 898,698 bytes and SHA-256 `9879171805dbeca15fe5c73e040236a91158f7d58301624b11b61f06c59b4d44`. The [v104 source](../../agent_v104.py) at source revision `4145f4a636e9fe9229615fe8cf96b458d97f16d1` matches the D proposal from `34747542f3224c8a25ce7b8455bebbaada69b179`. The working source and distribution are 898,917 bytes each with SHA-256 `d9e44c26fc3177e68978e7a757744213965d0408bc2d4807cded4e5c330b0760`. Strict headroom is 1,082 bytes.

Only [Request.read_request](../../agent_v104.py#L2783) changed. `agent_main → Heron → Loom.run → read_request` reaches the fallback after `read_items` and `bind_fits`. When `last` is empty and exactly one item exists, the normalized and escaped name must span the product in the original normalized `command`. A single following instruction then reaches the existing `tail` checks. They set `cancelled` or distinguish cart-only and confirmation-required through the presence and value of `cart_only`. Neither an unrecognized suffix nor a partial item name grants permission. Existing purchase defaults can still fail to recognize a stop when the draft differs. `Runtime.act` checks cancellation for edits and `stopped`, `consent`, `order_key` and `basket_ok` for payment, including recovery paths. No change was made to reply parsing, ranking, model selection, budget, retry or terminal policy. The smallest rollback is the two-line fallback.

## Action evidence

| Input | v103 | v104 |
| --- | ---: | ---: |
| Main visits | 3,128 | 3,128 |
| Main supported / unsupported / ungraded / held | 1,270 / 0 / 334 / 1,524 | 1,270 / 0 / 334 / 1,524 |
| Additional visits | 384 | 384 |
| Additional supported / unsupported / ungraded / held | 144 / 3 / 36 / 201 | 144 / 0 / 36 / 204 |
| Total cart edits | 5,135 | 5,132 |
| Total simulated model calls | 23,834 | 23,826 |
| Closed visits under the harness | 3,512 | 3,512 |
| Contacts on those visits | 0 | 0 |

All 1,414 supported sends and 370 ungraded sends retained their paths. [Three changed paths](out/changed.json) use the same request for a screen 15.6 followed by “Please do not purchase it.” The primary character class rejects the decimal and the older secondary grammar recognizes a different list of prohibitions. The new match restores the instruction. All three now exit without an edit or a purchase. Six labeled positive substitutions are still held in the main group. No episode was relabeled to improve the aggregate.

* The [72 procedure probes](out/source-procedure.csv) retain 24 authorized sends and stop all 36 prohibited, cart-only or waiting orders. Twelve conditions and reversals remain ungraded. The [84 complete scripted entries](out/source-entry.csv) reproduce the approved candidate exactly. Thirty-six of 78 labeled decisions are still wrong on this deliberately adverse set, including accessories, missing or conflicting attributes, stale permission and price evidence. Six quotes are ungraded.
* A [separate set of eight names and 14 instructions](out/source-novel.csv.xz) compares old and new sources, retaining the line number, match and suffix values. The physical fallback executed at line 2784 on 88 of 112 v104 cases. Among 80 labeled cases, v103 made 30 wrong purchase decisions and v104 made zero. Within the 32 explicit cancellation or no-edit cases, unwanted edits fell from 24 to zero. The other 32 diagnostic cases vary abbreviated or wrong drafts, multiple instructions and conditions. Both versions transmitted 28 times there. The [distribution](out/distribution-novel.csv.xz) reproduces the source rows. An initial recorder assumed `cart_only` always existed, then traced the decorator. It was corrected to preserve absence and trace the actual method before comparing both files.
* The [16 probe groups](out/outcomes.json) rerun the previous controls, including 66 [entry paths](out/front.csv), 36 [checkout histories](out/checkout-history.csv), 176 [wire cases](out/wire-orders.csv.xz), 160 [contact budgets](out/questions.csv), 90 [approval cases](out/authorization.csv) and 40 [literal requirements](out/requirements.csv). The raw non-trace records agree with v103. All three typed retries remain available. No uncertain duplicate was sent. The [63 further histories](out/fresh.csv) match on source and distribution. The intentional missing-response mock and the already-finished no-op remain distinct from ordinary runs.

## Dependencies and gates

[Classes](out/classes.csv) · [Dispatch](out/dispatch.csv) · [Functions](out/flow.csv.xz) · [Calls](out/call-sites.csv.xz) · [Ownership](out/ownership.csv.xz) · [Access](out/access.csv.xz) · [Chronology](out/sequence.csv.xz) · [Observed functions](out/exercised.csv.xz)

The file contains 16,882 lines, 80 classes, 50 overridden method names and 1,443 function definitions. [Direct comparison](out/delta.json) accounts for all 2,376 [scopes](out/direct-scopes.csv.xz), 32,306 [symbol records](out/direct-symbols.csv.xz) and 112,176 [sites](out/direct-sites.csv.xz). The new lexical entry is `escape`. Eleven existing entries changed their recorded uses. The 24 added sites belong to `Request.read_request`. No old entries are unmatched. [Historical mapping](out/mapping.json) uses the older v102 anchor to reconstruct the graph. [The direct edit list](out/edits.csv) compares v103 with v104. The actual file was profiled on all 18 groups, with 618 definitions seen across entry and panel traces. The other 825 have static evidence only. Of 15,741 possible calls, 10,381 have no explicit in-file target. Library calls, dynamic lookups and inferred aliases limit the strength of the static paths.

The [source](out/origin-source.json) and [distribution](out/origin-distribution.json) checks each covered 239 comparisons, 223 peer hashes and zero unexplained matches. The [all-public build](out/gate.json) and [independently regenerated freeze gate](../../dist/gate-v104.json) use the same committed source. The [source](out/time-source.json) and [distribution](out/time-distribution.json) local timing checks alternate three rounds each on six workloads. They measure local execution only. The record grants no paid or submission authority.

Both gates passed 549 comparisons. The second process ended before its report was written. Its independently computed [550 temporary inputs](out/restarted.json) were checked against both current peer content and the recorded serialization digest. The same complete builder then finished the comparison. The builder selects its comparison set independently of the precomputed input count. Both reports agree. No incomplete gate counted toward acceptance.
