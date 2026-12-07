"""Run M0/M1 (current e8bb2e5b and previous 497a90f0) on the TEAM's live-world harness (tests/r16_live_worlds.py)
with the team's own honest responder (tests/test_six_candidate_r16_multi_live_acceptance.py), over all 30 goals.
Regimes: search in {complete (team-invented exhaustive), plain (live-like 'token for further results')},
unit in {description, none}, terminal in {direct, wesley(trolley), kevin(trolley)}, complete:false.
Usage: teamlive.py <regime> [engines...]; prints one row per episode + summary. Read-only imports; writes nothing."""
import sys, os, json, collections, copy, re
sys.dont_write_bytecode = True
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
ROOT = '/work/_tensor/oro/private/oro'
sys.path.insert(0, ROOT + '/tests')
import r16_live_worlds as L
import test_six_candidate_r16_multi_live_acceptance as T
PREV = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-multi/prev'
PATHS = {'M0cur': ROOT + '/implementations/multi_optimizer/agent.py', 'M1cur': ROOT + '/implementations/multi_optimizer/alternate.py',
         'M0prev': PREV + '/agent_v19.py', 'M1prev': PREV + '/alternate_v17.py'}
REGIMES = {  # name: (search, unit, terminal, wording, complete)
    'a_unit_complete_direct': ('complete', 'description', 'direct', 'trolley', True),
    'a_unit_plain_direct': ('plain', 'description', 'direct', 'trolley', True),
    'b_nounit_complete_direct': ('complete', 'none', 'direct', 'trolley', True),
    'b_nounit_plain_direct': ('plain', 'none', 'direct', 'trolley', True),
    'c_trolley_wesley_complete': ('complete', 'description', 'wesley', 'trolley', True),
    'c_trolley_kevin_complete': ('complete', 'description', 'kevin', 'trolley', True),
    'c_trolley_wesley_plain': ('plain', 'description', 'wesley', 'trolley', True),
    'c_cart_wesley_complete': ('complete', 'description', 'wesley', 'cart', True),
    'f_false_complete_direct': ('complete', 'description', 'direct', 'trolley', False),
}
regime = sys.argv[1]
names = sys.argv[2:] or ['M0cur', 'M1cur', 'M0prev', 'M1prev']
search, unit, terminal, wording, complete = REGIMES[regime]
tally = collections.Counter(); steps = collections.defaultdict(list); infer = collections.defaultdict(list); stagec = collections.Counter()
def contract_fn(w, e):
    c = T.honest_contract(w, e)
    if not complete:
        c['complete'] = False; c['unresolved'] = ['a narrative sentence is not mapped to any tool']
    return c
for task in T.TASKS:
    for name in names:
        eng = 'M0' if name.startswith('M0') else 'M1'
        w = L.LiveWorld(task, search=search, unit=unit, terminal=terminal, wording=wording)
        resp = T.Responder(w, eng, contract=contract_fn)
        r = L.run_engine(L.load_engine(eng, path=PATHS[name]), w, resp, watchdog=90)
        v = r.verdict
        last = [e for e in r.events if e.get('event') in ('blocked', 'episode')]
        stage = last[-1].get('stage') if last else None
        reason = (last[-1].get('reason') or last[-1].get('outcome') or last[-1].get('reason_code')) if last else None
        nin = len(r.proxy.requests); ncomp = sum(1 for p in resp.purposes if p == 'compile')
        cheap = L.GOAL_SPECS[task].get('cheapest', False)
        pages = sum(1 for c in w.calls if c['name'] == 'find_goods' and c['args'].get('token_token'))
        tally[(name, v.category)] += 1
        tally[(name, 'compile_ok' if w.calls else 'compile_fail')] += 1
        if v.correct:
            steps[name].append(len(w.calls)); tally[(name, 'correct_cheapest' if cheap else 'correct_noncheapest')] += 1
        infer[name].append(nin)
        if not v.correct: stagec[(name, str(stage), str(reason)[:70])] += 1
        print(f"[{name}] {task} cheap={int(cheap)} | {v.category:24s} env={len(w.calls):2d} pages2+={pages} infer={nin} compiles={ncomp} msgs={len(w.messages)} stage={stage} reason={str(reason)[:90]!r} err={r.error} hung={r.hung}", flush=True)
        if not w.calls and resp.purposes.count('compile') >= 1:
            reps = []
            for p in r.proxy.requests:
                try:
                    cc = json.loads(p['messages'][-1]['content'])
                    if isinstance(cc, dict) and cc.get('repair'): reps.append(str(cc['repair'])[:220])
                except Exception: pass
            if reps: print('      repair:', reps[:2], flush=True)
for name in names:
    s = steps[name]; i = infer[name]
    print(f"SUMMARY {regime} {name}: " + ', '.join(f"{k[1]}={v}" for k, v in sorted(tally.items()) if k[0] == name) +
          f" | steps(correct) mean={sum(s)/len(s) if s else 0:.1f} min={min(s) if s else '-'} max={max(s) if s else '-'} | infer/ep mean={sum(i)/len(i):.2f} max={max(i)} | $/ep@0.0008={0.0008*sum(i)/len(i):.4f}")
for k, v in sorted(stagec.items()):
    print('STOPS', regime, k, v)
