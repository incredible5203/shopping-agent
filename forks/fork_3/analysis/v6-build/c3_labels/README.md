# C3's independent label set (fork_3 v6)

Written and committed **before C3 is coded** (v6 plan, section 2, C3, "An independent label set"). Kevin's point (v5
review, P1-4): the catalogue test's labels came from content-word overlap, the same idea as the exclusion test, so a
label set read by meaning is needed.

- **The reading** is the table `READING` in [`make_labels.py`](make_labels.py): for each wording a shopper might state,
  each catalogue value is labelled by what the shopper means: `excluded` (the listing has the excluded thing),
  `allowed` (clearly not), `unclear` (meaning alone does not settle it).
- **The listings** are drawn from the replica catalogue (`notes/qualifying-replica/data/catalogue.jsonl.gz`): up to two
  per value, by id order. [`labels.jsonl`](labels.jsonl): **157 pairs**, 52 `excluded`, 79 `allowed`, 26 `unclear`, in
  14 wordings over pack type, sleeve, closure, material, plug type, neckline and heel type.
- **Hard cases on purpose:**
  - hyphens and compounds (`multi-pack`, `lace-up`, `round-neck`, `6-pack`, `half zip`);
  - stems (`short sleeved`, `laces`, `zipper`);
  - synonyms by meaning (`crew neck` and `o-neck` are round necks; `zip` is a zipper; `6-pack` is a multipack);
  - the property's own word inside a value (`long sleeve` under `sleeve length`).

**C3's bars on it** (fixed in the plan):
- **0 accepts** of an `excluded` pair;
- **at least 75%** of the `allowed` pairs accepted;
- `unclear` pairs reported only.

The exclusion test is called as the agent calls it: the listing's fact block, and the wording as the must.
