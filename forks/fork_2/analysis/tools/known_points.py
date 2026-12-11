"""Task material for requests whose held-back properties ("points") are known (agent_v2 plan, Phase 1).

Two sources:
- the ORO practice world (opened under AGENTS.md D44; kept outside the repository): each task's request text, its
  subject list of points and decoys, the shopper's reply sentences, and the listings that meet the stated
  requirements;
- the qualifying replica (notes/qualifying-replica/data): each task's request text, its hidden needs with their
  aliases and reveal sentences, and the listings of the accepted order's aisle.

Nothing here runs world code. The material feeds planner_probe.py and checks/race_shopper.py.
"""
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
REPLICA = ROOT / 'notes' / 'qualifying-replica' / 'data'
PRACTICE_POINT_TASKS = ['t-31121a0ab9', 't-559c052a99', 't-5ae33c1dde', 't-70ef000b3f', 't-82a9890683', 't-a6d85e34f3']
QUALIFYING_POINT_TASKS = ['t-0040fbe66b', 't-108fbf1075', 't-20fcb00ff0', 't-3254025544', 't-4c419a2ae3', 't-6fd2a792df',
                          't-e622afe641']


def _row(record, rid):
    return {'id': rid, 'name': record.get('title') or record.get('name'), 'aisle_name': record.get('category') or record.get('aisle_name'),
            'price': record.get('price'), 'stock_ok': record.get('in_stock') if 'in_stock' in record else record.get('stock_ok')}


class Material:
    def __init__(self, pack=None):
        self.pack = Path(pack) if pack else None
        self._practice_catalog = None
        self._replica_catalog = None
        self._replica_tasks = None

    def practice_catalog(self):
        if self._practice_catalog is None:
            self._practice_catalog = {json.loads(line)['id']: json.loads(line) for line in open(self.pack / 'world' / 'catalog.jsonl')}
        return self._practice_catalog

    def replica_catalog(self):
        if self._replica_catalog is None:
            self._replica_catalog = {}
            for line in gzip.open(REPLICA / 'catalogue.jsonl.gz'):
                entry = json.loads(line)
                detail = entry.get('detail')
                if detail and detail.get('id'):
                    self._replica_catalog[detail['id']] = detail
        return self._replica_catalog

    def replica_tasks(self):
        if self._replica_tasks is None:
            self._replica_tasks = json.load(gzip.open(REPLICA / 'tasks.json.gz'))
        return self._replica_tasks

    def tools(self):
        return [{'type': 'function', 'function': tool} for tool in json.load(open(self.pack / 'world' / 'tools.json'))['tools']]

    def task(self, task_id, listings=8):
        if task_id in PRACTICE_POINT_TASKS:
            return self._practice(task_id, listings)
        return self._qualifying(task_id, listings)

    def _practice(self, task_id, listings):
        task = json.load(open(self.pack / 'tasks' / f'{task_id}.json'))
        params = task['params']['bezifa']
        answer = json.load(open(self.pack / 'answers' / f'{task_id}.json'))['answer']['dova'][0]['tufa'][0]
        catalog = self.practice_catalog()
        ids = sorted(set(answer['reza']) | set(answer['lita']))[:listings]
        points, decoys = [], []
        for name, index in zip(params['duno'], params['ligubo']):
            if index >= 0:
                points.append({'name': name, 'aliases': [name], 'reveals': list(params['sase'][index + 2])})
            else:
                decoys.append(name)
        return {'task': task_id, 'source': 'practice', 'request': task['request_text'],
                'rows': [_row(catalog[i], i) for i in ids],
                'records': [dict(_row(catalog[i], i), facts=catalog[i].get('facts') or {}) for i in ids],
                'points': points, 'decoys': decoys, 'open_replies': list(params['sase'][1]),
                'confused_replies': list(params['sase'][0])}

    def _qualifying(self, task_id, listings):
        task = self.replica_tasks()[task_id]
        catalog = self.replica_catalog()
        accepted = [json.loads(k)[0][0] for k, v in task['labels']['orders'].items() if v['category'] == 'correct']
        aisle = next((catalog[i].get('aisle_name') for i in accepted if i in catalog), None)
        ids = sorted(i for i, r in catalog.items() if r.get('aisle_name') == aisle)[:listings]
        points = [{'name': h['field'], 'aliases': list(h.get('aliases') or [h['field']]),
                   'reveals': list((h.get('reveals') or {h.get('reveal'): 1}).keys())} for h in task.get('hidden_needs') or []]
        shopper = task.get('shopper') or {}
        return {'task': task_id, 'source': 'qualifying', 'request': task['goal_text'],
                'rows': [_row(catalog[i], i) for i in ids],
                'records': [dict(_row(catalog[i], i), facts=catalog[i].get('facts') or {}) for i in ids],
                'points': points, 'decoys': [], 'open_replies': list(shopper.get('generic') or []),
                'confused_replies': list((shopper.get('confused') or {}).values())[:1] or ["I didn't follow that, could you put it more simply?"]}
