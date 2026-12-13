# Curlew2 notes (C = winners/agents/06b0998b.../agent.py)
- Docstring C:1 "built on public Big Ben v1"; mixins with own design notes: Bill 7892 (word mode), Wader 8232 (one-word sweeps), Ebb 8539 (price move rearm), Roost 8624 (one product per message), Ration 8643 (spend by basket size), Spoor 8680 ("nothing like"->unlike), Dip 8760 (compare sizing), Rill 8936 (glue words), Eddy 9034 (notes on replies). RecastC 9827, RecastD 11099 helper rewrites. MapleEpisode 12038, agent_main 12042.
- Prompts: SABLE_GUIDE 230 (loop system), BRIEF 268, PLAN 295, REPLY 306, NOTE 318, CHECK 320, RULES_READ 328, AUDIT 330, UNMIX 336, CHAIN 338, GATE 342, SWAP 344, SHAPE 352.
- Constants: LUMEN_CAP_TURN 42 (loop turns), THORN_CAP_CALL 60, AMBER_SOFT .055, RAVEN_HARD .078, YARROW_ROOM_HEAVY .02, AMBER_LEN_EPISODE 300, HERON_MARGIN 20, PEBBLE_FLOOR_CALL 6, interview deadline 165, question late 190/210, AMBER_TURN_LAST 255. C01 widths 96-103: CEDAR_WIDTH_OPEN (2,3), DELTA_WIDTH_NEXT told3/read8/lost3, RAVEN_WIDTH_MID 3, MAPLE_FROM_DUO 3, PEBBLE_EACH_DUO 6, QUILL_TOP_JOIN 8.
- Control: heron_judges 1830 (HEAVY only when spend<=soft and +0.02<=hard); lumen_once_think 1921 (THORN_CAP_CALL, floor 6s, retries waits 4/10/20/35 cap 45s; 402 -> credit_no); delta_call_one 1950 (prompt caching cache_control on first+last msg; effort low after 90s; usage.cost added post-hoc); onyx_think 1904 C08 rebrief if brief empty.
- umber_reserve 1825: 2 steps when order-stage msg duty due & msgs left, else 1. nectar_msgs_free 1814 = limit-used-max(0,reserve-gate_msgs).
## Lineage
- J8 (AST node-type 8-shingles): C~sasu .262, C~fork2 .258, sasu~fork2 .914; C~Markkefir1 .628, ~Gannet1 .585, ~REIGN2 .573, ~Marklatte1 .560, ~K3v7 .556; sasu~Cairn2 .460, ~SPIRIT9 .454, ~Ken8 .440; unrelated baseline .24-.30.
- exact alpha-normalized functions (>=3 lines): C~sasu 2 (delta_note_fact 2616=note_facts S:3199/F:3714; QuillTrace.__init__ 1494 = _Stamped.__init__ S:1145/F:1465), +1 shape-only (cedar_show 4989 = show S:3350/F:3865). C~Markkefir 204, C~Marklatte 190, C~K3 174.
- long strings (>=25ch) Jaccard C~sasu .023 (23 shared, all regexes + 'ITEMS AND REQUIREMENTS NOW:', 'RECORDS (newest first):').
- Shared design numbers with Cairn2 (11-07, "built on Halo v3"): soft .055/hard .078, GUARD_GAP .34, guide "You are Cairn" (K3/Marklatte guide). => deep common ancestor Cairn/Halo; C = Big Ben v1 branch (rewritten, obfuscated), sasu = Cairn branch. INFERRED.
## Interview (C)
- lumen_interview 3261: after fjord_compare_widen; plan count = msgs left (>= list cap 12/8); groups disabled by Roost 8633-8640 (amber_groups_ask -> [], vale_last_join -> []); loop while msgs_free>0, left>6, clock<210.
- Width birch_now_list 3625: first msg 2 (one item)/3 (several) [CEDAR_WIDTH_OPEN]; later by last reply kind: told 3, read 8, lost 3; capped at 3 while >1 msg free (RAVEN_WIDTH_MID), full on last msg; 'told' about a different item -> 'read' width. Cap 12/8.
- willow_ask_next 3650: item order key (found>0, spent (0 if scarce msgs<=2 & single mode), plan order). One item per message. single mode -> 1 label.
- umber_settle 3764: single label: used; crowded -> lists_off; crowded+no need: one_product re-ask (name "X and Y") or set_apart lookalike re-ask ("Apart from the A and B, which <label>"). Multi-label: crowded+no need -> lists_off and first label requeued alone. hit at i -> labels<=i used, labels after requeued at lane head. no hit: single-item & kind read -> all used except labels[1], which goes back at lane slot 7 (NECTAR_SLOT_LATE); else only labels[0] used, rest requeued reversed at head (centre-out every 2nd miss).
- 'free' discarded when >1 label (grove_ask_finish 3609-3610).
- cedar_question_late 3310: one late question before checkout if no order-stage message duty; left>=8, clock<=190, heavy allowed.
- willow_plan 3863: PLAN prompt (HEAVY then LIGHT) + guard keys (3 keys, gap .34) as sasu.
- reply read amber_answers_read 4048: LIGHT first then HEAVY (grove_ask_finish passes [LIGHT, HEAVY]); pebble_quiet skip.
## Done reading; key verdicts
- Distinct & relevant: requeue settle C:3786-3817 (vs F:7997-8000 list_short + clear_quiet F:7894); reply-kind width C:3625-3631; set_apart C:3779-3784; Eddy C:9034-9094; cedar_scope C:2257-2305; item-prefixed key + page-word fallback, no key-absent veto C:9390-9403, 10093-10111, 11652-11675, 9975-9986; weak hold C:10113-10149/6211-6271 (+check prompt 6427-6432) ~ D3; closest basket C:6311-6405/7031-7039/4376-4405 ~ P-A/D2/finish fill.
- Not distinct: Bill/Wader ~ sasu judge_store S:3644; Dip ~ room_under S:3373; cache S:1500; gate; proven basket ~ D2.
- Curlew weaker on process: no choose gate, no FORBID, forced finish ignores gate hold C:7702-7703.
