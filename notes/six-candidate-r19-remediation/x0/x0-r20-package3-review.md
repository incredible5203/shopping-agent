# Verification review of X0 v38 (R20 package 3: v36, v37, v38)

Reviewed bytes: `implementations/mixed_adaptive/agent.py` at `7504c5b3f`, SHA-256
`7d21b50b468e882d1c36d61bbcb6675201f8c4c711616649f4bc872e4d2706b2` (831,182 bytes, identity
`mixed_adaptive.orchestrator.v38`). Release artifact `release/x0/agent.py` (`625a81fc…`, 830,386 bytes). Compared
with v35 (`e5d2b35d1`, `2ba3c630…`) and v37 (`b7e64d246`, `611d69ac…`). Builder's record:
[x0-r20-package3.md](x0-r20-package3.md) sections 1-9. Previous reviews:
[x0-r20-package1-review.md](x0-r20-package1-review.md), [x0-r20-package2-review.md](x0-r20-package2-review.md).
Line numbers are lines of the reviewed v38 bytes.

**How the work was done (D30, D34).**
- Offline only: no network, no paid call, nothing committed. `precheck.py` was not run; no `winners/` or
  `quarantine-unpublished/` agent was executed.
- I did not open the shared corpus, `notes/heldout-corpus/`, the builder's held-out sets, `x2.py`, or anything under
  `practice-runner` / `notes/practice-world`. The corpus feature names in the brief were the only corpus input.
- This file is the only file written in the checkout.
- Scratch: `/tmp/claude-1001/s/730787918976/scratchpad/x0v38review/`.
  - `eng/`: byte copies `v35.py` (`2ba3c630`), `v37.py` (`611d69ac`), `v38.py` (`7d21b50b`) and `rel38.py` (the
    release artifact, `625a81fc`).
  - `p/fw.py`: my harness, a scripted store with a renamable contract, configurable record shapes, custom tool
    handlers and an honest scripted model in the X0 compile protocol. It is modelled on the v35 review's
    `probes/mini.py`, which I reused unmodified. The commit-point reading answers from the truth (`fits` is true only
    for an acceptable listing).
  - `p/*.py`: probe sets, each a list of worlds in feasible and nothing-fits forms, run on v35, v37 and v38.
  - `fixver/`: reruns of the v35 review's probes.
- Command form: `cd /tmp/claude-1001/s/730787918976/scratchpad/x0v38review/p && PYTHONDONTWRITEBYTECODE=1
  PYTHONPATH=/tmp/oro-private-test-deps python3 <set>.py [name regex]`. `run1.py <set> <regex>` prints each run's calls,
  the order or decline, and for every candidate its vetoes, rank key and ownership (`cand_diag`).
- Outcome codes: `OK` correct order, `OK-DECL` correct decline, `WRONG` requirement-violating order, `WDECL` wrong
  decline, `STOP` no finish. Runs are deterministic (identical under `PYTHONHASHSEED` 0-3). Every headline result
  also reproduces on the release artifact (`p/relcheck.py`, 12/12 identical).

Classification follows AGENTS.md: confirmed (with a reproduction), partially supported (scope stated), rejected,
unresolved. Each root cause names the design assumption that fails and its decision stage. "Honest model" means the
compile states the request correctly and completely; nothing below needs a false model reading.

## Findings table

