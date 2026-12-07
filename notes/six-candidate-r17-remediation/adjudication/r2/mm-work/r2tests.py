import gzip, json
P='/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/'
pats=['test_multi_r2_remediation.py::test_positive_approval_condition_cannot_be_covered_by_opposite_committed_atom[alternate.py]',
'test_multi_r2_remediation.py::test_positive_property_source_cannot_cover_a_negated_decoded_requirement[alternate.py-clarification]',
'test_multi_r2_remediation.py::test_positive_property_source_cannot_cover_a_negated_decoded_requirement[alternate.py-revision]',
'test_six_candidate_r17_mixed_x1_round2.py::test_newer_price_event_never_orders_above_the_cap[']
for run in ('release-tests-3','release-tests-4'):
    for side in ('control','current'):
        for sh in range(4):
            with gzip.open(f'{P}{run}/{side}/shard-{sh}.jsonl.gz','rt') as f:
                for line in f:
                    if not any(p in line for p in pats): continue
                    rec=json.loads(line)
                    if not any(p in rec['node'] for p in pats): continue
                    for e in rec['episodes']:
                        w=e.get('world') or {}
                        print(run, side, rec['node'].split('::')[-1][:95], rec['outcome'], e['candidate'].get('identity'), 'steps', e.get('env_steps'), 'inf', e.get('inference_calls'), 'orders', w.get('orders') or w.get('purchases'), 'fin', e.get('finished'), 'declines', w.get('declines'))
