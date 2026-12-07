import json
exec(open('explore1.py').read().split("c = json.load")[0])
def seq(x): return [(s[0], s[1].get('chosen_item_id') or s[1].get('free_search_for') or s[1].get('message','')[:60] or json.dumps(s[1])[:60]) for s in x['env_sequence']]
for o in (5, 7, 11, 12, 13, 26, 27, 30, 31, 33, 35):
    print('==', o, case(o))
    for side in ('control','current'):
        x = eps[side][o]
        print('  ', side, seq(x))
        w = x['world']
        if w['messages'] or w['replies'] or w['declines']:
            print('     msgs', json.dumps(w['messages'])[:600]); print('     replies', json.dumps(w['replies'])[:400]); print('     declines', w['declines'])
        if x['dialogue']: print('     dialogue', json.dumps(x['dialogue'])[:400])
        if x['exceptions'] or x['trace_errors']: print('    EXC', x['exceptions'], x['trace_errors'])
