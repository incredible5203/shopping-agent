"""Count exact category overlap on product-like observations in local public feedback."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re


ID_KEYS = ('id', 'key', 'catalog_pid', 'catalog_product_id')
TEXT_KEYS = ('heading', 'title', 'name_line', 'item_desc', 'description', 'write_up',
             'offer_sold_by', 'seller', 'dealer')
TEXT_ID = re.compile(r'(?:^|\|)\s*(?:id|pid_ref):\s*p-[0-9a-f]{12}\s*\|')
TEXT_LABEL = re.compile(r'\|\s*(?:kind|category):\s*([^|\n]+)\|')


def categories(value):
    if isinstance(value, dict):
        label = value.get('category') or value.get('area') or value.get('item_section')
        if (isinstance(label, str) and any(isinstance(value.get(k), str) for k in ID_KEYS)
                and any(isinstance(value.get(k), str) for k in TEXT_KEYS)):
            yield 'object', ' '.join(label.casefold().split())
        for part in value.values():
            if isinstance(part, str) and part.startswith(('{', '[')):
                try:
                    part = json.loads(part)
                except ValueError:
                    continue
            if isinstance(part, (dict, list, str)):
                yield from categories(part)
    elif isinstance(value, list):
        for part in value:
            yield from categories(part)
    elif isinstance(value, str) and 'p-' in value and '|' in value and TEXT_ID.search(value):
        label = TEXT_LABEL.search(value)
        if label:
            yield 'text', ' '.join(label.group(1).casefold().split())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', nargs='+', type=Path, help='Race raw directories, oldest first')
    previous = set()
    previous_objects = set()
    for raw in parser.parse_args().raw:
        counts = Counter()
        objects = Counter()
        tasks = defaultdict(Counter)
        episodes = 0
        for path in (raw / 'feedback').glob('*/*.json.gz'):
            with gzip.open(path) as stream:
                data = json.load(stream)
            if data.get('http_status') != 200:
                continue
            episodes += 1
            for step in data['body'].get('interaction') or []:
                for call in step.get('calls') or []:
                    for schema, label in categories(call.get('observation')):
                        counts[label] += 1
                        tasks[data['body']['task_id']][label] += 1
                        if schema == 'object':
                            objects[label] += 1
        if not counts:
            raise ValueError(f'No category observations in {raw}')
        shared = previous & counts.keys()
        main_support = sum(any(n >= max(task.values()) / 5 and label in previous
                               for label, n in task.items()) for task in tasks.values())
        print('objects only', len(objects), sum(objects.values()), 'shared', len(previous_objects & objects.keys()))
        print('tasks covered', len(tasks), 'tasks with a shared main label', main_support)
        print(raw.parent.name, 'episodes', episodes, 'categories', len(counts),
              'observations', sum(counts.values()), 'shared with earlier races', len(shared),
              'observations with shared labels', sum(counts[c] for c in shared))
        previous.update(counts)
        previous_objects.update(objects)


if __name__ == '__main__':
    main()
