"""Helpers: load one episode's interaction from the public harvest (read-only)."""
import json, gzip, pickle
H = {49: 'race49-2026-12-10', 50: 'race50-2026-12-11', 51: 'race51-2026-12-12'}
def meta(race):
    return pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-7/meta{race}.pkl', 'rb'))
def body(race, eid):
    root = '/work/_tensor/oro/harvest/' + H[race] + '/raw/'
    return json.load(gzip.open(root + 'feedback/' + eid[:2] + '/' + eid + '.json.gz'))['body']
def find(race, task, agent=None):
    return [r for r in meta(race) if r[-1]['task_id'] == task and (agent is None or r[1] == agent)]
