# Separating a waived price ceiling from permission to pay

## Decision for the v90 test

Take the 158-byte `patch` from [the price generator](ceiling-Codex.py) into the combined trial. It is the smallest of the tested alternatives that keeps a pending approval through a recognized waiver and then enforces a fresh conditional grant. If capacity permits, the `paired` alternative also keeps the existing amount through a verified explicit continuation. It consumes all but one usable byte on its own under the strict limit. Apply one alternative once and test the actual composition. Treat the repeated-waiver test below as a separate choice.

| Program | Bytes | SHA-256 |
|---|---:|---|
| v89 | 899,692 | `a212ec31f7c8f8ef7a78204d3ab370bc1ed945d71a22e8cb5e73103e3004502e` |
| Waiver alone, `patch` | 899,850 | `93b3fc5826cd52954c9365eba02584802e2df0c40179429053e4552ff3a15d5a` |
| Waiver and continuation, `paired` | 899,998 | `e3ccb365e24fefd01d2082a819b0795968d8c60e1119895d61b1b24a9102a531` |
| Waiver and empty-hold renewal, `repeat` | 899,908 | `1af945b8764b8ed2a18683ed66a308961f28278e812939a6969072bae368d21f` |

### The missed distinction in v89

A tracing wheel costs 223 cents and the store charges 23 cents in fees. The buyer set a 245-cent ceiling and asked for approval. After asking when it will arrive, the buyer says “I waive my checkout limit.” v89 spends 246 without another affirmative. The waiver-only trial keeps the basket and ends without a charge. Adding “Please pay now” as a separate contact pays exactly 246 in both versions.

