import gzip, json
P='/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-tests-4/'
for side in ('control','current'):
    d=json.load(gzip.open(P+side+'/r17-assessment-mixed-p12.json.gz'))['cases'][0]['episodes']
    for i in (14,17,19,24,26):
        e=d[i]
        print(side, i, e['candidate']['identity'], 'steps', e['env_steps'], 'inf', e['inference_calls'], e['inference_counts'], 'fin', e['finished'], 'world', json.dumps(e['world'])[:400])
        print('     seq', [(c[0], c[1].get('chosen_item_id') or c[1].get('note_text','')[:40]) for c in e['env_sequence']])
        print('     terminal', e['terminal_calls'])