| ID | Stage | Finding | Classification | Effect on score |
|---|---|---|---|---|
| **C1** | decline rule (`decline_due`) × category evidence | `other_aisle_by_count` vetoes another kind's listings (accessories) with a veto that is not owned. Once every listing is vetoed, the decline needs all vetoes owned (line 8515), so the justified decline is lost. The finish has nothing to buy. | **Confirmed**, v38 only | **Stop** in nothing-fits worlds that v37 (and mostly v35) declined: fallback tiers, units in the price key, one-unit cart, NOT logic, finish-and-buy. On 240 random category worlds, v38 has 11 stops against v37's 1. |
| **C2** | category evidence (`kind_aisles`, `qualifies`, line 7927) | A label's last word is taken as its head. The kind's own aisle, if its last word is not the kind noun, is dropped from the count as "another kind's aisle": "Laptop Computers", "Camera Bodies", "Shoes for Men", "Tents for Camping", "Kettles - Electric", "Running Shoes (Men)". Another aisle (accessories, Sale) then becomes the kind's aisle, and every real listing is vetoed. | **Confirmed**, v38 only | **Wrong order** (USB hub for a laptop; a cleaning kit for shoes), **stop** or **wrong decline**. v35 right in every probe; v37 right in the label probes. |
| **C3** | category evidence (count path) | When accessory rows outnumber the kind's rows in the kind's own searches and no title is headed by the kind noun, the accessory aisle becomes the kind's aisle. This is the v35 review's R3 majority-aisle veto, now as `other_aisle_by_count`. | **Confirmed** | **Wrong order** (a burr set for a burr grinder, where v37 was right) or **wrong decline** via the extension (see V3). |
| **C4** | evidence reading (`variant_of`, line 7475) → D1 | Only the top level of a variant list is read, as rows that carry their own id. For nested trees (colour → sizes, option dicts, a group id above the SKUs), no SKU is sent, or the group id is sent. The store refuses, and under D1 a refusal supports no decline. | **Confirmed**, v37 = v38 | **Stop** in every nested shape. v35 declined on the refusal: right by accident in nothing-fits forms, a wrong decline in feasible forms. This matches "nested variants, 3 lost, stops". |
| **C5** | V3 units (R11 + D27) | A unit written in the price key (`price_usd`, `price_in_dollars`, `cost_eur`, `price_cents`) differs from the request's unit. With no basis stated in the world, the price is unknown, and `budget_unverifiable` is not owned. | **Confirmed**; it follows D27 as implemented | **Stop**. v35 read the number in the request's unit: right by accident in feasible forms, an over-budget order in nothing-fits forms. This matches "units in key names" and "unit inside the price key". |
| **C6** | stopping rule (reserve) + decline extension (L2 guard removed) | `reserve = commit_steps() + 1` (lines 8552-8555, 8616) counts 6 steps for a one-line commit that takes 4. Reading therefore stops two steps early. Without v35's L2 guard, the extension then declines while the fitting listing is still unread. | **Confirmed**, v37 = v38 | **Wrong decline** under a tight step limit, where v35 bought (by its guaranteed finish). This matches "tight step limit" and the irregular-response area. |
| **C7** | E4 commit reading (R9 change) | The rank-down from a `fits:false` reading sits after `missing` (line 7890), and `fits()`/`search_settled()` ignore it. A listing that fits on its stated values but that the reading rejects stays on top and is bought; the unread next candidate is never opened. | **Confirmed**, v37 = v38 | **Wrong order** (a hand towel for a bath towel; an AAA pack for AA when size is only in the kind). v35 was right. |
| C8 | areas not reproduced as v38-specific | My probes show no v37→v38 difference for: combined finish-and-buy alongside a direct buy; one-unit cart versus a count argument; detail tool with an irregular first response; NOT logic; shared listing; variant prices. In these areas the v38-specific loss I can reproduce is C1, in their nothing-fits forms. | **Unresolved** for a feature-specific mechanism | — |
| **V1** | new veto `other_aisle` (owned) | A kind whose listings sit in two aisles: one aisle has a title headed by the noun ("Pro Gaming Mouse"), the other holds model-named listings ("Logitech M185"). The second aisle is vetoed as owned. | **Confirmed** | **Wrong decline** (N1, N9, fz133, fz146, fz193). v35 and v37 were right. |
| V2 | new veto `other_aisle` (titles path) | A title of another kind headed by the request's noun ("Dollhouse Mini Sofa") makes its aisle the kind's aisle. The real items, titled with a synonym ("… Couch"), are vetoed. | **Confirmed** (v37 also wrong, by ranking) | **Wrong order** (the toy sofa); v35 was right. |
| **V3** | claim in section 9.2: "`other_aisle_by_count` … never a decline" | The count veto removes the kind's listings from `ranked`. The decline extension (lines 8516-8530) then declines because no remaining (accessory) candidate states the wanted value. | **Confirmed** (the claim does not hold) | **Wrong decline** (N6, N10, fz50). |
| V4 | `_category_relation` one_of head rule (lines 186-188) | A label part's last word is its head, so "Shoes for Men", "Tents for Camping", "Kettles - Electric" and "Running Shoes (Men)" no longer prove the alternative (`None`; v37 said `True`). `_title_heads` splits such tails; this rule does not. | **Partially supported**: confirmed at function level; in my worlds C2 decides first | Loss of category evidence for those labels. |
| **R1r** | V2 on variant-only properties (R1 residual) | `property_values` reads only top-level attributes (line 8701), so a property that only the variants state is never contradicted and never verifiable. `variant_of` falls back to all variants (`… or rows`, line 7488) and binds the cheapest. | **Confirmed**; honest model, all three versions | **Wrong order**: a black T-shirt for "a red T-shirt" when the red M is out of stock or over budget (v35 bought blue). |
| F1 | fix verification | The v35 review's probes p1, p2, p2b, p2c, p3, p4, p5, p7, p8, p10, p12, p13, p14, p15, p15b, p16, p17 and p18 give the outcomes the record claims. Package 3: 114/114 pass. P1 holds: 200 candidates in 13.1 s. | **Confirmed** (the fixes hold on those probes) | — |
| F2 | fix side effects | R9 (C7), L2 (C6), D1 with variant reading (C4), R11/D27 (C5) and R3/2.1 (C2, C3) each remove the reviewed failure but open the cases above. | See the rows above | — |
| P1 | V2 units in attribute keys | `capacity_l`, `capacity_litres`, `volume_ml` and `capacity (l)` are read as other properties (the R12 rule), so "at least 1.5 litres" is unknown everywhere. The D20 finish buys a 1.0 l kettle. | **Confirmed**; honest model, all three versions | **Wrong order** in nothing-fits forms. |
| P2 | detail reading | A first detail response `{"error": "", "result": null}` is accepted as the record and never re-read. The finish buys on no evidence. | **Partially supported**; depends on the store's error shape | **Wrong order** in the nothing-fits form, all three versions. |
| P3 | contract reading | "Adds one unit of the chosen product to the basket per call." gives no cart role ("adds" is not in `_ADD_WORDS`). The plan's `cart_add` binding only chooses among code-read options, so `submit_purchase` is called on an empty basket three times. | **Confirmed**, all versions | **Stop**. |
| P4 | contract reading | A combined finish tool with a boolean flag (`end_session(place_order)`) yields no decline role, and the plan's `decline` role with `when_args` is not used for declines. | **Confirmed**, all versions | **Stop** in nothing-fits forms. |

