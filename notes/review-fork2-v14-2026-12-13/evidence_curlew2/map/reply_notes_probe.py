"""How often a message call's observation carries string lists (store notes) beside the reply text, per race and agent.

Usage: python3 -I reply_notes_probe.py RAW_DIR
"""
import collections
import glob
import gzip
import json
import sys


def parts(obs):
    if not isinstance(obs, dict) or 'error' in obs:
        return [], []
    replies, notes = [], []
    for value in obs.values():
        if isinstance(value, str) and len(value.split()) >= 2:
            replies.append(value)
        elif isinstance(value, list) and value and all(isinstance(x, str) for x in value):
            notes += [x for x in value if len(x.split()) >= 3]
    return replies, notes


def main():
    raw = sys.argv[1]
    selection = json.load(open(raw + '/race-selection.json'))['agents']
    count = collections.Counter()
    examples = []
    for agent in selection:
        if agent['agent_name'] not in ('Curlew2', 'sasu_v8', 'train'):
            continue
        doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                paths = glob.glob(f"{raw}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz")
                if not paths:
                    continue
                body = json.load(gzip.open(paths[0]))['body']
                hit = False
                for step in body.get('interaction') or []:
                    if not step.get('shopper_message'):
                        continue
                    for call in step.get('calls') or []:
                        replies, notes = parts(call.get('observation'))
                        count[(agent['agent_name'], 'messages')] += 1
                        if replies and notes:
                            count[(agent['agent_name'], 'with notes')] += 1
                            hit = True
                            if len(examples) < 4:
                                examples.append((agent['agent_name'], body['task_id'], notes[:2]))
                count[(agent['agent_name'], 'episodes')] += 1
                count[(agent['agent_name'], 'episodes with a note beside a reply')] += hit
    for k in sorted(count):
        print(k, count[k])
    for e in examples:
        print(e)


if __name__ == '__main__':
    main()
