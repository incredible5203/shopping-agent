import json, gzip, os, glob, re
RUN = '/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-tests-3'
pat = re.compile(r'test_six_candidate_r17_single_acceptance.py::(test_a_budget_never_orders_above_the_source_cap_or_on_an_unproved_unit|test_a_omitted_terms_repaired_from_the_exact_source_still_complete|test_a_faithful_cap_that_excludes_every_option_declines_truthfully|test_a_faithful_budget_with_a_declared_unit_completes|test_b_actual_steps_respect_the_stricter_of_source_and_runtime_limits)\[')
for side in ('control','current'):
    for p in sorted(glob.glob(f'{RUN}/{side}/shard-*.jsonl*')):
        op = gzip.open if p.endswith('.gz') else open
        for line in op(p,'rt'):
            r = json.loads(line)
            if r.get('kind')!='node' or not pat.search(r['node']): continue
            n = r['node'].split('::',1)[1]
            if 'absent' in n or 'declared' in n or 'test_b' in n and ('-38-4-' in n or '38-38' in n or '4-4' in n) or 'omitted_terms' in n or 'faithful_cap' in n:
                eps = r['episodes']
                s = [(e['env_steps'], [(o['lines'][0]['id'],o['charged']) for o in (e.get('world') or {}).get('orders',[])], len((e.get('world') or {}).get('declines',[]))) for e in eps]
                print(side, r['outcome'], n, s)
