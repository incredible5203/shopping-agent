"""Print an episode: brief process/musts/messages, every turn's tool calls (asks with replies), and the outcome.
Usage: episode_view.py RUNDIR TASKFILE"""
import json, sys, os
sys.dont_write_bytecode = True
run, tf = sys.argv[1], sys.argv[2]
ev = json.load(open(os.path.join(run, 'events', tf)))
task = tf.split('-', 1)[1].rsplit('.', 1)[0]
for line in open(os.path.join(run, 'episodes.jsonl')):
    e = json.loads(line)
    if e['task'] == task:
        print('OUTCOME', json.dumps({k: e.get(k) for k in ('verdict', 'category', 'correct', 'orders', 'label', 'judge')}, ensure_ascii=False)[:600])
        print('KEYS', sorted(e.keys()))
kinds = {}
for x in ev:
    k = x.get('kind'); kinds[k] = kinds.get(k, 0) + 1
    if k == 'brief':
        b = x['brief']; print('BRIEF items', json.dumps(b.get('items'), ensure_ascii=False)[:500]); print('  messages', b.get('messages'), 'steps', b.get('steps'), 'process', b.get('process'), 'ask_first', b.get('ask_first'))
    elif k in ('turn',):
        for c in x.get('calls') or []:
            print('  TURN call', c.get('name'), json.dumps(c.get('arguments'), ensure_ascii=False)[:200])
    elif k in ('ask', 'asked', 'question', 'questions', 'plan', 'plan_questions', 'heard', 'reply', 'messages', 'sent', 'code_gate', 'gate', 'pick_swap', 'silent_search'):
        print(' ', k, json.dumps(x, ensure_ascii=False)[:400])
print('KINDS', kinds)
