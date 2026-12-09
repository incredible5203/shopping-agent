import json, glob, os, collections
X0DIR = '/work/_tensor/oro/private/oro/notes/submissions/x0-v33-hot3-2026-12-09/raw/'
FORKDIR = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', 'raw', 'fork-r4.6-qualifying') + '/'
def load_dir(d):
    eps = []
    for p in sorted(glob.glob(d + 'feedback/*.json')):
        eps.append(json.load(open(p)))
    return eps
def goals():
    d = json.load(open(X0DIR + 'problems.json'))
    return {t['task_id']: t['goal_text'] for t in d['qualifying_tasks']}
def run_of(d, path):
    m = {}
    for g in json.load(open(path))['generated_results']:
        for it in g['items']['items']:
            m[it['episode_result_id']] = g['identity']['eval_run_id']
    return m
def calls(ep):
    for st in ep['interaction']:
        for c in st['calls']:
            yield st, c
