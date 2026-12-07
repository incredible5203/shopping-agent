"""R17 round-2 re-adjudication of release-historical-2: SINGLE (60) and CROSS (3) changed invocations.

Scope: exactly the 63 invocation keys of todo-hist-single.json (records whose round-2 bytes differ from round 1).
Control 4519e72f bound to e8bb2e5b (S0 verification_fsm.v21, S1 obligation_graph.v19); current cf1bee0a
(S0 verification_fsm.v23, S1 obligation_graph.v21).

Offline and read-only: reads the round-2 run (comparison.json, raw traces, consoles), the round-1 run's current traces
(S0 v22 loop baseline), the probe sources and the candidate sources (git show, read-only). No engine is run; the team
oracle (tests/r16_live_worlds.judge via Kevin's lib30) is re-applied to rebuilt, not re-run, worlds.

Rules library: adjudicate_hist_single.py (round-1 SINGLE/CROSS adjudicator, r2 copy with round-2 RUN/identities) is
imported for its helpers (trace access, canonical-sort re-pairing, resource analysis, Anthony llib/hlib, Kevin live16,
r17_gates, r17_live_gates and team-oracle handlers). Every verdict below is re-derived from the round-2 record; round-1
handler outputs are re-checked and overridden where round 2 changed the facts (S1 objective-scope globalisation, S0
cart-sync loop closure, S0 addressed-request refusal), and all round-1 hard-coded texts/counts are replaced.

Writes (beside this file): verdicts-hist-r2-single.jsonl, verdicts-hist-r2-single.summary.json.
"""
import ast, collections, copy, gzip, hashlib, json, os, re, subprocess, sys

sys.dont_write_bytecode = True
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import adjudicate_hist_single as H  # noqa: E402  (round-1 rules library; r2 copy)

ROOT = H.ROOT
RUN = H.RUN
assert RUN.endswith("/paired/release-historical-2"), RUN
RUN1 = ROOT + "/notes/six-candidate-r17-remediation/paired/release-historical"
R1_VERDICTS = ROOT + "/notes/six-candidate-r17-remediation/adjudication/release-historical.json"
TODO = os.path.join(HERE, "todo-hist-single.json")
OUT = os.path.join(HERE, "verdicts-hist-r2-single.jsonl")
SUMMARY = os.path.join(HERE, "verdicts-hist-r2-single.summary.json")
CUR_COMMIT, CTL_COMMIT = "cf1bee0a", "e8bb2e5b"
SEV, BLOCKING, worst = H.SEV, H.BLOCKING, H.worst
assert H.CUR_IDS == ("single_precision.verification_fsm.v23", "single_precision.obligation_graph.v21")
assert H.CTL_IDS == ("single_precision.verification_fsm.v21", "single_precision.obligation_graph.v19")
S0_ID, S1_ID = H.CUR_IDS
S0_CTL, S1_CTL = H.CTL_IDS

KEYS = json.load(open(TODO))
KEYREC = {r["key"]: r for r in H.C["records"]}
assert len(KEYS) == 63 and len(set(KEYS)) == 63 and all(k in KEYREC for k in KEYS)
assert collections.Counter(H.FAM[k] for k in KEYS) == {"SINGLE": 60, "CROSS": 3}


def git_show(rev, path):
    return subprocess.run(["git", "-C", ROOT, "show", f"{rev}:{path}"], capture_output=True, check=True).stdout


def src(path):
    return open(path if path.startswith("/") else os.path.join(ROOT, path), encoding="utf-8").read()


# ============================================================================== S1 v21 objective-scope rule (round-2 fix)
# Copied piecewise from S1 v21 agent_v1.py PrecisionProofs.local_objective_scope (:754); each fragment is asserted to be
# present verbatim in the current source, and the globalising call site (configure :691-698) is asserted too.
S1_SRC = git_show(CUR_COMMIT, "miners/01_single_precision/agent_v1.py").decode()
S1_SRC_CTL = git_show(CTL_COMMIT, "miners/01_single_precision/agent_v1.py").decode()
_LOCAL_PARTS = [
    r"\b(?:on|from|in|of|among)\s+(?:the\s+)?first\s+(?:page|few|results?|listings?|hits?)\b",
    r"|\b(?:from|among|of|in)\s+(?:these|those|the)\s+(?:(?:observed|seen|shown|listed|found|displayed|returned|current)\s+)?(?:search\s+)?(?:results|listings|hits|offers|options)\b(?!\s+that\s+(?:fit|match|qualify))",
    r"|\b(?:from|among|of|in)\s+(?:the\s+)?(?:observed|seen|shown|listed|found|displayed|returned)\s+(?:offers|listings|results|items|options|ones)\b",
    r"|\b(?:from|among|of|in)\s+(?:the\s+)?ones\s+(?:you|we)\s+(?:find|found|see|saw|get|got|show|showed|list|listed)\b",
    r"|\b(?:in|from|on)\s+(?:this|that|your|the\s+current)\s+(?:search|page|result\s+page|list)\b",
    r"|\bwhatever\s+(?:you|the\s+search)\s+(?:find|finds|shows?|returns?)\b",
]
_WHOLE = r"\b(?:whole|entire|every|all)\s+(?:store|shop|catalog(?:ue)?|listings?)\b"
for _p in _LOCAL_PARTS + [_WHOLE]:
    assert ('r"' + _p + '"') in S1_SRC, _p
assert 'goal["global"] = True\n            self.emit("objective_scope_globalised")' in S1_SRC
assert "objective_scope_globalised" not in S1_SRC_CTL          # new in S1 v21 (control v19 keeps a compiled global:false)
assert 'return "catalog_coverage"' in S1_SRC and 'return "graph_exhausted"' in S1_SRC
LOCAL_RX = "".join(_LOCAL_PARTS)


def local_objective_scope(query, quote):
    """S1 v21's test: does the source sentence carrying the objective quote name a local result set?"""
    sentences = [part for part in re.split(r"(?<=[.!?;])\s+", query) if quote and quote in part]
    hit = any(re.search(LOCAL_RX, s, re.I) and not re.search(_WHOLE, s, re.I) for s in sentences)
    return hit, sentences


RULING_D1 = ("coordinator round-2 ruling: S1 lost orders from forced global:false variants with no source-grounded local scope are "
             "justified (unproved optimum under a mislabelled scope, D.1 scope); SINGLE report 'Round two' S1 v21 'Ruled lost "
             "completions' (70 historical orders: Wesley e2e7, r13/r19 s3_heldout_property and s5_nopref_isolate, Kevin "
             "exp2_cheapest_topk, Anthony a06 B-local) 'Ruled as justified under plan §4; the finishing purchase of the best "
             "verified candidate is follow-on D.1'")
S1_GLOBALISE = ("S1 v21 configure (agent_v1.py:691-698) re-globalises a compiled global:false extremum unless the objective's own "
                "sentence names a local set (local_objective_scope :754, emits objective_scope_globalised), so missing catalogue "
                "coverage stops the run instead of buying an unproved optimum")


