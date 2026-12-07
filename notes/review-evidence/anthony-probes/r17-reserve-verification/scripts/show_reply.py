import json, sys
for l in open(sys.argv[1]):
    d = json.loads(l)
    print(d['label'], d['engine_file'], d['implementation_id'], d['case'], '| steps', d['steps_used'], 'left', d['steps_left'], 'msgs', d['messages_sent'], '| buys', d['purchases'], '| terminal', d['terminal_call'], 'last', d['last_world_call'], '| interpret', d['interpret_requests'], d['interpret_kinds'], '| esc', d['error_escaped'])
    print('    final', d['final_events'])
    print('    reply-role attempts (model, failures so far, steps so far):', [(r['model'].split('/')[-1], r['failed_so_far'], r['steps_so_far']) for r in d['reply_role_log']])
