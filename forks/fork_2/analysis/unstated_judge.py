"""How the qualifying judge treats an ordered listing that leaves a required property unstated.

For every single-line order in the R20 replica's labelled qualifying orders, each of the task's required fields
(`field_spellings`) is looked up in the ordered listing's exact detail record. Where the listing leaves it unstated, the
share of the listing's aisle that states it is computed from the catalogue, and the verdict is counted by that share.
This decides the threshold at which a silent listing is ruled out.
Usage: python3 -I unstated_judge.py TASKS_JSON_GZ CATALOGUE_JSONL_GZ
"""
import collections
import gzip
import json
import sys


def states(record, field, spelled):
    facts = record.get('facts') or {}
    norm = {k.replace('_', ' ').lower() for k in facts if str(facts[k]).strip() not in ('', 'None')}
    return field.replace('_', ' ').lower() in norm or str(spelled).replace('_', ' ').lower() in norm


def main():
    tasks = json.load(gzip.open(sys.argv[1]))
    records = {}
    for line in gzip.open(sys.argv[2]):
        entry = json.loads(line)
        if entry.get('detail'):
            records[entry['detail']['id']] = entry['detail']
    aisles = collections.defaultdict(list)
    for record in records.values():
        aisles[record.get('aisle_name')].append(record)
    verdicts = collections.Counter()
    silent = []
    for task, data in tasks.items():
        for key, label in (data['labels'].get('orders') or {}).items():
            lines = json.loads(key)
            if len(lines) != 1 or lines[0][0] not in records:
                continue
            record = records[lines[0][0]]
            for field, spelled in (data.get('field_spellings') or {}).items():
                if states(record, field, spelled):
                    verdicts[(label['category'], 'stated')] += 1
                    continue
                verdicts[(label['category'], 'unstated')] += 1
                shelf = aisles[record.get('aisle_name')]
                silent.append((label['category'] == 'correct', sum(states(o, field, spelled) for o in shelf) / len(shelf), task))
    print(json.dumps({'orders_by_verdict_and_field': {f'{a} / {b}': n for (a, b), n in sorted(verdicts.items())}}, indent=1))
    for threshold in (0.02, 0.05, 0.1, 0.2, 0.3, 0.5):
        out = [s for s in silent if s[1] >= threshold]
        kept = [s for s in silent if s[1] < threshold]
        print(f'ruled out when at least {threshold:.2f} of the aisle states it: ruled out {len(out)} (correct among them {sum(s[0] for s in out)}), '
              f'allowed {len(kept)} (correct among them {sum(s[0] for s in kept)}, tasks {len({s[2] for s in kept})})')


if __name__ == '__main__':
    main()