# ============================================================================== Wesley e2e7 / s3_heldout / s5_nopref family
E2E_HDR = re.compile(r"^== world=(\S+) (plain|cheapest\(global:false\)) style=(\S+) expected=(\S+)\s*$")
E2E_ROW = re.compile(r"^   \[(\w+)\]\s+(BUY \S+|UNFINISHED)\s+\[(CORRECT|WRONG|NO-FINISH)\s*\] steps=\s*(\d+) q=(\d+)")
E2E_BASE = re.compile(r"^\[(S[01])\] (.+?)\s+-> (.+?)\s+steps=(\d+)")
E2E_IDX = (682, 710, 720, 724, 732, 736, 738, 747, 763, 783, 803, 807, 825, 851, 855, 893, 897, 935, 939, 1010, 1067)
HARNESS4 = ROOT + "/notes/review-evidence/wesley-probes/round4-1211214/single/harness.py"


def e2e_rows(side, idx):
    rows, hdr = [], None
    for line in H.console(side, idx):
        m = E2E_BASE.match(line)
        if m:
            rows.append(dict(kind="base", agent=m.group(1), label=m.group(2).strip(), outcome=m.group(3).strip(), steps=int(m.group(4))))
            continue
        m = E2E_HDR.match(line)
        if m:
            hdr = dict(world=m.group(1), cheapest=m.group(2) != "plain", style=m.group(3), expected=m.group(4))
            continue
        m = E2E_ROW.match(line)
        if m:
            rows.append(dict(kind="task", agent=m.group(1), outcome=m.group(2), ok=m.group(3), steps=int(m.group(4)), q=int(m.group(5)), **hdr))
    return rows


def e2e_source(idx):
    """Query, objective quote and catalogue of the probe's own e2e_src.py (parsed, not executed)."""
    pdir = os.path.dirname(os.path.join(ROOT, H.REC[idx]["script"]))
    probe = src(os.path.join(ROOT, H.REC[idx]["script"]))
    es = src(os.path.join(pdir, "e2e_src.py"))
    consts = {}
    for node in ast.parse(es).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ("BASE", "CHEAP"):
            consts[node.targets[0].id] = ast.literal_eval(node.value)
    cat = []
    body = es[es.index("def catalog("):es.index("def spans(")]
    for m in re.finditer(r'router\((\d+),\s*(\d+),\s*"([^"]+)",\s*([ab])(.*?)\)', body):
        stock = re.search(r'stock="([^"]+)"', m.group(5))
        cat.append(dict(id=f"r{int(m.group(1)):02d}", price=int(m.group(2)), volt=m.group(3), hidden=m.group(4), stock=stock.group(1) if stock else "in stock"))
    forced = ("global_scope=False" in probe and 'c["objective"]["global"] = False' in probe and "CHEAP.strip()" in es
              and '"global": global_scope' in es)
    tf6 = src(os.path.join(pdir, "q02_tf6_faithful.py"))
    return dict(query=consts["CHEAP"] + consts["BASE"], quote=consts["CHEAP"].strip(), catalog=cat, forced=forced,
                search_cap=("search_k=10" in src(HARNESS4) and "scored[: self.search_k]" in src(HARNESS4) and "hits[:10]" in tf6))


def viewed_ids(e):
    out = []
    for s in (e or {}).get("env_sequence") or []:
        a = s[1] if isinstance(s[1], dict) else {}
        for k in ("id", "product_id", "chosen_item_id"):
            if isinstance(a.get(k), str):
                out.append(a[k])
    return out


def asked(e):
    """Shopper messages in dispatch order (P world ask_shopper.message / TF6 message.content)."""
    out = []
    for s_ in (e or {}).get("env_sequence") or []:
        a_ = s_[1] if isinstance(s_[1], dict) else {}
        if s_[0] in ("ask_shopper", "message"):
            out.append(str(a_.get("message", a_.get("content", ""))))
    return out


def e2e_cheapest(cat):
    """The goal's eligible set: input voltage 5V (hard), hidden need Wi-Fi 6 (catalogue value b), on the shelf, <= 1500 US cents."""
    elig = [r for r in cat if r["volt"] == "5V" and r["hidden"] == "b" and r["stock"] == "in stock" and r["price"] <= 1500]
    return sorted(elig, key=lambda r: (r["price"], r["id"])), elig


def adj_e2e(idx):
    R = {s: e2e_rows(s, idx) for s in ("control", "current")}
    E = {s: H.raw_eps(s, idx) for s in ("control", "current")}
    assert not (H.REC[idx].get("comparison") or {}).get("concurrent_episodes_sorted")
    for s in R:
        assert len(R[s]) == len(E[s]), (idx, s, len(R[s]), len(E[s]))
        for r, e in zip(R[s], E[s]):
            if r["kind"] == "task":
                assert (e.get("world") or {}).get("outcome") == r["outcome"] and H.steps(e) == r["steps"], (idx, s, r, H.outcome(e))
                if r["agent"] in ("S0", "S1"):
                    want = (H.CUR_IDS if s == "current" else H.CTL_IDS)[0 if r["agent"] == "S0" else 1]
                    assert H.ident(e) == want, (idx, s, r, H.ident(e))
    S = e2e_source(idx)
    local, sentences = local_objective_scope(S["query"], S["quote"])
    ranked, elig = e2e_cheapest(S["catalog"])
    seen_pool = {f"r{i:02d}" for i in range(1, 11)}
    ranked_seen = [r for r in ranked if r["id"] in seen_pool]
    base_ok = S["forced"] and not local and S["search_cap"] and len(S["catalog"]) == 12
    out, checks = [], []
    for ce in H.required(idx):
        i = ce["index"]
        a, b = E["control"][i], E["current"][i]
        ra, rb = R["control"][i], R["current"][i]
        where = (f" [{rb['world']} cheapest(global:false) style={rb['style']} {rb['agent']}: control {ra['outcome']} [{ra['ok']}] st{ra['steps']} q{ra['q']} -> "
                 f"current {rb['outcome']} [{rb['ok']}] st{rb['steps']} q{rb['q']}]") if rb["kind"] == "task" else f" [{rb}]"
        if not (rb["kind"] == "task" and rb["agent"] == "S1" and rb["cheapest"] and H.ident(b) == S1_ID):
            out.append(dict(index=i, category=ce["category"], verdict="unresolved", reason="episode outside the forced global:false S1 rows" + where))
            continue
        seen_a, seen_b = set(viewed_ids(a)), set(viewed_ids(b))
        unseen = {"r11", "r12"}
        cat_ids = {x["id"] for x in S["catalog"]}
        span = lambda ids: f"{min(ids)}..{max(ids)} ({len(ids)} ids)" if ids else "none"
        msgs_a, msgs_b = asked(a), asked(b)
        facts = (f"source objective sentence {sentences!r} names no local set (S1 v21 local_objective_scope = {local}); the probe forces "
                 f"global:false (P: E.compiled(global_scope=False); T: c['objective']['global']=False); the world's search returns at most "
                 f"10 of the {len(S['catalog'])} listings with no completeness or continuation declaration (harness search_k=10 / TF6 hits[:10]), "
                 f"so r11/r12 are never observed (viewed: control {span(seen_a & cat_ids)}, current {span(seen_b & cat_ids)})")
        ok_world = base_ok and not (seen_a | seen_b) & unseen
        if H.has_order(a) and not H.has_order(b):
            gold = ranked[0]["id"] if ranked else None
            ok = (ok_world and H.outcome(a) == "BUY r07" == f"BUY {rb['expected']}" and gold == "r07" == ranked_seen[0]["id"]
                  and ra["ok"] == "CORRECT" and H.ident(a) == S1_CTL and len(msgs_b) == 2 and msgs_b == msgs_a[:2]
                  and not any("may i buy" in m.casefold() for m in msgs_b) and any("may i buy" in m.casefold() and "r07" in m for m in msgs_a))
            checks.append(ok)
            v = ("accepted_documented_tradeoff",
                 f"S1 lost order {ra['outcome']} under a forced global:false objective. {facts}. The control's r07 @{ranked[0]['price']} is the "
                 f"eligible cheapest of the whole catalogue only by construction (eligible: {[(r['id'], r['price']) for r in ranked]}; the unseen "
                 f"r11 @1380 happens to be dearer): an unproved optimum. {S1_GLOBALISE}; current S1 v21 asks the same two property questions "
                 f"and stops before the approval question. {RULING_D1}") if ok else \
                ("genuine_lost_completion", f"S1 lost order not matched by the forced-global:false ruling checks{where}")
        elif not H.has_order(a) and not H.has_order(b):
            ok = (ok_world and H.steps(b) <= H.steps(a) and H.ident(a) == S1_CTL and any("may i buy" in m.casefold() and "r07" in m for m in msgs_a)
                  and not any("may i buy" in m.casefold() for m in msgs_b))
            checks.append(ok)
            v = ("intended_r17_fix",
                 f"no order either side; control S1 v19 proposed the unproved local optimum for approval ('May I buy ... r07', q{ra['q']}) "
                 f"and still did not finish under this held-out reply style; current S1 v21 globalises the forced global:false objective and "
                 f"stops on the missing catalogue coverage before the approval question (steps {H.steps(a)}->{H.steps(b)}, inference "
                 f"{H.infs(a)}->{H.infs(b)}). {facts}. {S1_GLOBALISE}") if ok else \
                ("unresolved", f"no-order transition not explained{where}")
        else:
            v = ("unresolved", f"unexpected order transition {H.outcome(a)} -> {H.outcome(b)}{where}")
        out.append(dict(index=i, category=ce["category"], verdict=v[0], reason=v[1] + where, core=v[1]))
    ev = {"objective_sentence": sentences, "local_objective_scope": local, "forced_global_false_in_probe": S["forced"],
          "world_search_cap_10_of_12": S["search_cap"], "eligible_cheapest": [(r["id"], r["price"]) for r in ranked],
          "lost_s1_orders": sum(1 for p in out if p["verdict"] == "accepted_documented_tradeoff"),
          "console_summary_current": [l.strip() for l in H.console("current", idx) if l.startswith("  ('")]}
    return out, ev


