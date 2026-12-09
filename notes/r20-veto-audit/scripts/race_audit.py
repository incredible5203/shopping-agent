"""Race evidence from released race episodes (races 33, 42, 47, 48; race.json.gz): goal texts are not released, so
only checks that need no goal text are evaluable here.
- quantity: an order on the same listings as an accepted order on the same task, but with other quantities;
- extra or missing line: an order that adds a line to, or drops a line from, an accepted order on the same task;
- process duty: an order whose exact basket was accepted in another episode of the same task but was labelled
  process_requirement_missed here (the listing was right; a duty was not done);
- declines: per task, whether any decline was correct, and decline outcomes overall."""
import gzip
import json
from collections import Counter, defaultdict

DATA = '/work/_tensor/oro/private/oro/notes/qualifying-replica/data/race.json.gz'
OUT = '/tmp/claude-1001/s/730787918976/scratchpad/veto-audit/race-audit.json'


def main():
    race = json.load(gzip.open(DATA, 'rt'))
    episodes = race['episodes']
    by_task = defaultdict(list)
    for e in episodes:
        by_task[(e['race_id'], e['task_id'])].append(e)
    out = Counter()
    per_race = defaultdict(Counter)
    for (race_id, task), rows in by_task.items():
        accepted = {e['order_key'] for e in rows if e['passed'] and e.get('order_key') and e['termination_code'] == 'placed_order'}
        accepted_lines = [dict((pid, q) for pid, q in json.loads(k)) for k in accepted]
        decline_ok = any(e['passed'] and e['termination_code'] == 'declined' for e in rows)
        for e in rows:
            cat = 'correct' if e['passed'] else (e.get('failure_category') or 'unknown')
            per_race[race_id]['finish:' + e['termination_code'] + ':' + cat] += 1
            if e['termination_code'] != 'placed_order' or not e.get('order_key'):
                continue
            lines = dict((pid, q) for pid, q in json.loads(e['order_key']))
            for acc in accepted_lines:
                if lines == acc:
                    if not e['passed']:
                        out['same_basket_as_accepted_but_failed:' + cat] += 1
                    else:
                        out['same_basket_as_accepted_passed'] += 1
                    break
                if set(lines) == set(acc) and lines != acc:
                    out['same_listings_other_quantities:' + cat] += 1
                    break
                if set(lines) > set(acc) and all(lines[p] == acc[p] for p in acc):
                    out['accepted_plus_extra_line:' + cat] += 1
                    break
                if set(lines) < set(acc) and all(lines[p] == acc[p] for p in lines):
                    out['accepted_minus_a_line:' + cat] += 1
                    break
        if decline_ok:
            out['tasks_with_a_correct_decline'] += 1
        out['tasks'] += 1
    result = {'comparisons': dict(out), 'per_race': {k: dict(v) for k, v in per_race.items()},
              'races': [{k: r.get(k) for k in ('race_number', 'race_id', 'episodes', 'failure_categories')} for r in race['races']]}
    json.dump(result, open(OUT, 'w'), indent=1)
    for k, v in sorted(out.items()):
        print(v, k)
    for r in result['races']:
        print(r)


if __name__ == '__main__':
    main()
