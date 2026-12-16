"""Recheck 44 v22 stops. Keep earlier v23 request changes separate from confirmed payment changes."""
import contextlib
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys


here = Path(__file__).resolve().parent
probe = runpy.run_path(str(here.parent / 'v22-plan/followup-replay-Codex.py'))
if len(sys.argv) != 6:
    raise SystemExit('Pass P2, checkout, both paid source files and the v23 source')
pin = '3eb3572b7d6ec76730a0ffa916c86b396a4196a082ca17a59668622ec105dda9'
manifest = here / 'replay-Codex.jsonl'
rows = list(map(json.loads, manifest.read_text().splitlines()))
assert rows[0]['candidate_sha256'] == pin
current = {(r['run'], r['task']): r['scaled'] for r in rows if 'run' in r}


def compare(helper, timing, row, ep, calls, disk, native, events):
    observed = current[row['run'], row['task']]
    if observed['request'] == row['request']:
        return original_check(helper, timing, row, ep, calls, disk, native, events)
    probe['offline'].configure_world(helper, disk)
    original, actions = probe['replay'](helper, native, calls, ep)
    assert original.get('same') and actions == disk['calls']
    result, current_actions = probe['replay'](helper, 'working', calls, ep)
    cut = result['first_change']
    assert result['matched_calls'] + 1 == cut == observed['request'] < row['request']
    assert len(current_actions) == observed['steps']
    return dict(cause='earlier_request', run=row['run'], task=row['task'], request=cut,
                previous_request=row['request'], fields=result['changed_fields'],
                first_action_difference=observed.get('at'))


scope = probe['main'].__globals__
scope['WORKING'] = pin
original_check = probe['check_episode']
scope['check_episode'] = compare
with contextlib.redirect_stdout(io.StringIO()) as stream:
    probe['main']()
report = json.loads(stream.getvalue())
report['standard_clock'] = 'The original stop criteria apply only to rows with the same first changed request.'
report['v23_manifest_sha256'] = sha256(manifest.read_bytes()).hexdigest()
print(json.dumps(report, indent=2))
