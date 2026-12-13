"""Trace context at the two run66 divergences: v13 (native) and v14 (cross) traces around the first difference."""
import copy, json, sys
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/ev/scripts')
import reverse_cross as rc
rows, outcomes = rc.load_run(66)
for number in (19, 29):
    exp = outcomes[number - 1]
    own, _ = rc.run(13, copy.deepcopy(rows[exp['task']]), exp)
    cross, _ = rc.run(14, copy.deepcopy(rows[exp['task']]), exp)
    d = rc.first_diff(own['trace'], cross['trace'])
    i = d[0]
    print(number, exp['task'], 'v13 same as recorded:', own.get('same'), '| v14 stopped at model call', cross.get('first_change'))
    print('   equal prefix length', i, '| v13 trace', json.dumps(own['trace'][i - 2:i + 3]))
    print('   v14 trace', json.dumps(cross['trace'][i - 2:i + 3]))
