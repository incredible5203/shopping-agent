"""Part 1A: replay v8 and v11 grounding on REAL LLM readings of race replies (fork's paid race_hear probes).
The probes ran the agent's own hear() (HEAR prompt identical in sasu/v0/v2/v8/v11) with a pre-v4 build, i.e. without
grounding, so their 'needs' are the sasu-path reading. We apply v8.grounded_needs and v11.grounded_needs (hear path,
sizes = number of asked properties) and v11's gate path (by_value=True) to the same readings."""
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v11mech')
import json, collections, agents
A = '/work/_tensor/oro/private/oro/forks/fork_2/analysis/'
m8, m11 = agents.load('v8'), agents.load('v11')
def run(path, label):
    rows = [json.loads(l) for l in open(A + path)]
    tally = collections.Counter(); diffs = []
    for r in rows:
        sent = [(1, r['question'], r['answer'])]
        heard = {'needs': [{'item': 1, 'need': n, 'points': False} for n in r['needs']]}
        if not r['needs']:
            tally['no need read'] += 1
            continue
        out = {}
        for name, m, kw in (('v8', m8, {}), ('v11', m11, {'sizes': [len(r['props'])]}), ('v11_gate', m11, {'by_value': True})):
            ep = agents.episode(m, [(r['item'], '', 1, [])])
            ep.trace = []
            got = ep.grounded_needs(sent, json.loads(json.dumps(heard)), **kw)
            kept = [e['need'] for e in got.get('needs') or []]
            out[name] = kept
        for name in ('v8', 'v11', 'v11_gate'):
            tally[(name, 'kept' if len(out[name]) == len(r['needs']) else 'dropped')] += 1
        if any(len(out[n]) != len(r['needs']) for n in out):
            diffs.append((r['answer'][:150], r['question'][:90], r['needs'], out))
    print(f'== {label}: {len(rows)} readings', dict(tally))
    for d in diffs: print('   ', d)
run('race_hear_probe.jsonl', 'firm replies (race 49+50)')
run('race_hear_plain_probe.jsonl', 'plain replies (no-preference/confused/pacing)')
