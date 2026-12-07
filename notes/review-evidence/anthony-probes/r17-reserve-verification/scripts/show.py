import json, sys
for l in open(sys.argv[1]):
    d = json.loads(l)
    keys = sys.argv[2].split(',') if len(sys.argv) > 2 else ['label', 'runtime_steps', 'implementation_id', 'steps_used', 'orders', 'terminal_calls', 'verdict', 'error', 'stops', 'reads_or_pages_inside_reserve', 'of_which_with_verified_candidate', 'min_steps_needed']
    print(' | '.join(f'{k}={d.get(k)}' for k in keys))
    if '-v' in sys.argv:
        print('  trace (step,remaining_before,reserve_before,role,verified):', d.get('trace'))
        for c in d.get('calls', []): print('    ', c)
