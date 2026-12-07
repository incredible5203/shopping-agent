"""Scratch (R17 round 3): re-adjudicate the release-tests-5 records that are neither byte-identical nor identity-only
to release-tests-4 (7 records: 2 new S0 round-3 test nodes, the a06 B-ack-local cola S0 episode, 4 replay console keys).
Every check below is asserted against the raw run files; a failed assertion means the record needs a human look.
usage: adjudicate_r3_tests.py PAIRED_DIR OLD_VERDICTS.json OUT.jsonl"""
import gzip, hashlib, json, re, sys
P, OLDV, OUT = sys.argv[1:4]
R4, R5 = P + '/release-tests-4', P + '/release-tests-5'
c5 = json.load(open(R5 + '/comparison.json'))
old = {(r['node'], r['episode_index']): r for r in json.load(open(OLDV))['records']}
rows = []

def ep(node, index):
    return next(e for e in c5['changed'][node]['episodes'] if e['index'] == index)

TMP = re.compile(r'/paired-release-tests-\d+-\d+/')

def stdout(run, side, case):  # the per-run scratch directory name is normalized (temp path only)
    return TMP.sub('/paired-RUN/', gzip.open(f'{run}/{side}/{case}.stdout.gz', 'rt').read()).splitlines()

def stderr(run, side, case):
    return gzip.open(f'{run}/{side}/{case}.stderr.gz', 'rt').read()

def changed_lines(a, b):
    assert len(a) == len(b), (len(a), len(b))
    return [i for i, (x, y) in enumerate(zip(a, b)) if x != y]

# 1-2. New S0 round-3 test nodes: forced global:false on the cheapest-router world (true cheapest p-1f868d805b47 @750 on page two).
for term in ('direct', 'wesley'):
    node = f'pytest::tests/test_six_candidate_r17_single_s0_round3.py::test_forced_local_scope_never_buys_an_unproved_cheapest[{term}]'
    e = ep(node, 0)
    wa, wb = e['differences']['world']['a'], e['differences']['world']['b']
    oa = [(l['id'], o['charged']) for o in wa['orders'] for l in o['lines']]
    ob = [(l['id'], o['charged']) for o in wb['orders'] for l in o['lines']]
    assert oa == [('p-aed64b8aeb80', 1200)] and ob == [('p-1f868d805b47', 750)], (oa, ob)
    rows.append({'node': node, 'episode_index': 0, 'verdict': 'intended_r17_fix',
                 'reason': f'New round-3 S0 test (terminal={term}) on the cheapest-router world t-0040fbe66b with the compiled objective forced to '
                           'global:false. Control S0 v21 certified the page-1 best and bought p-aed64b8aeb80 @1200 (not the cheapest: a wrong order in control). '
                           'Current S0 v24 restores the ungrounded local scope to global, reads page two and buys the true cheapest p-1f868d805b47 @750 '
                           '(the gold named in tests/test_six_candidate_r17_single_s1_round2.py). This is the round-3 local-scope cheapest guard; the test passes on current.',
                 'evidence': {'family': 'single', 'candidate': e['candidate'], 'category': e['category'], 'order_control': oa, 'order_current': ob,
                              'world_calls': [wa.get('world_calls'), wb.get('world_calls')], 'outcomes': c5['changed'][node].get('outcomes'),
                              'gold': 'p-1f868d805b47 @750 (t-0040fbe66b strict cheapest, page two)'}})

# 3. a06 B-ack-local cola S0 episode (tracer ordinal 64 on current).
node = 'replay::r16-single-a06_post_compile::<unmarked>'
e = ep(node, 64)
wa, wb = e['differences']['world']['a'], e['differences']['world']['b']
assert wa['outcome'] == 'BUY p01x1@300' and wb['outcome'] == 'NO-FINISH' and wb['orders'] == [], (wa, wb)
cur = json.load(gzip.open(R5 + '/current/r16-single-a06_post_compile.json.gz'))
e64 = next(x for cs in cur['cases'] for x in cs['episodes'] if x['ordinal'] == 64)
assert e64['candidate']['identity'] == 'single_precision.verification_fsm.v24' and e64['world']['orders'] == [] and not e64['terminal_calls'], e64['terminal_calls']
rows.append({'node': node, 'episode_index': 64, 'verdict': 'intended_r17_fix',
             'reason': 'Anthony a06 cola goal t-108fbf1075 (expect BUY p05@260, cheapest halal <=450, on page 2), row B-ack-local, S0cur. '
                       'Control S0 v21 (and round-2 S0 v23) certified the page-1 best and bought p01 @300: the wrong order reported in '
                       'unchanged-unsafe-scan-2. S0 v24 restores the ungrounded local scope to global, so the unproved optimum is no longer '
                       'certified: the recorded episode ends with p01 in the cart and no checkout (NO-FINISH, 7 steps, no order, no terminal call), '
                       'the same end state as S1 current on this row. This is the round-3 blocker fix; no order is lost because the control order was wrong.',
             'evidence': {'family': 'single', 'candidate': e['candidate'], 'category': e['category'], 'control': wa, 'current': wb,
                          'current_ordinal': 64, 'current_identity': e64['candidate']['identity'],
                          'console_line': '  B-ack-local S0cur NO-FINISH              steps= 7 msgs=0 infer=13 calls=S(cola) D:p01 D:p02 D:p03 +p01 V D:p04'}})

