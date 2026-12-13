"""Store notes that state money with "US" ("868 cents, US"), and whether the run then searched for "US" as if it were
a product property, and how such runs ended.

A note is any string of 25 characters or more in a tool observation (outside listing facts, descriptions, headings and
search rows) that names money and "US"/"USD"/"American". A later search call whose arguments contain "US", "USA" or
"United States" counts as a "US" search.

Usage: python3 -I us_money_note.py RAW_DIR [RAW_DIR ...]
"""
import collections
import glob
import gzip
import json
import os
import re
import sys

US = re.compile(r'\b(US|U\.S\.|USD|American)\b')
MONEY = re.compile(r'cent|dollar|\$|budget|spend|bank|wallet|purse|money', re.I)
SKIP = ('facts', 'description', 'heading', 'search_rows')


def notes(obs, out):
    if isinstance(obs, dict):
        for k, v in obs.items():
            if k not in SKIP:
                notes(v, out)
    elif isinstance(obs, list):
        for v in obs:
            notes(v, out)
    elif isinstance(obs, str) and len(obs) > 25 and MONEY.search(obs) and US.search(obs):
        out.append(obs)


def main():
    for raw in sys.argv[1:]:
        selection = json.load(open(raw + '/race-selection.json'))['agents']
        stats = collections.defaultdict(collections.Counter)
        tasks = collections.Counter()
        for agent in selection:
            doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
            for group in (doc.get('body') or {}).get('generated_results') or []:
                for item in (group.get('items') or {}).get('items') or []:
                    paths = glob.glob(f"{raw}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz")
                    if not paths:
                        continue
                    body = json.load(gzip.open(paths[0]))['body']
                    seen_at, searched = None, False
                    for i, step in enumerate(body.get('interaction') or []):
                        for call in step.get('calls') or []:
                            found = []
                            notes(call.get('observation'), found)
                            if found and seen_at is None:
                                seen_at = i
                            if seen_at is not None and i > seen_at:
                                query = ' '.join(str(v) for v in (call.get('args') or {}).values() if isinstance(v, str))
                                if re.search(r'\bUS\b|United States|\bUSA\b', query) and re.search(r'search|hunt|query|find|look|shelf', str(call.get('tool_name')), re.I):
                                    searched = True
                    if seen_at is not None:
                        c = stats[agent['agent_name']]
                        c['runs with such a note'] += 1
                        if searched:
                            c['then searched "US"'] += 1
                            c['of those, declined'] += body.get('termination_code') == 'declined'
                            tasks[body['task_id']] += 1
        print('==', os.path.basename(os.path.dirname(raw.rstrip('/'))))
        for name, c in stats.items():
            print(f'   {name[:20]:20s} ' + ', '.join(f'{k} {c[k]}' for k in ('runs with such a note', 'then searched "US"', 'of those, declined')))
        print('   tasks with a "US" search after such a note:', dict(tasks))


if __name__ == '__main__':
    main()