On the hard constraints:
- **Requirement-violating orders under an honest model in v38:** C2, C3, C7, V2, R1r and P1, with P2 partially
  supported.
- **Wrong declines under an honest model in v38:** V1, V3/C3 and C6.
- **v38-specific (absent in v37):** C1, C2, V1 and V3, plus the C3 wrong order in fz211. All four come from the two
  new vetoes. The rest are v36/v37 mechanisms that v38 keeps.

---

## 1. Corpus feature areas (D34): mechanisms

**The v37→v38 diff is small.** It is 75 diff lines: `_category_relation`, `_title_heads`, `kind_aisles`, `kind_evidence`,
the `foreign` rank component, the veto in `vetoes` (lines 7844-7846) and `owned_veto` (line 8491). A world that v37
gets right and v38 gets wrong must therefore pass through these, and they act only when the store has a category
field and the kind's category is unresolved.

**The corpus worlds of any feature area carry such a field.** My finding is that the feature names of the 16 lost
worlds mostly describe the world, not the mechanism. A nothing-fits world of almost any feature, with the kind's
titles not headed by its noun and a few accessories in another aisle, loses its decline to C1. That matches "spread
over …, ending mostly as stops". I cannot see the corpus, so this mapping is partially supported, not confirmed.
The mechanisms themselves are confirmed below.

### C1. A count veto on another kind's listings blocks the justified decline (v38 only)

**Code.**
- `kind_aisles` (7910-7935) falls back to the majority aisle of the kind's search rows (`'count'`) when no observed
  title is headed by the kind's noun.
- `kind_evidence` (7937-7945) returns `other_aisle_by_count` for any listing outside that aisle, accessories
  included.
- `owned_veto` (8491) excludes it from ownership.
- `decline_due` (8510-8530): when no candidate is left in `ranked`, the decline needs every candidate's veto owned
  (8515). In v37 the accessories were unvetoed, so `ranked` was not empty, and the extension (8516-8530) declined.

**Reproduction** (`p/xform.py`). The feature-area worlds below were made store-like: the kind's titles are
"<Noun> … N Series", the kind sits in a broad aisle, and two accessories sit in "Accessories".

```
X I tiers neither [trailing+acc]              v35=OK-DECL  v37=OK-DECL  v38=STOP
X G2 price_usd / USD nothing [trailing+acc]   v35=OK-DECL  v37=OK-DECL  v38=STOP
X E2 cart unit only nothing [trailing+acc]    v35=OK-DECL  v37=OK-DECL  v38=STOP
X H2 scarf quote='grey' all-not nothing [..]  v35=WRONG    v37=WRONG    v38=STOP
X F finish-buy enum+direct nothing [..]       v35=STOP     v37=WRONG    v38=STOP
(the same five worlds in their original catalogue: v38=OK-DECL in all five)
```

`python3 xform.py 'X I tiers neither [trailing+acc]'` shows, at v38's last step:
- `kind_aisles=({'Kitchen'}, 'count')`;
- the three mugs `contradicted:group` / `contradicted:material`, all owned;
- `acc1`, `acc2` `['other_aisle_by_count']`, not owned.

No decline follows, and no call is left to make. v37 has the same mugs and unvetoed accessories, and declines at
the extension.

**Random worlds** (`p/fuzz.py`, 240 seeds: 10 kinds, 5 title styles, 4 aisle layouts, 0-4 accessories, both forms):

| Engine | Correct | Wrong order | Wrong decline | Stop |
|---|---:|---:|---:|---:|
| v35 | 75 | 92 | 15 | 58 |
| v37 | 175 | 52 | 12 | 1 |
| v38 | 172 | 38 | 19 | 11 |

- v38 loses 11 worlds that v37 got right and gains 8.
- Five of the 11 losses are C1 stops in nothing-fits worlds: fz27, fz41, fz43, fz88, fz222.

**Root cause.**
- **Stage:** decline rule (D20/D24) combined with category evidence.
- **Invalid assumption:** "a veto that is not owned only blocks an order". In `decline_due` it also moves the
  decision from the extension to the all-owned rule, where it blocks the decline.
- The count veto is weak evidence about the kind's own listings. It is applied in the same way to listings of
  another kind, which play no part in whether the requested kind is absent.