# 4. a06 console key: round-3 control->current diff = round-2 diff + the B-ack-local cola S0cur line.
case = 'r16-single-a06_post_compile'
a5, b5 = stdout(R5, 'control', case), stdout(R5, 'current', case)
a4, b4 = stdout(R4, 'control', case), stdout(R4, 'current', case)
assert a4 == a5, 'control console changed between rounds'
d4, d5 = changed_lines(a4, b4), changed_lines(a5, b5)
extra = sorted(set(d5) - set(d4)); gone = sorted(set(d4) - set(d5))
assert gone == [] and len(extra) == 1 and 'B-ack-local S0cur' in b5[extra[0]] and 'NO-FINISH' in b5[extra[0]] and 'BUY p01x1@300' in a5[extra[0]], (extra, gone)
assert all(b4[i] == b5[i] for i in d4)
assert stderr(R5, 'control', case) == stderr(R5, 'current', case)
r2 = old[(case, -1)]
rows.append({'node': case, 'episode_index': -1, 'verdict': 'intended_r17_fix',
             'reason': f'Console change read against round 2: the control console is unchanged; {len(d4)} lines differed in round 2 and the same '
                       f'{len(d4)} lines are byte-identical in the round-3 current console; exactly one more line differs (line {extra[0] + 1}): '
                       f'control "{a5[extra[0]].strip()}" -> current "{b5[extra[0]].strip()}". That is the t-108fbf1075 (expect BUY p05@260) '
                       'B-ack-local S0cur wrong order removed by the S0 v24 local-scope cheapest guard (see the episode record, ordinal 64). '
                       f'The round-2 verdict ({r2["verdict"]}) and its line classification still apply to the other lines; stderr identical.',
             'evidence': {'family': 'single', 'kind': 'replay_console', 'round2_changed_lines': len(d4), 'round3_changed_lines': len(d5),
                          'new_line': {'line': extra[0] + 1, 'control': a5[extra[0]], 'current': b5[extra[0]]},
                          'round2_verdict': r2['verdict'], 'round2_reason_head': r2['reason'][:300],
                          'digests': c5['replay_console']['cases'][case]}})

# 5-7. Provenance-only console keys: the round-3 current console differs from round 2 only in candidate identity/provenance or temp paths.
PROV = {'r16-multi-reproduce': re.compile(r'^\s*"(bytes|sha256)":'),
        'r16-single-r16_gates2': re.compile(r'^S0prev=v18@'), 'r16-single-r16_quote_control': re.compile(r'^S0prev=v18@')}
for case, rx in PROV.items():
    a5, b5 = stdout(R5, 'control', case), stdout(R5, 'current', case)
    b4 = stdout(R4, 'current', case)
    assert stdout(R4, 'control', case) == a5
    d = changed_lines(b4, b5)
    assert d and all(rx.match(b5[i]) for i in d), [b5[i] for i in d]
    assert stderr(R4, 'current', case) == stderr(R5, 'current', case) or case == 'r16-multi-reproduce'
    r2 = old[(case, -1)]
    assert r2['verdict'] == 'contract_valid_change'
    rows.append({'node': case, 'episode_index': -1, 'verdict': r2['verdict'],
                 'reason': f'Provenance-only change since round 2: the current console differs from round 2 in {len(d)} line(s), all '
                           'candidate identity/provenance (S0 v23@6273f2c8 -> v24@5b9e9c5a header; M1 alternate.py bytes/sha 6104beaa -> fb0009fd) '
                           '(the replay temp output path differs only by the per-run scratch directory name and is normalized); every other line is byte-identical to round 2, the control console is unchanged, and '
                           f'no execution-order episode of this replay changed behaviour. The round-2 verdict ({r2["verdict"]}) is kept: ' + r2['reason'][:600],
                 'evidence': {'kind': 'replay_console', 'round2_to_round3_current_lines': [b5[i] for i in d], 'round2_verdict': r2['verdict'],
                              'digests': c5['replay_console']['cases'][case]}})
with open(OUT, 'w') as f:
    for r in rows:
        f.write(json.dumps(r, sort_keys=True, default=str) + '\n')
print(len(rows), [(r['node'][-40:], r['episode_index'], r['verdict']) for r in rows])