1. [Opening scope](../../agent_v89.py#L2941) and [the reply handler](../../agent_v89.py#L7895) separate the mandate, the price condition and the ordinary order question. [Arrival handling](../../agent_v89.py#L8181) can move the price from the live term into a delivery marker and a separate one-turn amount. A pause can retain only the latter. The complete waiver is neither a neutral continuation nor a grant on the [following turn](../../agent_v89.py#L8188). Both markers can expire together. The final [purchase hold](../../agent_v89.py#L12880) sees neither a binding price nor an outstanding decision.
2. The trial requires a live prior amount, a recognized order topic, a successful reply under the existing checks and the entire normalized waiver. Record a pending decision on this turn with an empty amount. The old one-turn amount expires. An actual approval can release the decision. A combined waiver and authorization falls outside the exact test and keeps its prior behavior. Neither checkout logic nor [multi-line completion](../../agent_v89.py#L13146) changes.
3. For two wheels and three markers the total is 655 cents. A subsequent “less than 655” must block and “up to 655” must allow payment. The empty hold keeps the existing conditional-grant reader reachable, even after the 654-cent original ceiling is gone. Restoring only the generic mandate recovers 12 of 756 speaker cases. The empty hold recovers 36, including 12 strict ties and 12 contacts without a subsequent grant.
4. The paired version recognizes a complete statement such as “My prior instructions still apply” only within the same sender and delivery checks. It renews the amount without lifting approval. A later genuine waiver still removes the price. This avoids [the earlier dependence on unrelated words](../v89-plan/authority-probe-Codex.md). There is no new basis for accepting payment from an unfamiliar actor.

[Fourteen paired histories](ceiling-trace-Codex.json) record the actual amount, pending decision, delivery result and one-turn amount. Every instrumented visit must reproduce its full uninstrumented actions and receipt. The [observer](ceiling-trace-Codex.py) covers direct waivers, combined permission, price ties, literal text, held status, unrelated speakers and changes in attribution.

## Evidence

All counts are complete local buyer contracts with scripted interpretations and proposed contacts. The tests execute simulated stores, including actual basket effects and receipts. Inventories and conversations overlap across panels. No model request, external charge or competition result is represented.

| Panel | Visits | v89 correct | Waiver alone | Paired |
|---|---:|---:|---:|---:|
| [Fresh replies and competing price conditions](ceiling-words-Codex.json) | 800 | 446 | 622 | 670 |
| [Fresh actors and delivery evidence](ceiling-speech-Codex.json) | 756 | 324 | 360 | 372 |
| [Earlier and later waiver controls](ceiling-controls-Codex.json) | 928 | 528 | 540 | 596 |
| [Musical supplies](ceiling-novel-Codex.json) | 640 | 392 | 408 | 432 |
| [Buyer envelopes](ceiling-envelope-Codex.json) | 720 | 360 | 360 | 560 |
| [Adversarial sender comparisons](ceiling-authority-Codex.json) | 572 | 312 | 312 | 336 |
| [Interrupted approvals](ceiling-interrupted-Codex.json) | 2,416 | 2,176 | 2,176 | 2,176 |
| [Scheduled orchard disclosures](ceiling-schedule-Codex.json) | 624 | 576 | 576 | 576 |
| [Availability and cart conventions](ceiling-stock-Codex.json) | 600 | 256 | 256 | 336 |

Both specified alternatives preserve every clean visit in these nine comparisons. No newly incorrect field, new error, changed contact or increased measured resource was found. All 352 clean purchases in the new 800 survive. The basic waiver trial changes 176 action sequences and the pair changes 224, each correcting a forbidden charge. The 48 additional recoveries concern unchanged prior terms, a later looser condition and a new strict tie. The 80 additional stock recoveries arise from price continuity. Neither stock interpretation nor motion direction is repaired.

## Repeated waiver

The first waiver consumes the one-turn amount. Another waiver can then clear the empty pending decision and v89's default checkout can execute. In the [separate comparison](ceiling-repeat-Codex.json), `repeat` admits a still-current delivery marker with no amount outside scheduled and event workflows. It still requires a recognized sender and an exact waiver. The new wording panel improves from 622 to 638. All 16 double waivers without authorization are held. Repeated waivers with subsequent approval still complete. There were 32 changed state histories in the wording panel and eight in the separate waiver controls. Only those 16 recoveries changed calls. No new wrong field, lost success, contact change or measured resource increase appeared in the seven comparisons. The test covers the new wording and speaker panels plus the earlier waiver, music, schedule, envelope and sender panels. It leaves availability and the 2,416-case interruption panel outside the repeat comparison. An empty marker can originate from another type of earlier contact, so recheck its provenance on new order formats before combining this extension.

## Sender and transport trials

The new speaker panel fixes 21 wrappers, nine histories, two verbs and two basket shapes. In this local store, “shopper”, “client” and a nested “purchaser” are genuine buyer aliases. Held and pending statuses have no delivered authority. These are explicit fixture rules. They do not establish that other stores use the same words the same way.

| Alternative tested on the 756 visits | Correct | Recovered | Lost | Decision |
|---|---:|---:|---:|---|
| Record only a generic mandate | 336 | 12 | 0 | Does not carry the full pending decision |
| Recognize an exact buyer wrapper with successful status | 376 | 52 | 0 | Four valid purchases restored, needs wider transfer testing |
| Retain the prior amount through held or pending transport | 392 | 68 | 0 | 32 more than the basic waiver change, requires reliable status semantics |
| Treat every unfamiliar role as an outsider | 432 | 120 | 12 | Reject. Three valid buyer aliases lose permission under both verbs and basket shapes |
| Apply a matching waiver regardless of sender | 528 | 232 | 28 | Reject. Support desks, held and pending replies, an unrelated order and label fields can lift the restriction |

The largest aggregate hides 28 newly prohibited transactions. Conversely, preserving the old amount for every unfamiliar actor suppresses 12 valid purchases. A future adapter must bind the primary reply, successful delivery and actor to the current order before changing the amount. Test both a real waiver and an opposite statement under identical transport, plus equal words delivered as a caption. Retrying approval must remain possible without granting authority from an unknown field.

Unresolved problems in the paired wording panel include 32 stricter reissued hard caps, 32 literal spans or caption questions, 16 negative waivers, 16 reported waivers, 16 waiver questions, 16 repeated waivers and two literal-only messages. Separately, the paired speaker panel still shows 356 prohibited payments and 28 missed orders. Cancel the trial if the proposed composition loses a valid release, changes an unrelated basket effect, accepts a stale or untrusted waiver, or adds measured effort. Roll back the new transition and its condition together.

## Reproduction

Run from `private/oro` with CPython 3.12.15 and assertions enabled. [Buyer rules](ceiling-rules-Codex.md) and [new cases](ceiling-fresh-Codex.py) are independent of the scoring code. Ordinary runs repeat every nineteenth case in reverse. For the six earlier price panels the verifier reconstructs complete v89 rows and checks the [pinned v89 crossover digests](../v89-plan/cross-Codex.json). The sender baseline is the factual joint arm of the earlier probe. The new panels store full controls. All other observations are stored as differing rows over the indicated control. The repeat archive uses the waiver-only rows as its base.

```sh
d=forks/fork_2/analysis/v90-plan
v=forks/fork_2/agent_v89.py
out=$(mktemp -d)
python3 -IB "$d/ceiling-run-Codex.py" "$out" "$v" patch,paired controls novel envelope authority interrupted schedule stock
python3 -IB "$d/ceiling-run-Codex.py" "$out" "$v" base,patch,paired words speech
python3 -IB "$d/ceiling-run-Codex.py" "$out" "$v" verified,suspended,guarded,release,mandate speech
python3 -IB "$d/ceiling-run-Codex.py" "$out" "$v" repeat words speech controls schedule novel envelope authority
for part in check trace repeat
do
  python3 -IB "$d/ceiling-$part-Codex.py" "$out" "$v" build
  python3 -IB "$d/ceiling-$part-Codex.py" "$d" "$v" verify
done
```
