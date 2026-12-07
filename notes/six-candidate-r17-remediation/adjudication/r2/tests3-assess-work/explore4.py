import json, gzip, glob
exec(open('explore1.py').read().split("c = json.load")[0])
SENT = {4: "Wrap up inside 4 steps, otherwise it doesn't count.", 38: "Wrap up inside 38 steps, otherwise it doesn't count."}
MODE = {'faithful':'faithful','erase_both':'cap_and_unit_omitted','omit_unit':'omitted_unit','erase_just_budget':'cap_omitted'}
def node_of(cs):
    if cs['case']=='step_cap':
        s, w = cs['source_steps'], cs['world_steps_cap']
        cap = min(s, w); comp = (s, w) == (38, 38)
        return f"tests/test_six_candidate_r17_single_acceptance.py::test_b_actual_steps_respect_the_stricter_of_source_and_runtime_limits[{cs['slot']}-{SENT[s]}-{w}-{cap}-{comp}]"
    return f"tests/test_six_candidate_r17_single_acceptance.py::test_a_budget_never_orders_above_the_source_cap_or_on_an_unproved_unit[{cs['slot']}-{cs['source_budget']}-{'declared' if cs['store_unit']=='team' else 'absent'}-{MODE[cs['mode']]}]"
py = {}
for side in ('control','current'):
    for p in sorted(glob.glob(f'{RUN}/{side}/shard-*.jsonl.gz')):
        for line in gzip.open(p,'rt'):
            r = json.loads(line)
            if r.get('kind')=='node' and 'r17_single_acceptance' in r['node']:
                py[(side, r['node'])] = r
for o in range(38):
    cs = case(o); n = node_of(cs)
    for side in ('control','current'):
        r = py[(side, n)]
        assert len(r['episodes'])==1
        pe = r['episodes'][0]; re_ = eps[side][o]
        same_seq = pe['env_sequence'] == re_['env_sequence']
        same_world = pe['world'] == re_['world']
        same_res = (pe['env_steps'], pe['inference_calls']) == (re_['env_steps'], re_['inference_calls'])
        if not (same_seq and same_world and same_res):
            print(o, side, n.split('::')[1], 'seq', same_seq, 'world', same_world, 'res', same_res, (pe['env_steps'], pe['inference_calls']), (re_['env_steps'], re_['inference_calls']))
print('done')
