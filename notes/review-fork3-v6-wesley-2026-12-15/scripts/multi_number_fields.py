"""How often race listings state a numeric property as several options in one field ("36, 37, 38", "1TB / 2TB", "EU
36-41"): the field shape on which fork_3 v6's final purchase check (C0) reads only the first number
(`_v16_limit_state`), so an equality requirement for a listed option is judged broken.

Per race, over every distinct listing whose detail the harvested bodies show (an answer object with a listing id and a
dict of facts, or a flat record), for fields whose name speaks of size, capacity, storage, memory, power, voltage,
wattage, length, width, height, weight, volume, pack, count, pieces or quantity: listings with such a field, and of them
the listings where some such field holds two or more numbers.

usage: python3 -I -B multi_number_fields.py RACE=RAW_DIR[,RAW_DIR] ...
"""
import collections
import glob
import gzip
import json
import os
import re
import sys

PID = re.compile(r'p-[0-9a-f]{12}')
NUMERIC_PROP = re.compile(r'size|capacity|storage|memory|ram|power|volt|watt|length|width|height|weight|volume|pack|count|pieces|quantity', re.I)
NUMBER = re.compile(r'\d+(?:\.\d+)?')
SKIP = re.compile(r'price|cost|amount|stock|rating|review|id$|code|sku|model|year|date|ship', re.I)


def records(node):
    """dicts that hold a listing id and a facts dict (or are flat records with a listing id)."""
    if isinstance(node, dict):
        pid = next((v for v in node.values() if isinstance(v, str) and PID.fullmatch(v)), None)
        if pid:
            facts = next((v for k, v in node.items() if isinstance(v, dict) and re.search('fact|attribute|spec|detail|propert', str(k), re.I)), None)
            yield pid, (facts if facts is not None else node)
        for v in node.values():
            yield from records(v)
    elif isinstance(node, list):
        for v in node:
            yield from records(v)


print('race: listings with a numeric-property field; of them with two or more numbers in one such field; examples')
for spec in sys.argv[1:]:
    race, dirs = spec.split('=', 1)
    seen, multi, examples = set(), set(), collections.Counter()
    for raw in dirs.split(','):
        for path in glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz')):
            body = json.load(gzip.open(path))['body']
            for s in body.get('interaction') or []:
                for c in s.get('calls') or []:
                    for pid, facts in records(c.get('observation')):
                        fields = {k: v for k, v in facts.items() if isinstance(v, str) and NUMERIC_PROP.search(str(k)) and not SKIP.search(str(k)) and NUMBER.search(v)}
                        if not fields:
                            continue
                        seen.add(pid)
                        many = {k: v for k, v in fields.items() if len(NUMBER.findall(v)) >= 2}
                        if many:
                            multi.add(pid)
                            for k, v in list(many.items())[:1]:
                                examples[f'{k}: {v[:40]}'] += 1
    share = len(multi) / len(seen) if seen else 0
    print(f'   race {race}: {len(seen)} listings; {len(multi)} ({share:.0%}) with several numbers in one field')
    for text, n in examples.most_common(8):
        print(f'      {n:4d}  {text}')
