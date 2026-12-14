"""How the episodes of a harvested race ended, and which runs the validator stopped for a spent run key.

For finding F5 of the v18 review (f5-root-cause.md). Reads the public bodies of a harvest (race-selection.json,
race/.../problems.json.gz, feedback/...): the end_reason and outcome of every episode, the runs with episodes that
ended as budget_exhausted (by agent and validator), and whether any task appears twice for one agent and
validator. With AGENT names after the path, those agents' counts are printed even when none was stopped.

usage: python3 -I -B race_end_reasons.py RACE=RAW_DIR [RACE=RAW_DIR ...] [--agents NAME,NAME]
"""
import collections
import glob
import gzip
import json
import os
import sys

sys.dont_write_bytecode = True
args = sys.argv[1:]
watch = []
if '--agents' in args:
    i = args.index('--agents')
    watch = args[i + 1].split(',')
    del args[i:i + 2]
for arg in args:
    race, raw = arg.split('=', 1)
    ends, outcomes, stops, seen, steps = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), collections.defaultdict(list)
    agents = set()
    for agent in json.load(open(f'{raw}/race-selection.json'))['agents']:
        path = f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"
        if not os.path.exists(path):
            continue
        agents.add(agent['agent_name'])
        doc = json.load(gzip.open(path))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                eid = item.get('episode_result_id')
                files = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz") if eid else []
                if not files:
                    continue
                body = json.load(gzip.open(files[0]))['body']
                key = (agent['agent_name'], (item.get('validator_hotkey') or '')[:6])
                ends[body.get('end_reason')] += 1
                outcomes[body.get('outcome')] += 1
                seen[key + (body.get('task_id'),)] += 1
                if body.get('end_reason') == 'budget_exhausted':
                    stops[key] += 1
                    steps[key].append(body.get('step_count') or 0)
                elif key[0] in watch:
                    stops[key] += 0
    print(f"race {race}: {len(agents)} agents, {sum(ends.values())} episodes; end_reason {dict(ends.most_common())}; outcome {dict(outcomes)};"
          f" tasks seen twice for one agent and validator {sum(1 for v in seen.values() if v > 1)}")
    for key, n in sorted(stops.items()):
        print(f"   {key[0]} under {key[1]}: stopped for budget {n}" + (f"; their step counts {min(steps[key])} to {max(steps[key])}" if n else ''))
