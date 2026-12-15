"""One table of the replay instrument's checks across races: v21 I13.

v20-prep/roles_check.py tested whether roles were available, and passed race 53's damaged inputs. This reads what
the repaired pipeline itself recorded for each race (roles<RACE>.json from roles_v21.py, coverage<RACE>.json from
pipeline_v21.py) and checks the scored state:
  - per world: its status (validated, whole, table; or failed, unchecked: not scored) and the share of cart views its
    reading meets;
  - checkout keys added; placed runs whose accepted checkout is found; placed runs ending on an unknown reply;
  - the search file's size and the tasks with searches read, per world; search-inferred needs;
  - needs: tasks located, unlocated, with no pass.
It fails if a world is not scored, a placed run is not found, a last checkout is unknown, a world has no search read,
or a task is unlocated.

usage: python3 -I -B instrument_check.py WORK_ROOT RACE [RACE ...]     (WORK_ROOT holds v21-replay<RACE>/)
"""
import json
import os
import sys

sys.dont_write_bytecode = True
root = sys.argv[1]
bad = []
for race in [int(r) for r in sys.argv[2:]]:
    work = os.path.join(root, f'v21-replay{race}')
    roles = json.load(open(os.path.join(work, f'roles{race}.json')))
    cov = json.load(open(os.path.join(work, f'coverage{race}.json')))
    print(f"race {race}: checkout keys added {roles['success_added'] or 'none'}; placed runs found {cov['placed_found']} of {cov['placed']}; "
          f"unknown last checkouts {cov['unknown_last_checkout']}; search file {cov['search_file_bytes']} bytes; "
          f"search-inferred needs {cov['search_inferred_needs']}; needs by status {cov['needs_status']}")
    for w, r in sorted(roles['worlds'].items()):
        searched = cov['worlds'].get(w, {}).get('tasks_with_searches', 0)
        print(f"   world {w}: {r['status']}; view {r['view']} ({r.get('view_count')}), edit {r['edit']}; views met {r['share']} of {r['views']}; tasks with searches {searched}")
        if r['status'] not in ('validated', 'whole', 'table'):
            bad.append(f'race {race} world {w} not scored')
        if not searched:
            bad.append(f'race {race} world {w} has no search read')
    changed = {k: v for k, v in roles['relabel'].items()}
    if changed:
        print(f'   roles set by the check: {changed}')
    if cov['placed_found'] != cov['placed']:
        bad.append(f'race {race} placed runs not found')
    if cov['unknown_last_checkout']:
        bad.append(f'race {race} unknown last checkouts')
    if cov['needs_status'].get('unlocated'):
        bad.append(f'race {race} unlocated tasks')
print('result:', 'PASS' if not bad else 'FAIL: ' + '; '.join(bad))
sys.exit(0 if not bad else 1)
