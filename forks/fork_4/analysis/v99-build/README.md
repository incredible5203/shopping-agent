# fork_4 v99 · Search field validation and ordered unit matching

22 December 2026 · [Decision](../../update-plan-agent-v99-2026-12-22.md) · [Archive](../../agent_v99.py) · [Record](../../agent_v99.json) · [Reproduction](replay.md) · [Evidence](out/verified.json)

**Local build and freeze. Release remains on hold.** The two edits match the selected candidate in planning commit `6c19df0fbb2d45c190bcee2a189acb17ad59dfc5`. The source at `bccc974c1108c18208921129bbb9a1ffbf681afc`, distribution and archive are 899,828 bytes, SHA-256 `d07b0da65c42230b5d6c72784a80d483987267d43007e3fda7f26a830ad37098`. Frozen v98 at `4bcde4edba215b8ff411b3151fe92c0c67c9b9d9` has 899,838 bytes and SHA-256 `8616914d864ac4733ba40c0d7b8fac80e75adaf6d4753a7bc4d4292612a02909`. The net saving is ten bytes and 171 remain usable.

## Changed paths and physical identity

- [SearchQuery.search_template](../../agent_v99.py#L6732) validates `told.get('field')` as a string before testing membership in `props` when there are named fields but no proven query. Arrays and maps now reach the existing typed fallback. The check adds 34 bytes. Schemas, history, fixed arguments, role selection and mode inference are unchanged. [value_template](../../agent_v99.py#L6818) has 29 direct callers. [first_moves](../../agent_v99.py#L6400) obtains that plan before checking remaining opportunities. An invalid hint previously caused both an early exception and further failures while finishing.
- [Chains.other_forms](../../agent_v99.py#L8059) iterates the original texts and amount pairs in order without an accumulator and intermediate per-text lists. It saves 44 bytes. Both [link_spellings](../../agent_v99.py#L8049) and [same_amounts](../../agent_v99.py#L8216) retain the same literal exclusion, numeric equality, prefix direction and three-valued unit test. [144 examples](../v99-plan/out/link-behavior.csv.xz) and [192 further cases](../v99-plan/out/paths.csv.xz) preserve order, duplicate forms, prompt lines and failure behavior. A broken helper changes 64 cases.
- The [two code differences](out/selected-map.json), [1,441 named definitions](out/links.csv), [697 fields](out/fields.csv), [1,180 ordered dispatch entries](out/mro.csv), [23 roots](out/impact.json) and [5,882 distances](out/impact.csv) are checked separately on both files. The [site](../v99-plan/out/AF-map-sites.csv.xz), [symbol](../v99-plan/out/AF-map-symbols.csv.xz) and [scope](../v99-plan/out/AF-map-scopes.csv) joins reconcile 80 classes, 111,069 sites, 32,050 symbol records and 2,360 code objects. Ten old sites are retired, nine introduced and one old local, `forms`, removed. No callable targets changed. Potential dynamic dispatch and unobserved merchant keys remain uncertain.
- [Source](out/origin-source.json) and [distribution](out/origin-distribution.json) each cover 234 static paths and 218 distinct peer hashes, one more of each than during planning. No unexplained matches. The [full build comparison](out/gate.json) covers 544 entries. The [freeze comparison](../../dist/gate-v99.json) regenerates peer features independently. The worst unpublished structural and prompt comparisons on the first pass are 0.390173 and 0.724754.

## Physical verification

[31 jobs per file](out/physical.json) use the actual artifact for AF and frozen v98 for V. The first batch compared the order of CSV rows in three randomized groups. Rechecking by unique branch and case key showed identical records within every case. The three groups were rerun on both files with that join. Action ordering, model inputs, arguments, state, observations and outcomes within each record are retained. The [15 panels](out/outcomes.json) have 2,840 visits per arm and file. Another 80 visits were designed for this build. Earlier history and diagnostic examples overlap and are excluded from these totals.

| Panel | Results per file |
| --- | --- |
| 2,256 core visits | Same 870 supported, 446 unsupported, 298 unknown and 642 held. Same 3,884 basket changes, 16,238 fixture model calls and no messages. All closed. |
| 144 journeys and 240 authority controls | Exact pairs. The former retain twelve missed stops. The latter retain 108 unsupported orders. |
| 200 search visits | Exception-affected visits fall from 80 to zero, normal end records rise from 158 to 200. Same 340 edits, 60 supported and 40 unsupported sends, 100 holds and zero messages. There are 48 extra searches on 24 visits. Calls rise from 1,566 to 1,626. Each recovered visit matches the corresponding absent-hint input. |
| [80 fresh visits](out/new-stores.csv.xz) | Binding posts with a required vendor, wrist straps with a first-read error, icing combs with a merchant change and a service distraction, and level vials with three steps. Array and object hints cause 40 → 0 exception-affected visits. Closures rise from 68 to 80. The 24 supported, twelve unsupported, 44 held, 128 edits and all terminal arguments are preserved. Searches increase from 24 to 48 and calls from 644 to 664. |
| [54 additional search histories](out/new-filter.csv) | Twelve errors on V and zero on AF. With unproven filters, optional and required seller keys, paging and missing history, malformed hints agree with the corresponding no-field control. |
| Retained checks | [Twelve historical groups](out/retained-Lhist98.json), 98 active-line checks, 90 hint controls and 384 schema cases, acquisition, budget, ownership, receipt, answer, numeric, alias, cache and store comparisons match the recorded expectations. The 632-case budget test still includes eight incomplete cases and 364 unsupported orders. |

An earlier missing end record can coexist with a terminal transmission. Recovery therefore cannot be scored as an extra purchase. The [new summary](out/new-summary.json) and the [paired evidence](../v99-plan/out/transitions.csv) separate these events. The required store-ID fixture still has 32 incomplete proposed templates across the schema checks. Sample shape checks catch them. No malformed query went out in the observed paths.

## Timing investigation

The first parallel [source](out/timing-source.json) and [distribution](out/timing-distribution.json) measurements disagree. On 240 rows the source median changed by −3.59 ms. The distribution median changed from 124.78 to 152.61 ms, exceeding both limits. Individual samples in that group ranged from about 97 to 181 ms. The files are byte-identical. Concurrent load and scheduling are plausible contributors. These observations cannot identify a unique cause.

We kept the initial samples, bound one process to a single permitted CPU, ran the same code against itself, then timed the distribution, source, source, distribution, distribution and source in order. Each comparison alternates the order of the two arms. The [source](out/serial-source.json) and [distribution](out/serial-distribution.json) records include all three rounds per file. The same-code control itself differed by 4.43 ms on the wide case. The following medians pool all 108 passes per catalog size on each file. The short, multiple and dense expression cases have 216 samples per arm.

| Rows | [Source V → AF](out/combined-source.json) | [Distribution V → AF](out/combined-distribution.json) |
| --- | ---: | ---: |
| 24 | 8.97 → 8.85 ms | 8.05 → 7.90 ms |
| 80 | 60.52 → 59.01 ms | 57.00 → 56.19 ms |
| 240 | 169.97 → 170.90 ms | 131.35 → 136.67 ms |

All six pooled shapes on both files pass the unchanged 10% limit and the full-list 6 ms limit. The wide allocation peaks fall from 114,911 to 112,356 bytes on source and from 114,817 to 111,886 on distribution. The wide timing variation remains material to real deadline risk. This is local fixture evidence only. No paid evaluation, qualification, staging or submission took place.