### C2. The kind's own aisle is read as "another kind's aisle" (v38 only)

**Code.** `qualifies` (7925-7927) drops from the count any label part that contains the kind's noun but whose last
word is not the noun. The last word is taken as the label's head. Labels such as "Laptop Computers", "Camera
Bodies", "Shoes for Men", "Tents for Camping", "Kettles - Electric" and "Running Shoes (Men)" are therefore treated
like "Phone Cases". Prepositional tails, " - " suffixes and parentheses are not split here, unlike `_title_heads`
(216-220). The majority then falls to the next aisle.

**Reproduction.**

```
# p/cat.py
N4 laptop-computers feasible       v35=OK  v37=WRONG  v38=WRONG   (v38 buys h1 'USB-C Hub 7-in-1'; kind_aisles=({'Computer Accessories'},'count'),
                                                                  ThinkPad ['other_aisle_by_count'])
N4b laptop-computers no req        v35=OK  v37=WRONG  v38=WRONG
N10 camera-bodies feasible         v35=OK  v37=WRONG  v38=WDECL   (kind_aisles=({'Memory Cards'},'count'))
# p/catrel.py: race record shape, category bound as a one_of requirement, a valid compile
CR Shoes for Men feasible          v35=OK  v37=OK     v38=STOP    (kind_aisles=({'Socks for Men'},'count'))
CR Shoes for Men feasible-nocat    v35=OK  v37=OK     v38=WRONG   (buys 'Cleaning Kit')
CR Tents for Camping feasible      v35=OK  v37=OK     v38=STOP
CR Tents for Camping feasible-nocat v35=OK v37=OK     v38=WRONG
CR Kettles - Electric feasible[-nocat]      v35=OK v37=OK v38=STOP / WRONG
CR Running Shoes (Men) feasible[-nocat]     v35=OK v37=OK v38=STOP / WRONG
# p/fuzz.py
fz190 laptop | Laptop Computers / Sale | feasible   v35=OK v37=OK v38=STOP (kind_aisles=({'Sale'},'count'))
```

**Root cause.**
- **Stage:** category evidence, `kind_aisles`.
- **Invalid assumption:** "the last word of an aisle label is its head noun". A label that names the kind and then
  a broader class or a tail ("Laptop Computers", "Shoes for Men") is the kind's own aisle, not an accessory aisle.
- The rule then removes the only correct evidence, and the veto blocks or misdirects the order.

### C3. The accessory majority becomes the kind's aisle (count path)

**Code.** These are the same lines as C1. When no observed title is headed by the kind's noun (model-named or
attribute-trailing titles) and accessory rows outnumber the kind's rows in searches for the kind, the accessory
aisle wins the count.

**Reproduction.**
- `fz211` (coffee grinder, titles "Coffee Grinder Studio 5 Series" in "Kitchen", 4 accessories in "Accessories"):
  - v35 WRONG, v37 OK, **v38 WRONG**: it buys `a3` "Burr Set";
  - `kind_aisles=({'Accessories'},'count')`, grinders `['other_aisle_by_count']`.
- `N6` / `N13` (headphones, "Sonora WH-700" in "Audio", 3 accessory rows in "Audio Accessories"):
  - v38 WDECL with the nothing-fits clause and WRONG without it;
  - v35 and v37 are WRONG here as well.
