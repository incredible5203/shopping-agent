"""A paid run in which the keys of a task's held-back properties are misspelt in every record the agent is shown.

A constructed condition for one question (phase-2 verification): when a listing key is misspelt and the shopper
knows the property by its proper name, does the agent's question still reach the shopper? The wrapper renames, in
every full record, the fact keys that name a held-back need of the task: a name of two or more words loses the
space before its last word ("pack type" becomes "packtype", as "closuretype" in race catalogues), a one-word name
has two neighbouring letters swapped ("neckline" becomes "neckilne", as "hight" and "modle" there). Nothing else
changes: the shopper, the verdicts, the other keys and every value are the replica's own.

Then it runs run_logged.py unchanged (same arguments, same records).

usage: python3 -I -B run_typos.py <the arguments of run_logged.py>
"""
import re
import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path('/work/_tensor/oro/private/oro')
sys.path.insert(0, str(ROOT / 'tests'))
import r20_replica_world as RW  # noqa: E402

STORE = RW.Store.get()


def words_of(key):
    return re.findall(r'[a-z0-9]+', re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', str(key)).lower())


def misspelt(key):
    parts = re.split(r'([\s_\-]+)', str(key))
    if len(parts) >= 3:
        return ''.join(parts[:-2]) + parts[-1]
    word = parts[0]
    at = next((i for i in range(len(word) // 2, len(word) - 1) if word[i].lower() != word[i + 1].lower()), None)
    if at is None or len(word) < 5:
        return word
    return word[:at] + word[at + 1] + word[at] + word[at + 2:]


def renamed(record, fields):
    if not isinstance(record, dict) or not isinstance(record.get('facts'), dict) or not fields:
        return record
    facts = {}
    for key, value in record['facts'].items():
        new = misspelt(key) if words_of(key) in fields else key
        facts.setdefault(new, value)
    return {**record, 'facts': facts}


_detail = RW.ReplicaWorld._detail_product


def detail(self, args):
    needs = STORE.tasks.get(self.task_id, {}).get('hidden_needs') or []
    return renamed(_detail(self, args), [words_of(need['field']) for need in needs])


RW.ReplicaWorld._detail_product = detail

if __name__ == '__main__':
    runpy.run_path(str(Path(__file__).with_name('run_logged.py')), run_name='__main__')
