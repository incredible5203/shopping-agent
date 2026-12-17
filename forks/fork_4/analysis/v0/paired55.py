"""Pair only already public records from race 55. No agent code runs."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from races import HERO, PUBLIC, RUNS, compare, raw_runs, total, verdict

V5 = '06b21289-8008-77b2-8000-49da91954453'
RACE = '743d92b6-7b21-471a-83db-e42f9459ab1e'


def get(root, version):
    record = dict(agent_version_id=version, race_id=RACE)
    runs = raw_runs(root, record, [])
    assert len(runs) == 180
    return runs


def count_tasks(rows):
    passes = Counter()
    for (task, _), row in rows.items():
        passes[task] += int(row['passed'])
    assert len(passes) == 90
    return passes


if __name__ == '__main__':
    assert __debug__
    hero = get(PUBLIC[55], HERO)
    other = get(Path(sys.argv[1]) if len(sys.argv) > 1 else RUNS/'anthony-2026-12-16/race55/raw', V5)
    a, b = count_tasks(hero), count_tasks(other)
    assert a.keys() == b.keys()
    common = hero.keys() & other.keys()
    assert all(hero[k]['world'] == other[k]['world'] for k in common)
    transitions = Counter(f"{verdict(other[k])} -> {verdict(hero[k])}" for k in common)
    output = dict(race=RACE, hero=HERO, fork_3_v5=V5, all_hero=total(list(hero.values())),
                  all_fork_3_v5=total(list(other.values())), paired=compare(hero, other),
                  same_task_and_validator_v5_to_hero=transitions,
                  hero_minus_v5_pass_count_per_task=Counter(str(a[t] - b[t]) for t in a))
    print(json.dumps(output, indent=2, sort_keys=True))