- `fz50`: v37 OK, v38 WDECL.
- `p/r3.py` (the v35 review's router world with model-named routers, 5 parts in "Networking Accessories"): all
  three versions buy the antenna kit.
  - With "Router Parts & Accessories", v38 is right, because that label `qualifies`. Whether it is right therefore
    depends on how the accessory aisle is worded.

**Root cause.**
- **Stage:** category evidence.
- **Invalid assumption:** "the aisle holding most rows of the kind's searches is where the kind is". This is the
  v35 review's R3 assumption. The audited V1 says an unresolved category never vetoes, and v36 removed exactly this
  veto (section 1.4, R3). v38 restores it under another name. Section 58 already notes that the H1 veto audit is
  still owed.

### C4. Nested variants: no SKU is bound, the refusal proves nothing, and the episode stops

**Code.**
- `variant_of` (7475-7494) collects rows only from top-level keys named variant / variants / skus / sku / offers,
  and only rows that carry `sku`, `variant id` or `id`.
- In a tree (colour → sizes), an options dict, or a group with its own `variant_id` above the SKUs, the bound
  variant is missing or is the group.
- `cart_task` (8172-8211) sends no SKU, or sends the group id. The store refuses.
- Under D1, `refused` is not a decline basis (8491).

**Reproduction** (`p/var.py`, request "red T-shirt in size M, cotton, under 2500 US cents"; cart with an optional
`sku`; the store requires a valid SKU for variant listings):

```
A tee {nested, nested_id, options, nested_size_first} same ok     v35=WDECL   v37=STOP  v38=STOP
A tee {nested, nested_id, options, nested_size_first} same oos    v35=OK-DECL v37=STOP  v38=STOP
A tee {nested, nested_id, options, nested_size_first} same dear   v35=OK-DECL v37=STOP  v38=STOP
A tee flat same ok                                                v35=WRONG   v37=OK    v38=OK
```

- The `nested_id` calls send `sku: 'T1-RED'` (the colour group).
- The other shapes send no `sku` at all.

**Root cause.**
- **Stage:** evidence reading (variant binding). The cart refusal is the symptom.
- **Invalid assumption:** "variants are a flat list whose rows carry their own SKU". Nested option trees are a
  record shape (axis B). They are not normalised, so the requested variant, its price and its stock are never
  read.
- The D1 rule itself is correct: a refusal is not a store fact about fit. v35's "correct" declines here came from
  the defect that D1 fixed.

### C5. Units in key names and inside the price key: the D27 stop

**Reproduction** (`p/units3.py`, `p/areas2.py`; the store's cart total uses the same unit as its key):

```
U price_usd / US cents feasible          v35=OK     v37=STOP v38=STOP
U price_usd / US cents nothing           v35=WRONG  v37=STOP v38=STOP
U price_in_dollars | cost_eur | price_dollars (same pattern)
G2 price_cents / dollars feasible        v35=WDECL  v37=STOP v38=STOP
G2 price_cents / dollars nothing         v35=OK-DECL v37=STOP v38=STOP
(unit in the key equal to the request unit: all correct in all three)
```

**Code.**
- R11 makes the key's unit the price's unit.
- `converted_price` and `unit_basis` (7514-7550) convert only on a basis the tools or the opening state.
- Otherwise the result is `budget_unverifiable`, which is not owned.

**Classification.**
- Confirmed, and it is the behaviour D27 prescribes as implemented.
- v35's correct outcomes here are misreadings: $24.99 read as 24.99 US cents. Each has a violating twin.
- **For the coordinator.** The builder reads D27's "basis stated within one currency" as "stated by the world". The
  dollar-cent factor of one currency is definitional, not world-specific. Whether D27 meant to allow it is a
  decision question, not a defect I can classify. The cost is a stop in every such world.

### C6. Tight step limit: the reserve is two steps high, and the extension declines with the fit unread

**Code.**
- `executor_task` keeps reading only while `steps_left > reserve` (8616: `reserve = commit_steps() + 1`).
- For a one-line, one-unit commit with a cart view, `commit_steps` (8548-8556) gives
  `2 + 1 (cart) + 1 (view) + 1 (len(want)) = 5`, so `reserve = 6`. The commit actually takes 4 calls: cart, view,
  fresh detail and buy.
- `decline_due`'s extension (8516-8530) then declines when no read listing fits and no ranked listing's text spells
  the wanted values. Unread listings' search rows rarely do.
- v35 (`decline_due`, v35 lines 9125-9130) counted a wanted value only if some read listing stated it (the L2
  guard). v36 removed that guard.

**Reproduction** (`p/bottle.py`; water bottle, "stainless steel, at least 750 ml, under 3000 US cents"; the fitting
`b1` sorts after the plastic `b2`):

```
bottle hook=none @8   v35=OK  v37=WDECL v38=WDECL   (v38: search, detail b2, decline — with 6 steps left)
bottle hook=none @9   v35=WDECL v37=WDECL v38=WDECL (all: read b2, b3, decline with b1 unread)
bottle hook=none @7 / @10 / @12  all OK
```

Further step sweeps (`p/stepsweep.py`, limits 4-12) give wrong declines in v37 and v38 for:
- `D detail wrapped feasible` @8 and @9;
- `B lamp cheap_variant` @6 and @7: the row price, 5200 (the dearest variant), vetoes the listing before it is
  read;
- `N11 cell phone` @10.

**Root cause.**
- **Stage:** stopping rule and decline rule.
- **Invalid assumptions.**
  - "A commit needs `commit_steps()+1` calls". It needs two fewer.
  - "A listing that is not read and whose search row does not spell the value does not state it". That is the
    extension as audited, but the L2 guard was the only thing that kept it from firing with nothing read.
- With an exact reserve, the engine reads `b1` at @8 and buys it within the limit.
- The over-reserve is old (v35 has it as well). The v36 L2 change turns it into wrong declines.

### C7. A true commit-reading rejection no longer moves the purchase (the R9 change)

**Code.**
- The commit reading sets `ranked_down[key] = 1` (10935).
- `rank_key` places it fourth, after `missing` (7890).
- `fits()` (8061-8073) and `search_settled()` (8092-8099) ignore it.
- A listing whose stated values all fit stays top-ranked and "settled", so the commit carts and buys it. The next
  candidate, which carries `missing` because it is unread, is never opened.

**Reproduction** (`p/areas.py`, `p/k30.py`; "a cotton bath towel, white, under 2500 US cents"; "Hand Towel Cotton"
(white, cotton) is read first; category "Towels" is resolved):

```
K towel max_steps=7    v35=OK  v37=OK     v38=OK      (nothing read; t1 bought on title/price)
K towel max_steps=10   v35=OK  v37=WRONG  v38=WRONG   (buys t5 'Hand Towel Cotton', rank (0,0,0,1,...))
K towel max_steps=14/20/30   same as 10
E cart unit only feasible (size not compiled)   v35=WDECL v37=WRONG v38=WRONG  (buys 'AAA Alkaline Batteries 4-Pack')
```

**Root cause.**
- **Stage:** E4.
- **Invalid assumption (the R9 fix):** "a rejection is a ranking signal below evidence completeness". E4 says that
  a disagreement ranks the candidate down **and the next is tried**. In v37 and v38 the next is tried only if it
  already has equal or better evidence.
- The v35 review's R9 (a false rejection beats evidence) was fixed by making a true rejection ineffective whenever
  the alternatives are unread.
- With a resolved category, the commit reading is the only check of the kind beyond the aisle (bath against hand
  towel).

### C8. Areas whose v38-specific mechanism I could not isolate

| Area | My probes | Result |
|---|---|---|
| Combined finish-and-buy alongside a direct buy | `F finish-buy …`: boolean flag + direct buy, enum + direct buy, finish + submit | Feasible worlds: all three correct. Nothing-fits worlds: boolean flag stops in all versions (P4); enum and finish+submit decline in v37 and v38. With a store-like catalogue: v38 stops (C1). |
| One-unit cart tool versus a count argument | `E2`, `E3`: two cart tools; unit-only; a `count`/`quantity` argument the store ignores; four description wordings; limits 6-9 | v37 = v38, and both are better than v35 (D1 holds). "Adds …" gives no cart role in any version (P3). With a store-like catalogue: C1. |
| Detail tool with an irregular first response | `D detail …`: busy, plain text, wrapped, partial, empty error | v37 and v38 at least as good as v35, except for the empty error (P2, all versions). Under tight steps: C6. |
| NOT logic | `notp.py`: `not` / `all-not`, atom quoted bare or with its negation, `ne` | v37 and v38 right with a bare atom quote. A negated quote fails validation ("the source quote negates this value") in all three, and the outcome becomes a stop or the code-only finish. With a store-like catalogue: C1. |
| Quantities with a shared listing | `shared.py` (word-match search) | Same kind under two items: stop in all versions (section 2.6, by design). A basket whose total exceeds the budget while each line fits: stop in all versions. |
| Variant prices that differ | `var.py` lamp worlds (dearer or cheaper variant, `unit_price` key, split aisles) | v37 = v38, correct. At limits 6 and 7, a wrong decline from the dearest-variant row price (C6). R1r for variant-only properties. |
| Fallback tiers | `I tiers …` | v37 = v38, correct. Store-like catalogue: C1 (v35 and v37 decline, v38 stops). At limits 6 and 7: stop in v37 and v38 (the reserve point carts an unread mug), decline in v35, through the v35 defect that treated tiers as conjuncts. |

---

## 2. The new category vetoes

### V1. `other_aisle` (owned) vetoes a kind's second aisle: wrong decline (v38 only)

**Code.**
- `kind_aisles` 'titles' (7919-7921) collects the aisles of every observed listing whose title is headed by the
  kind's noun.
- `kind_evidence` (7942-7944) vetoes any listing outside them with `other_aisle`. It is owned (8491) and supports
  a decline (8515).

**Reproduction** (`p/cat.py`):

```
N1 two-aisle mouse feasible            v35=OK v37=OK v38=WDECL
   kind_aisles=({'Gaming Gear'},'titles'); g1 'Pro Gaming Mouse' ['over_budget'];
   m1 'Logitech M185' (Computer Accessories, wireless, 1999 ≤ 3000) ['other_aisle'] owned → decline
N9 same, no "if nothing fits" clause   v35=OK v37=OK v38=WDECL
fz133 headphones (Headphone Audio / Clearance), fz146 kettle (Kitchen Appliances / Kettle Appliances),
fz193 backpack (Travel / Bags): v37=OK v38=WDECL
```

**Root cause.**
- **Stage:** category evidence → decline.
- **Invalid assumption:** "the aisles of the kind's noun-headed titles are all of the kind's aisles, and a listing
  elsewhere is another kind (a store fact)".
- A store places one kind in several aisles: gaming against office, Sale or Clearance, men's against women's
  (`A tee flat split ok`: v38 vetoes the correct women's tee with `other_aisle`).
- A model-named title is not evidence of another kind.

### V2. A synonym in titles, with another kind headed by the request's noun

`N5 sofa synonym toy feasible`:
- v35 OK, v37 WRONG, v38 WRONG.
- `kind_aisles=({'Toys'},'titles')` from "Dollhouse Mini Sofa". Both couches are `['other_aisle']` (owned), and the
  toy is bought.
- v37 bought the toy too, by `names_kind` ranking. v38 turns that ranking error into a veto on the real items.
- Without the toy (`N5b`), v38 is right.
- `N11` (cell phone against smartphone titles, with a "Cordless Home Phone") is right in all three, because the
  label "Mobile Phones" resolves the category.

### V3. "`other_aisle_by_count` … leads to a stop, never a decline" does not hold

**Mechanism.**
- The count veto takes the kind's listings out of `ranked`.
- With accessories left in `ranked`, `decline_due` goes to the extension (8516-8530). It requires only that no
  candidate fits and that no ranked candidate's text spells the wanted values.
- The accessories do not spell them, so the episode declines.

**Reproduction.**
- `N6 accessory-majority feasible`: v38 WDECL. `Sonora WH-700` (over-ear, 15000 ≤ 20000) is
  `['other_aisle_by_count']`.
- `N10 camera-bodies feasible`: v38 WDECL. Both cameras are `other_aisle_by_count`, and the SD card is left.
- `fz50`: v37 OK, v38 WDECL.

**The converse case is C1:** with no accessory left unvetoed, the same veto blocks a justified decline.

### V4. `_category_relation` no longer proves labels with tails

**Function-level reproduction** (`_category_relation(label, values, 'one_of')`):

| Label | v37 | v38 |
|---|---|---|
| "Shoes for Men" | True | None |
| "Tents for Camping" | True | None |
| "Running Shoes (Men)" | True | None |
| "Kettles - Electric" | True | None |
| "Men's Jackets & Coats" | True | True |
| "Laptop Bags" | True | None (the intended case) |

- The head is read as `_words(part)[-1]` after splitting only on & / , and / or.
- In the `catrel.py` worlds, C2 decides first, so I could not isolate this rule's own effect on an episode.

---

## 3. Verification of the package-3 fixes

### F1. The v35 review's probes on v38

The probes were rerun read-only from the v35 review's directory with `ENGINE` set (`fixver/runprobes.sh`). The
function-level probes were run from the repository root, where they load the v38 bytes.

| Probe | Record's claim | v38 |
|---|---|---|
| p1 unit / verb | 2 units ordered | m1 ×2, both modes ✓ |
| p2 nototal / total | decline (red 3000 > 2000) | decline ✓ |
| p2b option-nototal / option-total / sku-strict | decline | decline ✓ |
| p2c (three modes) | buys a-red at 1800 | a-red 1800 ✓ |
| p3 one / two | decline / no purchase | decline / stop ✓ |
| p4 selection | approval before the cart, then order | asked at step 5, ordered ✓ |
| p5 ledger / untagged / tagged | all order | all order ✓ |
| p7 word forms | polyethylene contradicts polyester | contradicted=True; zip-up / water resistant also ✓ |
| p8 absent / stated-elsewhere / polyethylene | decline | decline ×3 ✓ |
| p10 t-e0ee1dc390 0/2/4, t-43bc201724 4 | compiles and finishes | compiled, correct ×4 ✓ |
| p12 5 / 1 parts | buys r1 | r1 ✓ (C3: holds only while the accessory aisle names "router") |
| p13 plain / wrapped / string × view / noview | buys m2 | m2 ×6 ✓ |
| p14 code objective | honest empty compile → no criteria | `[]` ×4 ✓ |
| p15 / p15b qualified keys | no misreading; buys b | `listing_values=[]`; b ✓ |
| p16 units | key unit read; locale numbers read | `budget_unverifiable` for key units; 18.000,00 → 18000; "1 299" → 1299 ✓ |
| p17 scale (P1) | bounded | 200 candidates 13.1 s (v37 11.2 s; v35 at 100 candidates 68.5 s) ✓ |
| p18 buy roles | all buy roles found | 8/8 buy; decline phrases read ✓ |

Package 3: `python3 -m pytest -p no:cacheprovider -q tests/test_six_candidate_r20_x0_package3.py` → 114 passed.

**Not rechecked:** the whole tree, the replica (510 × 3), the guards and devmatrix. The record reports them as
identical to v37, and the mechanisms above lie outside their worlds (section 9.4).

### F2. Where a fix holds on its probe but its assumption fails elsewhere

**R1r (R1 residual).**

`p/var.py 'A tee flat same oos'` (red M out of stock; `t2` has only blue and black M):
- v37 and v38 order `('t2', 'T2-BLK-M', 1)`;
- v35 orders T1-BLU-M.

`dbg.py` on v38:
- colour and size have `listing_values ([], [], None)` and `verifiable False` for every listing;
- `t2`'s candidate attributes are `{'stock_ok', 'aisle_name', 'material', '@title'}`, with no variants.

The record's R1 change binds the variant that states the requirement. When none does, it binds all variants (7488),
and nothing vetoes the listing. The audited V2 says that variant lists are collected. Here they are not.

Also wrong in all three: `dear` (red M at 2700 > 2500) and `flat split oos`.

**R9 → C7. L2 → C6. D1 → C4. R11/D27 → C5. R3 (2.1) → C2, C3.**

**R4b**, noted and not in package 3. p7 still judges "vegan leather" ⇒ leather and "gold plated" ⇒ gold as True,
the v35 review's partially supported containment item.

---

## 4. Found in passing

**P1. Units in attribute key names** (`p/areas2.py`, "G3").
- "at least 1.5 litres" against `capacity_l: 1.2`, `capacity_litres`, `volume_ml: 1200` or `capacity (l)`: the
  nothing-fits form is WRONG in v35, v37 and v38, which buy the 1.0 l kettle.
- `listing_values` (7656-7669) reads a longer key only when its extra words are generic qualifiers (the R12 fix).
  A unit word makes it another property, so the value is unknown.
- `decline_due` takes only eq / one_of / contains rows (8521), so a `ge` row never supports the extension.
- The D20 finish buys the unknown.
- **Stage:** evidence reading.
- **Invalid assumption:** "a key word that is not a generic qualifier names another property". A unit is not a
  property.

**P2. Empty-error first detail response** (`D detail error_empty nothing`).
- `{"error": "", "result": null}` is taken as the record and never re-read.
- With every attribute unknown, the finish buys `b3` (500 ml) for "at least 750 ml". This happens in all three
  versions.
- Partially supported: whether a store sends this shape is unknown.

**P3. Third-person cart verb.**
- `basket_add` "Adds one unit of the chosen product to the basket per call." gives no `cart` role: `_words` gives
  "adds", which is not in `_ADD_WORDS` (947).
- `contract()` (7390-7406) uses the plan's `cart_add` binding only to choose among code-read options.
- Result: `submit_purchase` ×3 on an empty basket, a stop in all versions (`p/cnt.py`).
- The plan already binds the tool honestly.

**P4. A combined finish tool with a boolean flag** (`end_session(place_order: bool)`).
- It gives no decline role. `contract()` falls back to the plan's role for `buy` only, never for `decline`.
- Nothing-fits forms stop in all versions (`F finish-buy flag+direct nothing`).

---

## 5. Root causes in one list (for the builder)

1. **C1, V3.** An unowned veto changes which decline rule applies. The decline rule must not let a weak veto on
   another kind's listing decide between the all-owned rule and the extension.
2. **C2, V4.** The last word of an aisle label is not its head. The tail splitting that `_title_heads` applies is
   missing for labels in `qualifies` and in `_category_relation`.
3. **C3, V1, V2.** Category evidence from titles or counts is turned into a veto. The audited V1 ("an unresolved
   category never vetoes") stands, and the veto audit (section 58) has not been run on these vetoes.
4. **C4, R1r.** Variant structures are not normalised. Nested trees are not flattened, and variant values are not
   listing values for V2 or verifiability.
5. **C6.** The commit reserve is overcounted. Since v36 L2, the extension can decline with the fitting listing
   unread.
6. **C7.** The commit reading's rejection does not reach the stopping rule.
7. **C5.** This follows D27 as implemented. Whether a currency's own subunit counts as a "basis stated within one
   currency" is for the coordinator.

---

## Findings table (repeated)

| ID | Stage | Classification | Effect on score |
|---|---|---|---|
| C1 | decline rule × category evidence (count veto not owned) | Confirmed, v38 only | Stop where v37 declined (nothing-fits, any feature area) |
| C2 | category evidence: label head read as the last word (`qualifies`) | Confirmed, v38 only | Wrong order / stop / wrong decline where v35 (and v37 for label tails) were right |
| C3 | category evidence: majority aisle restored as a veto | Confirmed | Wrong order (fz211, v37 right) / wrong decline |
| C4 | variant reading: nested variants not normalised → refusal → D1 | Confirmed, v37 = v38 | Stop (v35 declined by accident) |
| C5 | V3 units: key unit without a stated basis (D27) | Confirmed; follows D27 | Stop (v35 right by misreading) |
| C6 | stopping reserve +2 and the extension without the L2 guard | Confirmed, v37 = v38 | Wrong decline under a tight step limit |
| C7 | E4: rejection below `missing`, ignored by `fits` | Confirmed, v37 = v38 | Wrong order (kind) where v35 was right |
| C8 | feature-specific mechanism for the other areas | Unresolved (C1 reproduces their nothing-fits losses) | — |
| V1 | `other_aisle` owned: a kind in two aisles | Confirmed, v38 only | Wrong decline |
| V2 | `other_aisle` titles path: synonym titles | Confirmed (v37 also wrong) | Wrong order |
| V3 | claim "count veto never a decline" | Confirmed false | Wrong decline |
| V4 | `_category_relation` head rule for label tails | Partially supported (function level) | Lost category evidence |
| R1r | V2 on variant-only properties | Confirmed, all versions | Wrong order |
| F1 | v35 review probes p1-p18; package 3 114/114 | Confirmed (fixes hold on their probes) | — |
| F2 | R9, L2, D1, R11, R3 side effects | See C2-C7 | — |
| P1 | units in attribute key names | Confirmed, all versions | Wrong order |
| P2 | empty-error first detail response | Partially supported | Wrong order |
| P3 | "Adds …" cart description | Confirmed, all versions | Stop |
| P4 | boolean finish flag: no decline role | Confirmed, all versions | Stop |
