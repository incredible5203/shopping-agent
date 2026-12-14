"""What the plan reply's "spelt" field held, and which run-together keys it put right.

For finding F6 of the v18 review (f6-root-cause.md). The plan prompt asks for an entry for every listed key with
an evident misspelling and gives two examples, one of which ("closuretype") is a key of the catalogue. This reads
recorded plan calls: the paid runs of the arms that carry the field (run folders CELL-ARM-sSEED, the runner's
calls.jsonl) and the 360 plan calls on the keys of race catalogues made for the phase 2 study (spelt_race.py).

  1. Entries of the field: on the catalogue key the example names; a copy of one of the prompt's two examples with
     no such key listed; on another listed key (listed with what it was changed to).
  2. Keys that run two words together, by how often they were listed and put right. A token counts when it splits
     into two words that are key words of their own in the catalogues read (four letters or more each); tokens
     that are words in their own right (lifestyle, waistband, touchscreen, lightbulb, viewfinder, pillowcase) are
     shown apart, since leaving them is right.

usage: python3 -I -B spelt_entries.py ARM,ARM ROOT [ROOT ...]
"""
import collections
import glob
import gzip
import json
import os
import re
import sys
import tarfile

sys.dont_write_bytecode = True
arms, roots = sys.argv[1].split(','), sys.argv[2:]
HEAD = 'You choose the questions a shopping agent sends to a shopper'
REPLICA = '/work/_tensor/oro/private/oro/notes/qualifying-replica/data/catalogue.jsonl.gz'
PRACTICE = '/work/_tensor/oro/practice-runner/oro-6b1342b/data/local-test/env-pack.tar.gz'
RACE = '/work/_tensor/oro/local-runs/wesley-2026-12-13/s1'
EXAMPLES = {'closuretype': 'closure type', 'lenght': 'length'}
WORDS = {'lifestyle', 'waistband', 'wristband', 'touchscreen', 'lightbulb', 'viewfinder', 'pillowcase'}
fold = lambda k: re.sub(r'[\s_.\-]+', ' ', re.sub('([a-z0-9])([A-Z])', r'\1 \2', str(k))).strip().lower()
vocab = collections.Counter()
with gzip.open(REPLICA, 'rt') as f:
    for line in f:
        entry = json.loads(line)
        for part in ('detail', 'row_from_detail', 'row'):
            for key in ((entry.get(part) or {}).get('facts') or {}):
                vocab.update(fold(key).split())
for line in tarfile.open(PRACTICE).extractfile('world/catalog.jsonl'):
    for key in (json.loads(line).get('facts') or {}):
        vocab.update(fold(key).split())
race_rows = json.load(open(RACE + '/tasks.json'))
for row in race_rows:
    for key in row['keys']:
        vocab.update(fold(key).split())


def joined(token):
    for i in range(4, len(token) - 3):
        if vocab[token[:i]] >= 3 and vocab[token[i:]] >= 3:
            return token[:i] + ' ' + token[i:]
    return None


def together(key):
    return [t for t in fold(key).split() if len(t) >= 9 and joined(t)] or [t for t in fold(key).split() if t == 'variesby']


def read(text):
    try:
        obj = json.loads(text[text.index('{'):text.rindex('}') + 1])
    except ValueError:
        return None
    spelt = obj.get('spelt') if isinstance(obj, dict) else None
    return {str(k).lower(): str(v).lower() for k, v in spelt.items()} if isinstance(spelt, dict) else {}


def plans():
    seen = set()
    for root in roots:
        for run in sorted(glob.glob(root.rstrip('/') + '/*-s[0-9]*')):
            real = os.path.realpath(run)
            if real in seen or not os.path.isdir(run) or not os.path.exists(run + '/calls.jsonl') or os.path.basename(run).rsplit('-', 2)[1] not in arms:
                continue
            seen.add(real)
            for line in open(run + '/calls.jsonl'):
                call = json.loads(line)
                messages = (call.get('request') or {}).get('messages') or []
                prompt = messages[-1].get('content') if messages else ''
                if isinstance(prompt, list):
                    prompt = ' '.join(b.get('text', '') for b in prompt if isinstance(b, dict))
                if isinstance(prompt, str) and prompt.startswith(HEAD) and '"spelt"' in prompt:
                    names = {n.strip().lower() for n in re.findall(r'\n\s+\d+\. ([^\(\n]+?) \(', prompt.split('ATTRIBUTE KEYS SEEN:')[-1])}
                    yield 'replica', names, ((call.get('response') or {}).get('choices') or [{}])[0].get('message', {}).get('content') or ''
    replies = {(r['race'], r['task']): r for r in (json.loads(line) for line in open(RACE + '/replies.jsonl'))}
    for row in race_rows:
        yield 'race keys', {k.lower() for k in row['keys']}, (replies.get((row['race'], row['task'])) or {}).get('text') or ''


count = collections.defaultdict(collections.Counter)
other = collections.defaultdict(collections.Counter)
shown, fixed = collections.Counter(), collections.Counter()
for where, names, text in plans():
    c = count[where]
    c['plan replies'] += 1
    spelt = read(text)
    if spelt is None:
        c['not read'] += 1
        continue
    c['with an entry'] += bool(spelt)
    for key, said in spelt.items():
        c['entries'] += 1
        if key in names and 'closuretype' in key.split():
            c["on the key the example names"] += 1
        elif key not in names and EXAMPLES.get(key) == said:
            c["a copy of one of the prompt's examples, no such key listed"] += 1
        elif key not in names:
            c['on a name that is not listed'] += 1
        elif said == key:
            c['on a listed key, unchanged'] += 1
        else:
            c['on another listed key, changed'] += 1
            other[where][f'{key!r} as {said!r}'] += 1
    for key in names:
        tokens = together(key)
        if tokens:
            kind = 'a word in its own right' if tokens[0] in WORDS else 'the example' if tokens[0] == 'closuretype' else 'another run-together key'
            shown[where, kind, key] += 1
            fixed[where, kind, key] += key in spelt and spelt[key] != key
print('1. entries of the spelt field')
for where in ('replica', 'race keys'):
    c = count[where]
    print(f"   {where}: {c['plan replies']} plan replies ({c['not read']} not read by this script), {c['with an entry']} with an entry, {c['entries']} entries: " + '; '.join(
        f'{k} {c[k]}' for k in ("on the key the example names", "a copy of one of the prompt's examples, no such key listed", 'on another listed key, changed', 'on a listed key, unchanged', 'on a name that is not listed')))
    print('      changed on another listed key: ' + ('; '.join(f'{k} x{v}' for k, v in other[where].most_common()) or 'none'))
print('\n2. keys that run two words together: listed, and put right')
for kind in ('the example', 'another run-together key', 'a word in its own right'):
    rows = sorted((k for k in shown if k[1] == kind), key=lambda k: -shown[k])
    a, b = sum(shown[k] for k in rows), sum(fixed[k] for k in rows)
    print(f'   {kind}: listed {a}, put right {b} ({b / max(a, 1):.0%})')
    for k in rows:
        print(f'      {k[0]:9s} {k[2]!r:36s} listed {shown[k]:4d}, put right {fixed[k]:4d}')
