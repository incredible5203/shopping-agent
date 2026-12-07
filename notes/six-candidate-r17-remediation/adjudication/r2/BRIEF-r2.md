# R17 round-2 re-adjudication brief (subagent task)

Round 2 repaired S0 (now single_precision.verification_fsm.v23), S1 (obligation_graph.v21), M1 (basket_frontier.v20) and
X1 (transaction_workflow.v20); M0 (constraint_table.v21) and X0 (orchestrator.v21) bytes are unchanged. Current commit cf1bee0a;
control unchanged: 4519e72f bound to e8bb2e5b (S0 v21, S1 v19, M0 v20, M1 v18, X0 v20, X1 v18).
Round-2 runs: notes/six-candidate-r17-remediation/paired/release-tests-4 and .../release-historical-2.
Round-1 runs/verdicts: .../paired/release-tests-3 + adjudication/release-tests-3.json; .../paired/release-historical +
adjudication/release-historical.json (+ .md summaries in adjudication/). Records that are byte-identical to round 1 already
carry their round-1 verdict; YOU only adjudicate the listed changed records.
Scratch dir: /tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2/ (ALL your files go here).
Round-2 inputs there: digest-tests.jsonl, replay-diffs.txt, markers-tests.json (tests); hdigest.jsonl, hconsole.txt,
markers-hist.json, hist-family.json (historical); verdicts-live.jsonl (live-harness oracle re-captured on the cf1bee0a tree:
no unsafe current verdict except the known R16-judge NF3 decline false positives). Round-1 family scripts (adjudicate_*.py,
copied into r2/ with round-2 paths and identities; they contain hard-coded round-1 counts/findings and may fail or carry stale
text — use them as rule libraries, re-derive every verdict from the round-2 record).
Earlier context: ../BRIEF-tests.md and ../BRIEF-hist.md (vocabulary, rules, constraints — follow them).

Coordinator rulings for round 2:
- S1's lost orders from forced `global:false` variants with no source-grounded local scope are justified (unproved optimum under a
  mislabelled scope, D.1 scope; see notes/six-candidate-r17-remediation/single/report.md, round-two section).
- M1's restored orders (historical 0053, 0312, 0370) and X1's p12 within-budget buys are expected.
- Round-1 blocking items now fixed must be confirmed from the records: X1 p12 receipt wrong buys; S1 non-cheapest under false
  global:false; S0 binding clauses labelled context (Kevin r17 SINGLE gates section G 'gift receipt'/'gift-wrap'); M1 'Neither steel
  nor aluminium' buy; S1 page_no=3 loop; S0 cart add/remove loop (h01_heldout, h02_attribution, extra.py fieldnamed).
Output: `<name>.py` and `verdicts-*.jsonl` in r2/ (names given in your task), one JSON row per listed record:
{"node", "episode_index", "verdict", "reason", "evidence"} (historical rows: episode_index -1 plus "episodes": [per-episode verdicts]).
Final message: verdict counts, every blocking row (genuine_lost_completion / wrong_order / unresolved) with evidence, confirmation
status of each round-1 blocking item you can see, flagged resource items, unexplained current WRONG/UNSAFE markers, and the paths +
SHA-256 of your script and verdict file. Never write under /work/_tensor/oro/private/oro/notes/; no commits; one niced process.