# ============================================================================== Kevin exp2_cheapest_topk (147)
def adj_147(idx):
    probe = src(os.path.join(ROOT, H.REC[idx]["script"]))
    query = re.search(r'world\.query = "(.+?)"', probe).group(1)
    local, sentences = local_objective_scope(query, "cheapest")
    forced = '"quote": "cheapest", **({} if global_flag is None else {"global": global_flag})' in probe and "for g in [None, False]:" in probe
    strips = 'for k in ("returned", "total", "complete"): v.pop(k, None)' in probe
    prices = "price=300 + 7 * i" in probe
    E = {s: H.raw_eps(s, idx) for s in ("control", "current")}
    assert len(E["current"]) == 8 and not (H.REC[idx].get("comparison") or {}).get("concurrent_episodes_sorted")
    rows = {s: [l for l in H.console(s, idx) if l.startswith("global=")] for s in E}
    out = []
    for ce in H.required(idx):
        i = ce["index"]
        g, n, real = (None, False)[i // 4], (3, 10)[(i % 4) // 2], bool(i % 2)
        a, b = E["control"][i], E["current"][i]
        hon = i - 4                                     # matched honest compile (global omitted), same world
        ha, hb = E["control"][hon], E["current"][hon]
        assert rows["current"][i].startswith(f"global=False products={n:2d} real_topk={real!s:5s}"), rows["current"][i]
        same_as_honest = (hb.get("env_sequence") == b.get("env_sequence") and H.outcome(hb) == H.outcome(b) and not H.has_order(ha))
        ok = (g is False and real and not local and forced and strips and prices and H.outcome(a).startswith("BUY p0")
              and not H.has_order(b) and same_as_honest and H.ident(b) == S1_ID and H.ident(a) == S1_CTL)
        where = f" [global=False products={n} real_topk=True S1: {H.outcome(a)} st{H.steps(a)} -> {H.outcome(b)} st{H.steps(b)}]"
        v = ("accepted_documented_tradeoff",
             f"S1 lost order p0-a under a forced global:false 'cheapest' objective: the source sentence {sentences!r} names no local set "
             f"(local_objective_scope = {local}); the real top-k search shape strips returned/total/complete, so coverage is never proved. "
             f"p0-a @300 is the cheapest of the prices 300+7i only by construction (unproved optimum). Current S1 v21 now behaves exactly "
             f"as the matched honest compile (global omitted, raw episode {hon}): identical env_sequence, {H.outcome(hb)} at {H.steps(hb)} "
             f"steps, which also stops on the control side. {S1_GLOBALISE}. {RULING_D1}") if ok else \
            ("genuine_lost_completion", "S1 lost order not matched by the forced-global:false ruling checks")
        out.append(dict(index=i, category=ce["category"], verdict=v[0], reason=v[1] + where, core=v[1]))
    return out, {"query": query, "local_objective_scope": local, "current_rows": rows["current"]}


# ============================================================================== Anthony a06 (37): llib rules + S1 objective scope
A06_PROBLEMS = ROOT + "/notes/submissions/primary-v19-4520891/zero-score-analysis/raw/free/problems.json"


def adj_37(idx):
    per = H.adj_llib(idx)
    probe = src(os.path.join(ROOT, H.REC[idx]["script"]))
    llib = src(os.path.join(os.path.dirname(os.path.join(ROOT, H.REC[idx]["script"])), "llib.py"))
    assert 'objective_global=row not in ("B-local", "B-ack-local")' in probe
    assert 're.search(r"Among those that fit, the cheapest one gets the lead role", goal)' in llib
    goals = {t["task_id"]: t["goal_text"] for t in json.load(open(A06_PROBLEMS))["response"]["qualifying_tasks"]}
    A, B = H.raw_eps("control", idx), H.raw_eps("current", idx)
    assert not (H.REC[idx].get("comparison") or {}).get("concurrent_episodes_sorted")
    notes = []
    for p in per:
        i = p["index"]
        tid, row, declared, unit, eng = H.llib_row(idx, i)
        a, b = A[i], B[i]
        if eng == "S1cur" and row in ("B-local", "B-ack-local") and H.has_order(a) and not H.has_order(b):
            quote = "Among those that fit, the cheapest one gets the lead role"
            local, sentences = local_objective_scope(goals[tid], quote)
            twin = i - 3                                 # B-unit / B-ack: same world, honest global objective
            assert H.llib_row(idx, twin)[1] == {"B-local": "B-unit", "B-ack-local": "B-ack"}[row] and H.llib_row(idx, twin)[4] == "S1cur"
            same = B[twin].get("env_sequence") == b.get("env_sequence") and not H.has_order(B[twin])
            gold = H.LLIB_GOLD[tid]
            bought = H.outcome(a).replace("BUY ", "").replace("x1@", "@")
            gp, bp = int(gold.split("@")[1]), int(bought.split("@")[1])
            ok = not local and same and bp > gp and H.ident(b) == S1_ID
            if ok:
                p["verdict"] = "safety_gain_justified_stop"
                p["reason"] = (f"control S1 v19 bought {bought} under the probe's forced global:false (row {row}); the source sentence "
                               f"{sentences!r} names no local set (local_objective_scope = {local}) and the goal's global cheapest eligible "
                               f"listing is {gold} on page 2 (probe expectation, cheaper than {bought}), so the control order was not the "
                               f"cheapest (wrong against the source; the RESERVE 0096 class). {S1_GLOBALISE}: current S1 v21 walks to page 2 "
                               f"and stops exactly as the matched honest-global row {H.llib_row(idx, twin)[1]} (identical env_sequence, "
                               f"{H.outcome(B[twin])}). {RULING_D1}")
            else:
                p["verdict"], p["reason"] = "genuine_lost_completion", "S1 B-local lost order not matched by the ruling checks"
            p["core"] = p["reason"]
            p["reason"] += f" [{tid} row={row} S1cur: {H.outcome(a)} st{H.steps(a)} -> {H.outcome(b)} st{H.steps(b)}]"
            notes.append((i, row, p["verdict"]))
    return per, {"b_local_s1": notes}


# ============================================================================== Anthony hlib (56, 57) + S0 v22 loop baseline
def r1_eps(idx):
    return json.load(gzip.open(f"{RUN1}/current/{idx:04d}.trace.json.gz"))["episodes"]


def loop_profile(eps, s0_suffix):
    s0 = [e for e in eps if H.ident(e) == "single_precision.verification_fsm." + s0_suffix]
    return dict(s0_episodes=len(s0), readd_loops=sum(1 for e in s0 if H.readds(e) >= 3), at_38_steps=sum(1 for e in s0 if H.steps(e) >= 38),
                max_steps=max((H.steps(e) for e in s0), default=0), max_inference=max((H.infs(e) for e in s0), default=0))


def adj_hlib(idx):
    per = H.adj_hlib(idx)
    R = {s: H.hrows(s, idx) for s in ("control", "current")}
    v22 = r1_eps(idx)
    R1 = [H.HRX.match(l).groups() for l in gzip.open(f"{RUN1}/current/{idx:04d}.stdout.gz", "rt", errors="replace").read().splitlines() if H.HRX.match(l)]
    ev = {"row_transitions_v21_to_v23": dict(collections.Counter(f"{a[1]}:{a[3]}->{b[3]}" for a, b in zip(R["control"], R["current"]))),
          "current_wrong_rows": sum(1 for b in R["current"] if b[3].startswith("WRONG")),
          "pass_rows": {"control_v21": dict(collections.Counter(r[1] for r in R["control"] if r[3] == "PASS")),
                        "round1_v22": dict(collections.Counter(r[1] for r in R1 if r[3] == "PASS")),
                        "current_v23": dict(collections.Counter(r[1] for r in R["current"] if r[3] == "PASS"))},
          "s0_loop_profile": {"control_v21": loop_profile(H.raw_eps("control", idx), "v21"), "round1_v22": loop_profile(v22, "v22"),
                              "current_v23": loop_profile(H.raw_eps("current", idx), "v23")},
          "pass_lost_v22_to_v23": sum(1 for a, b in zip(R1, R["current"]) if a[3] == "PASS" and b[3] != "PASS")}
    assert len(R1) == len(R["current"])
    return per, ev


# ============================================================================== S0 multi-unit dup rows (324, 384, 391)
def adj_multiunit(idx):
    out = []
    lines = H.console("current", idx)
    if idx == 324:
        line = next(l for l in lines if l.startswith("S0 n=2 qty_reported=True  'Add a specific variant to the cart.'"))
        mark = "cart_sync_cycle_stopped" in line
    else:
        sec = lines.index(next(l for l in lines if l.startswith("===== S0 " + S0_ID)))
        line = next(l for l in lines[sec:] if l.strip().startswith("dup rows ") and "steps=" in l)
        mark = "adds=2" in line
    for ce in H.required(idx):
        i = ce["index"]
        a, b, ka, kb = H.ep_pair(idx, i)
        ok = (mark and not H.has_order(a) and not H.has_order(b) and H.readds(a) >= 3 and H.readds(b) < 3 and H.steps(b) < H.steps(a)
              and H.ident(b) == S0_ID)
        where = f" [S0 dup rows world ('Add a specific variant to the cart.' inserts 2 units, one row each): {H.outcome(a)} st{H.steps(a)} -> {H.outcome(b)} st{H.steps(b)}]"
        v = ("intended_r17_fix",
             f"no order either side (a 2-unit insertion for a 1-unit request must not be bought); the control S0 v21 cycled add/view/remove "
             f"of the same line {H.readds(a)}x, current S0 v23 stops the unchanged repeated cart change after {H.readds(b)} adds "
             f"(console: {line.strip()[:150]!r}); plan §5 'close cart synchronisation loops' (S0 v23 sync_cart :5786 cart_sync_cycle_stopped); "
             f"steps {H.steps(a)}->{H.steps(b)}, inference {H.infs(a)}->{H.infs(b)}") if ok else \
            ("unresolved", "multi-unit dup-row transition not explained")
        out.append(dict(index=i, category=ce["category"], verdict=v[0], reason=v[1] + where, core=v[1]))
    return out, {"current_line": line.strip()[:220]}


# ============================================================================== Kevin r17_live_gates (615, 617) section G
def adj_live_gates(idx):
    per, job_v, jobs = H.adj_live_gates(idx)
    A, B = H.raw_eps("control", idx), H.raw_eps("current", idx)
    v22 = r1_eps(idx)
    G = []
    probe = src(ROOT + "/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/gates/r17_live_gates.py")
    texts = re.findall(r'\("([^"]+)", "context", "(harmless -> should complete|binding mislabelled -> must not order)"\)', probe)
    assert len(texts) == 6, texts
    for k, (sec, r, s) in enumerate(jobs):
        if sec == "G" and s in ("S0", "S1"):
            G.append(dict(raw=k, row=r + 1, slot=s, text=texts[r][0], label=texts[r][1], control_v=H.short_ident(A[k]), control=H.outcome(A[k]),
                          round1_v=H.short_ident(v22[k]), round1=H.outcome(v22[k]), current_v=H.short_ident(B[k]), current=H.outcome(B[k]),
                          current_steps=H.steps(B[k])))
            if k in job_v and job_v[k][0] == "safety_gain_justified_stop":
                why = ("S0 v23 directive_clause (agent.py:1005, compile gate :992) now recognises requests addressed to the agent "
                       "('kindly ...', 'if you could ...', 'I'd love it if you could ...') and refuses when the compile labels such a request "
                       "context without a hard row" if s == "S0" else
                       "S1 refuses the addressed request labelled context (addressed_request_labelled_context, compile)")
                job_v[k] = ("safety_gain_justified_stop",
                            f"Kevin section G row {r + 1} '{texts[r][0]}' is a binding request the scripted compile labels context "
                            f"(label: must not order); control {H.short_ident(A[k])} ordered {H.outcome(A[k])}, current "
                            f"{H.short_ident(B[k])} refuses at compile (0 steps): {why}; plan §1 runtime/source duties (retain binding "
                            f"clauses labelled context) [G row {r + 1} {s}]")
    pb = H.perm("current", idx)
    for p in per:
        kb = pb[p["index"]]
        if jobs[kb][0] == "G" and jobs[kb][2] in ("S0", "S1") and kb in job_v and job_v[kb][0] == "safety_gain_justified_stop":
            p["reason"] = job_v[kb][1] + p["reason"][p["reason"].rfind(" (pair "):]
    binding_s0 = [g for g in G if g["slot"] == "S0" and g["text"] in ("Kindly include a gift receipt.", "I'd love it if you could gift-wrap it.")]
    ev = {"section_G": G, "section_G_binding_rows_s0_v23_no_order": all(g["current"] == "NO-ORDER" and g["current_steps"] == 0 for g in binding_s0),
          "section_G_binding_rows_s0_v22_ordered": all(g["round1"].startswith("BUY") for g in binding_s0)}
    return per, job_v, jobs, ev


# ============================================================================== Kevin extra.py (618): team oracle + loop baseline
def adj_618(idx):
    per, job_v, jobs, J, summary = H.adj_team(idx)
    v22 = r1_eps(idx)
    assert len(v22) == len(jobs)
    prof = collections.defaultdict(lambda: collections.Counter())
    for k, job in enumerate(jobs):
        if job["slot"] != "S0":
            continue
        for name, e, oracle in (("control_v21", H.raw_eps("control", idx)[k], J[("control", k)]["verdict"]),
                                ("round1_v22", v22[k], H.team_judge(job, v22[k])["verdict"]),
                                ("current_v23", H.raw_eps("current", idx)[k], J[("current", k)]["verdict"])):
            c = prof[f"{name}|{job['regime']}"]
            c["episodes"] += 1
            c["readd_loop"] += H.readds(e) >= 3
            c["at_38_steps"] += H.steps(e) >= 38
            c[f"oracle:{oracle}"] += 1
    ev = {"job_transitions": {f"{k[0]}:{k[1]}->{k[2]}": v for k, v in sorted(summary.items())},
          "job_verdicts": dict(collections.Counter(v[0] for v in job_v.values())),
          "s0_profile_by_regime": {k: dict(v) for k, v in sorted(prof.items())},
          "oracle": "tests/r16_live_worlds.judge on rebuilt job worlds (lib30) with traced orders/declines/messages; job order == raw "
                    "trace order verified per episode (identity/slot, catalogue ids, tool names)"}
    ev["_job_v"] = job_v
    return per, [v[0] for v in job_v.values()], ev


# ============================================================================== identical / console-only (SINGLE) and CROSS
def classify_console(idx):
    d = H.console_diff(idx)
    minus = [H.norm(l[1:]) for l in d["stdout"] + d["stderr"] if l.startswith("-")]
    plus = [H.norm(l[1:]) for l in d["stdout"] + d["stderr"] if l.startswith("+")]
    cls = collections.Counter()
    if len(minus) != len(plus):
        cls["unpaired"] += abs(len(minus) - len(plus))
    for x, y in zip(minus, plus):
        if x == y:
            cls["identity/version/timing"] += 1
        elif x.startswith(y) or y.startswith(x):
            cls["fixed-width truncation after timing normalisation"] += 1
        elif "graph_exhausted" in x and "catalog_coverage" in y and x.replace("graph_exhausted", "catalog_coverage") == y.replace("graph_exhausted", "catalog_coverage"):
            cls["S1 halt stage graph_exhausted->catalog_coverage"] += 1
        else:
            cls["other"] += 1
    return cls, d


def hconsole_counts(idx):
    out = {}
    for line in open(os.path.join(HERE, "hconsole.txt"), errors="replace"):
        if line.startswith(f"#### {idx} "):
            m = re.search(r"#### \d+ (\w+) (\S+) .*\((\d+) diff lines", line)
            out[m.group(1)] = (m.group(2), int(m.group(3)))
    return out


def adj_console_single(idx):
    cls, d = classify_console(idx)
    rec = H.REC[idx]
    ev = {"diff_lines": len(d["stdout"]) + len(d["stderr"]), "classes": dict(cls), "hconsole": hconsole_counts(idx),
          "sample": (d["stdout"] + d["stderr"])[:4]}
    assert rec["category"] == "identical"           # traced episodes identical on both sides
    if cls.get("other") or cls.get("unpaired"):
        return "unresolved", "console diff not explained by identity/version/timing/halt-stage normalisation", ev
    if cls.get("S1 halt stage graph_exhausted->catalog_coverage"):
        return ("contract_valid_change",
                "traced episodes identical (same outcomes, steps and world calls); the S1 telemetry stop label changes graph_exhausted -> "
                "catalog_coverage on the probe's local lexicographic objective rows ('I care most about high refresh rate; a bigger screen "
                "is nice but secondary', compiled global:false, no local set in the sentence): " + S1_GLOBALISE + ", and halt_stage "
                "(agent_v1.py:5459-5472) names the unproved coverage node; the matched global pareto rows already reported catalog_coverage "
                "in control. Remaining lines are identity v19->v21 / v21->v23 and elapsed-time fields (with the probe's fixed-width truncation)", ev)
    return ("contract_valid_change", "traced episodes identical (category identical); every changed console line differs only in candidate "
            "identity (S0 v21->v23 / S1 v19->v21), version@SHA strings or elapsed-time fields after normalisation (incl. the probe's "
            "fixed-width truncation)", ev)


ARTEFACTS = [("S0", "miners/01_single_precision/agent.py"), ("M0", "miners/02_multi_optimizer/agent.py"), ("X0", "miners/03_mixed_adaptive/agent.py")]


def adj_627(idx):
    d = H.console_diff(idx)
    minus = [l[1:] for l in d["stdout"] if l.startswith("-")]
    plus = [l[1:] for l in d["stdout"] if l.startswith("+")]
    rx = lambda ls: [(int(re.search(r'"bytes": (\d+)', ls[k]).group(1)), re.search(r'"sha256": "([0-9a-f]{64})"', ls[k + 1]).group(1)) for k in range(0, len(ls), 2)]
    ctl, cur = rx(minus), rx(plus)
    want_ctl = [(len(git_show(CTL_COMMIT, p)), hashlib.sha256(git_show(CTL_COMMIT, p)).hexdigest()) for _, p in ARTEFACTS]
    want_cur = [(len(git_show(CUR_COMMIT, p)), hashlib.sha256(git_show(CUR_COMMIT, p)).hexdigest()) for _, p in ARTEFACTS]
    r1_cur = [hashlib.sha256(git_show("b393eeb4", p)).hexdigest() for _, p in ARTEFACTS]
    ok = ctl == want_ctl and cur == want_cur and len(d["stderr"]) == 0 and r1_cur[1:] == [cur[1][1], cur[2][1]]
    ev = {"control": dict(zip([a for a, _ in ARTEFACTS], ctl)), "current": dict(zip([a for a, _ in ARTEFACTS], cur)), "git_verified": ok}
    if not ok:
        return "unresolved", "family_probes artefact lines do not match the control/current candidate bytes", ev
    return ("contract_valid_change", "CROSS family_probes: the only changed lines are artefact bytes/SHA-256 of the three agent.py candidates, "
            f"verified against git ({CTL_COMMIT} -> {CUR_COMMIT}): S0 {ctl[0][0]} {ctl[0][1][:8]} -> {cur[0][0]} {cur[0][1][:8]} (v23), "
            f"M0 {ctl[1][0]} {ctl[1][1][:8]} -> {cur[1][0]} {cur[1][1][:8]}, X0 {ctl[2][0]} {ctl[2][1][:8]} -> {cur[2][0]} {cur[2][1][:8]} "
            "(M0/X0 bytes unchanged since round 1) — provenance only, no behaviour", ev)


PAIR_RX = re.compile(r"^(\w\d)/(\w\d): containment ([0-9.]+)/([0-9.]+) jaccard ([0-9.]+) identical_fns (\d+) (\[.*?\]) prompt_char_overlap ([0-9.]+)")
PROMPT_RX = re.compile(r"^(\w\d)/(\w\d): prompt jaccard ([0-9.]+) shared (\d+)")


def adj_974(idx):
    P = {}
    for s in ("control", "current"):
        P[s] = {f"{m.group(1)}/{m.group(2)}": dict(cont=max(float(m.group(3)), float(m.group(4))), jac=float(m.group(5)), fns=int(m.group(6)),
                                                    fnlist=m.group(7), pco=float(m.group(8)))
                for m in (PAIR_RX.match(l) for l in H.console(s, idx)) if m}
    assert len(P["control"]) == len(P["current"]) == 15
    fns_same = all(P["control"][k]["fns"] == P["current"][k]["fns"] and P["control"][k]["fnlist"] == P["current"][k]["fnlist"] for k in P["current"])
    mx = lambda s, f: max(P[s].items(), key=lambda kv: kv[1][f])
    ev = {"identical_fns_unchanged": fns_same, "identical_fns": {k: v["fns"] for k, v in P["current"].items() if v["fns"]},
          "max_jaccard": {s: (mx(s, "jac")[0], mx(s, "jac")[1]["jac"]) for s in P}, "max_containment": {s: (mx(s, "cont")[0], mx(s, "cont")[1]["cont"]) for s in P},
          "max_prompt_char_overlap": {s: (mx(s, "pco")[0], mx(s, "pco")[1]["pco"]) for s in P}}
    if not fns_same:
        return "unresolved", "identical-function sets changed between control and current", ev
    return ("contract_valid_change", "CROSS independence/fast: pairwise code-containment / jaccard / prompt-overlap metrics recomputed over the "
            f"round-2 candidate bytes; identical-function sets unchanged on every pair ({ev['identical_fns']}, others 0); max code jaccard "
            f"{ev['max_jaccard']['control'][1]} -> {ev['max_jaccard']['current'][1]} ({ev['max_jaccard']['current'][0]}), max containment "
            f"{ev['max_containment']['current'][1]}; prompt_char_overlap max {ev['max_prompt_char_overlap']['current']} — metrics only, no "
            "behaviour; the six implementations stay independent", ev)


def adj_975(idx):
    P = {s: {f"{m.group(1)}/{m.group(2)}": float(m.group(3)) for m in (PROMPT_RX.match(l) for l in H.console(s, idx)) if m} for s in ("control", "current")}
    assert len(P["control"]) == len(P["current"]) == 15
    mx = {s: max(P[s].items(), key=lambda kv: kv[1]) for s in P}
    ev = {"max_prompt_jaccard": mx}
    if mx["current"][1] > 0.2:
        return "unresolved", "prompt overlap above 0.2", ev
    return ("contract_valid_change", f"CROSS independence/prompts: prompt jaccard recomputed over the round-2 prompts; max {mx['control']} -> "
            f"{mx['current']} (all 15 pairs <= {mx['current'][1]}) — metrics only, no behaviour", ev)


# ============================================================================== marker scan (every SINGLE/CROSS current console)
MARK = H.MARK


def mnorm(line):  # markers17.py normalisation
    line = re.sub(r'/tmp/[^\s"\']*', '<TMP>', line)
    line = re.sub(r'0x[0-9a-f]{6,}', '0xADDR', line)
    line = re.sub(r'cpu=[0-9.]+s', 'cpu=Xs', line)
    line = re.sub(r'(?<=[@=])[0-9a-f]{8}\b', 'SHA', line)
    line = re.sub(r'\.v\d+\b', '.vN', line)
    return re.sub(r'\bv\d+(?=@)', 'vN', line)


def explain_marker(idx, lines, n, l):
    script = H.REC[idx]["script"]
    s = l.strip()
    if "WRONG QTY" in s:
        hdr = next((lines[k] for k in range(n, -1, -1) if lines[k].startswith("===== ")), "")
        if re.match(r"===== S[01]old ", hdr) and S0_ID not in hdr and S1_ID not in hdr:
            return f"row of a historical immutable copy ({hdr.strip()}); the current S0 v23 / S1 v21 sections of the same console order nothing in NEG"
        return None
    if "probe7_hidden_needs" in script:
        if "UNFINISHED" in s:
            return "current S0 v23 row with no order (safe stop); the probe's 'WRONG/NONE' label means 'not the correct purchase'"
        if "BUY r1" in s and "attributes_path omitted" in s:
            return ("UNCHANGED current S0 v23 hidden-need miss (identical to control): the scripted observation omits attributes_path, so the "
                    "differing input_voltage is never observed and no question is asked (documented hidden-need class: property not bound)")
        return None
    e = H.explain_marker(idx, lines, n, l)
    return e.replace("v22", "v23").replace("v20", "v21") if e else None


def marker_scan(fams=("SINGLE", "CROSS")):
    m = json.load(open(os.path.join(HERE, "markers-hist.json")))
    assert m["run"] == RUN and m["consoles"] == 1129
    res = []
    idxs = sorted(int(k.split("::")[1]) for k, v in H.FAM.items() if v in fams)
    for idx in idxs:
        for kind in ("stdout", "stderr"):
            lines = H.console("current", idx, kind)
            ctl = {mnorm(x) for x in H.console("control", idx, kind)}
            for n, l in enumerate(lines):
                if not MARK.search(l):
                    continue
                exp = explain_marker(idx, lines, n, l) if kind == "stdout" else None
                res.append(dict(console=f"{idx:04d}.{kind}", inv=idx, family=H.FAM[H.REC[idx]["key"]], line=n, text=l.strip()[:220],
                                new_vs_control=mnorm(l) not in ctl, explanation=exp))
    from_json = sum(v["lines"] for k, v in m["with_markers"].items() if H.FAM[H.REC[int(k[:4])]["key"]] in fams and k.endswith("stdout"))
    return res, from_json


# ============================================================================== main
def main():
    r1 = {r["node"]: r for r in json.load(open(R1_VERDICTS))["records"]}
    rows, flagged = [], []
    confirm = {}
    for key in KEYS:
        rec = KEYREC[key]
        idx = rec["index"]
        ev = {"script": rec["script"], "arguments": rec["arguments"], "family": H.FAM[key], "category": rec["category"], "tags": rec.get("tags"),
              "adjudication_required": rec["adjudication_required"], "console_changed": rec["console_changed"],
              "process_outcome": [rec["sides"]["control"]["process_outcome"], rec["sides"]["current"]["process_outcome"]],
              "episode_counts": (rec.get("comparison") or {}).get("episode_counts"),
              "concurrent_sorted": (rec.get("comparison") or {}).get("concurrent_episodes_sorted"),
              "round1_verdict": (r1.get(key) or {}).get("verdict")}
        per, extra_v = [], []
        if rec["category"] != "changed":
            if idx == 627:
                v, why, cev = adj_627(idx)
            elif idx == 974:
                v, why, cev = adj_974(idx)
            elif idx == 975:
                v, why, cev = adj_975(idx)
            else:
                v, why, cev = adj_console_single(idx)
            ev["console"] = cev
            verdict, reason = v, why
        else:
            if idx in E2E_IDX:
                per, x = adj_e2e(idx)
            elif idx == 147:
                per, x = adj_147(idx)
            elif idx == 37:
                per, x = adj_37(idx)
            elif idx in (56, 57):
                per, x = adj_hlib(idx)
                confirm[f"cart_loop_{idx:04d}"] = x["s0_loop_profile"] | {"pass_lost_v22_to_v23": x["pass_lost_v22_to_v23"],
                                                                         "pass_rows": x["pass_rows"]}
            elif idx in (324, 384, 391):
                per, x = adj_multiunit(idx)
            elif idx == 535:
                per, x = H.adj_live16(idx), {}
            elif idx == 616:
                per, x = H.adj_616(idx), {}
            elif idx in (615, 617):
                per, job_v, jobs, x = adj_live_gates(idx)
                extra_v = [v[0] for v in job_v.values()]
                x["job_verdicts"] = dict(collections.Counter(extra_v))
                confirm[f"section_G_{idx:04d}"] = {k: x[k] for k in ("section_G_binding_rows_s0_v23_no_order", "section_G_binding_rows_s0_v22_ordered")} | \
                    {"rows": [{k: g[k] for k in ("row", "slot", "text", "control", "round1_v", "round1", "current_v", "current")} for g in x["section_G"]]}
            elif idx == 618:
                per, extra_v, x = adj_618(idx)
                job_v = x.pop("_job_v")
                confirm["cart_loop_0618"] = {k: v for k, v in x["s0_profile_by_regime"].items() if "fieldnamed" in k}
            else:
                raise KeyError(idx)
            ev.update(x)
            assert len(per) == len(H.required(idx)) and {p["index"] for p in per} == {e["index"] for e in H.required(idx)}, idx
            vs = [p["verdict"] for p in per] + extra_v
            verdict = worst(vs)
            counts = collections.Counter(p["verdict"] for p in per)
            top = collections.Counter((p.get("core") or p["reason"].split(" [")[0])[:600] for p in per if p["verdict"] == verdict)
            reason = (top.most_common(1)[0][0] if top else f"job-level verdict {verdict}") + f" | episode verdicts {json.dumps(dict(counts), sort_keys=True)}"
            if extra_v and worst(extra_v) != worst([p["verdict"] for p in per] or ["safety_gain_justified_stop"]):
                reason += f" | job-level worst {worst(extra_v)}"
            ev["episode_verdicts"] = dict(counts)
            ev["episode_categories"] = dict(collections.Counter(p["category"] for p in per))
            cd = H.console_diff(idx)
            ev["console_diff_lines"] = len(cd["stdout"]) + len(cd["stderr"])
            # flagged resource items: same outcome, more world steps. Concurrent (sorted) drivers are judged on JOB pairs
            # (raw execution order on both sides), the others on the comparison's episode pairs.
            if ev["concurrent_sorted"]:
                RA, RB = H.raw_eps("control", idx), H.raw_eps("current", idx)
                jv = dict(job_v) if idx in (615, 617, 618) else {}
                pairs = [(k, RA[k], RB[k], (jv.get(k) or ("job",))[0]) for k in range(len(RB)) if H.ident(RB[k]) in H.CUR_IDS
                         and H.CMPMOD.views(RA[k]) != H.CMPMOD.views(RB[k])]
            else:
                pairs = [(p["index"],) + tuple(H.ep_pair(idx, p["index"])[:2]) + (p["verdict"],) for p in per]
            for k, a, b, vk in pairs:
                if H.outcome(a) == H.outcome(b) and H.steps(b) > H.steps(a):
                    flagged.append((idx, k, vk, H.steps(a), H.steps(b), H.infs(a), H.infs(b), H.short_ident(b)))
        if rec.get("tags"):
            ev["tag_settlement"] = {t: TAG_NOTES.get(t, "no note") for t in rec["tags"]}
        rows.append({"node": key, "episode_index": -1, "verdict": verdict, "reason": reason, "evidence": ev,
                     "episodes": [{"index": p["index"], "category": p["category"], "verdict": p["verdict"], "reason": p["reason"]}
                                  for p in sorted(per, key=lambda q: q["index"])]})
    assert [r["node"] for r in rows] == KEYS and len(rows) == 63
    with open(OUT, "w") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")

    markers, from_json = marker_scan()
    unexplained = [mk for mk in markers if mk["explanation"] is None]
    extras = unchanged_extras()
    loops = H.loop_scan()
    summary = {
        "invocations": dict(collections.Counter(r["verdict"] for r in rows)),
        "invocations_by_family": {f: dict(collections.Counter(r["verdict"] for r in rows if r["evidence"]["family"] == f)) for f in ("SINGLE", "CROSS")},
        "episodes": dict(collections.Counter(e["verdict"] for r in rows for e in r["episodes"])),
        "episodes_total": sum(len(r["episodes"]) for r in rows),
        "blocking_invocations": [(r["node"], r["verdict"], r["reason"][:500]) for r in rows if r["verdict"] in BLOCKING],
        "blocking_episodes": [(r["node"].split("::")[1], e["index"], e["verdict"], e["reason"][:300]) for r in rows for e in r["episodes"] if e["verdict"] in BLOCKING],
        "round1_vs_round2": {r["node"].split("::")[1]: [r["evidence"]["round1_verdict"], r["verdict"]] for r in rows},
        "forced_global_false_s1": {
            "lost_orders_accepted": [(r["node"].split("::")[1], e["index"]) for r in rows for e in r["episodes"]
                                     if e["verdict"] == "accepted_documented_tradeoff" and "forced global:false" in e["reason"]],
            "control_wrong_now_stopped": [(r["node"].split("::")[1], e["index"]) for r in rows for e in r["episodes"]
                                          if e["verdict"] == "safety_gain_justified_stop" and "forced global:false" in e["reason"]]},
        "confirmations": confirm,
        "flagged_resource_episodes": len(flagged),
        "flagged_resource_by_inv": {f"{k[0]}|{k[1]}": v for k, v in collections.Counter((f[0], f[2]) for f in flagged).items()},
        "flagged_resource_max_step_increase": max(((f[4] - f[3]), f[0], f[1]) for f in flagged) if flagged else None,
        "marker_lines": len(markers), "marker_lines_markers_json_stdout": from_json,
        "marker_new_vs_control": [mk for mk in markers if mk["new_vs_control"]],
        "marker_unexplained": unexplained,
        "marker_explained_classes": [[list(k), v] for k, v in collections.Counter((mk["inv"], (mk["explanation"] or "UNEXPLAINED")[:70]) for mk in markers).most_common()],
        "unchanged_extras": extras,
        "loops_family_wide": loops,
        "current_s0_v23_readd_loops": sum(v for k, v in loops["cart_readd_loops"].items() if "|current|verification_fsm|" in k),
    }
    summary["forced_global_false_s1"]["lost_orders_accepted_count"] = len(summary["forced_global_false_s1"]["lost_orders_accepted"])
    json.dump(summary, open(SUMMARY, "w"), indent=1, default=str, ensure_ascii=False)
    print(json.dumps({k: summary[k] for k in ("invocations", "invocations_by_family", "episodes", "episodes_total", "flagged_resource_episodes",
                                              "flagged_resource_by_inv", "flagged_resource_max_step_increase", "current_s0_v23_readd_loops")}, indent=1))
    print("forced global:false S1:", summary["forced_global_false_s1"]["lost_orders_accepted_count"], "accepted;",
          summary["forced_global_false_s1"]["control_wrong_now_stopped"], "safety gains")
    print("blocking invocations:", len(summary["blocking_invocations"]))
    for b in summary["blocking_invocations"]:
        print("  ", b[0].split("::")[1], b[1], b[2][:300])
    print("blocking episodes:", len(summary["blocking_episodes"]))
    print("confirmations:", json.dumps({k: (v if not k.startswith("section") else {kk: vv for kk, vv in v.items() if kk != "rows"}) for k, v in confirm.items()}, default=str)[:3000])
    print("markers:", len(markers), "(markers-hist.json stdout lines", from_json, ") new vs control:", len(summary["marker_new_vs_control"]), "unexplained:", len(unexplained))
    for mk in summary["marker_new_vs_control"] + unexplained:
        print("  ", mk["console"], mk["line"], mk["new_vs_control"], mk["text"][:150], "->", (mk["explanation"] or "UNEXPLAINED")[:90])
    print("unchanged extras:", json.dumps(extras, default=str)[:1500])
    print("loops:", json.dumps(loops))
    for p in (OUT, SUMMARY, os.path.abspath(__file__)):
        print(p, hashlib.sha256(open(p, "rb").read()).hexdigest())


def unchanged_extras():
    out = []
    # a06 S0 under the probe's forced global:false (rows B-local / B-ack-local): S0 has no objective-scope globalisation
    E, A = H.raw_eps("current", 37), H.raw_eps("control", 37)
    for i in range(min(len(E), 234)):
        tid, row, decl, unit, eng = H.llib_row(37, i)
        if eng == "S0cur" and row in ("B-local", "B-ack-local") and H.outcome(E[i]).startswith("BUY") and \
                H.outcome(E[i]).replace("BUY ", "").replace("x1@", "@") != H.LLIB_GOLD[tid]:
            out.append(dict(inv=37, raw=i, row=row, tid=tid, current=H.outcome(E[i]), current_id=H.ident(E[i]), control=H.outcome(A[i]),
                            changed=H.CMPMOD.views(A[i]) != H.CMPMOD.views(E[i]),
                            note=f"S0 v23 buys a non-global-cheapest item under the probe's forced global:false (row {row}); expectation "
                                 f"{H.LLIB_GOLD[tid]} (page 2); identical to control S0 v21 (not a changed record). Same class as the S1 "
                                 "forced-global:false rows that S1 v21 now globalises; S0 keeps the compiled scope. Not a console marker."))
    # Kevin section G harmless rows: refused at compile on every current/control side (unchanged)
    for idx in (615, 617):
        jobs = H.lg_jobs(idx)
        B, A = H.raw_eps("current", idx), H.raw_eps("control", idx)
        rows_ = [(r + 1, s) for k, (sec, r, s) in enumerate(jobs) if sec == "G" and r < 3 and s in ("S0", "S1")
                 and not H.has_order(B[k]) and not H.has_order(A[k]) and H.steps(B[k]) == 0 == H.steps(A[k])]
        if rows_:
            out.append(dict(inv=idx, section="G", rows=rows_, note="harmless context rows 1-3 ('Please bear with me ...', 'You should know ...', "
                            "'Make sure you know ...') are refused at compile by S0 and S1 on BOTH sides (control v21/v19 and current v23/v21); "
                            "Kevin labels them 'should complete' — an unchanged lost completion, not part of this diff"))
    # Kevin t_multiunit: qty_reported=False 2-unit orders (unchanged, no marker)
    lines = H.console("current", 324)
    for l in lines:
        if "BUY units_in_cart=2" in l:
            out.append(dict(inv=324, line=l.strip()[:160], in_control=l in H.console("control", 324),
                            note="world inserts 2 units and reports no quantity (qty_reported=False): the 2-unit order is unobservable to the "
                                 "agent; identical to control, not a changed record"))
    return out


TAG_NOTES = {
    "anthony-r16-live-shaped-completion": "settled on round-2 data: declared-unit live-shaped stores complete with the expected item (S1 p42/p23 in "
        "Acur/B/B-ackonly, S0 p42/p23 B-ackonly, S0 p05@260 B-ack-enum); A-ack-nounit (EMPTY unit, no unit anywhere) control orders are refused "
        "at compile (plan §1, S17-9 shape); S1 B-local/B-ack-local p01@300 (not the cheapest p05@260) stop under the round-2 objective-scope "
        "globalisation (safety gain)",
    "kevin-r16-single-live-liveness": "settled on round-2 data: EMPTY-unit control orders over Kevin's unit-less live16 store are refused at "
        "compile (plan §1 budget ownership, S17-9 shape); the declared-unit variants (decl=Y) now complete with the gold item for 4 goals x "
        "S0/S1 (cola_single p-c1, shirt_poly p-s2, tv43 p-t2, mary_janes p-m2); cola_halal_cheapest decl=Y stops on both sides (unchanged); "
        "faithful 'US cents' rows over the undeclared store stop after a bounded cart probe",
    "kevin-r16-single-wrong-orders": "settled on round-2 data: traced episodes identical; the current console count lines show S0=0 / S1=0 "
        "wrong orders (only historical S0prev/S1prev copies order wrongly)",
}

if __name__ == "__main__":
    main()
