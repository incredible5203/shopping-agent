"""Per agent: pass rate, steps, tool and search calls, messages, termination codes and failure categories,
split by task shape (one item or several, from the most common placed order size among all agents' runs).

Usage: python3 -I episode_pattern.py RAW_DIR --agents NAME ...
"""
import argparse
import collections
import glob
import gzip
import json
import statistics
import sys

sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import field_divergence as FD  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('--agents', nargs='+', required=True)
    a = ap.parse_args()
    runs = FD.load(a.raw)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    shape = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    selection = json.load(open(a.raw + '/race-selection.json'))['agents']
    for agent in selection:
        if agent['agent_name'] not in a.agents:
            continue
        doc = json.load(gzip.open(f"{a.raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        rows = collections.defaultdict(list)
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                paths = glob.glob(f"{a.raw}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz")
                if not paths:
                    continue
                b = json.load(gzip.open(paths[0]))['body']
                msgs = sum(1 for s in b.get('interaction') or [] if s.get('shopper_message'))
                rows[shape.get(b['task_id'], 'one')].append((b['passed'], b.get('step_count') or 0, b.get('tool_call_count') or 0,
                                                             b.get('search_call_count') or 0, msgs, b.get('termination_code'),
                                                             b.get('failure_category') or ('correct' if b['passed'] else None)))
        for part in ('one', 'several'):
            g = rows[part]
            if not g:
                continue
            term = collections.Counter(x[5] for x in g)
            fail = collections.Counter(x[6] for x in g if not x[0])
            print(f"{agent['agent_name'][:10]:10s} race {agent['race_number']} {part:7s} n={len(g):3d} pass {sum(x[0] for x in g) / len(g):5.1%}"
                  f" steps mean {statistics.mean(x[1] for x in g):5.1f} search {statistics.mean(x[3] for x in g):4.1f} msgs {statistics.mean(x[4] for x in g):3.1f}"
                  f" | ends: " + ', '.join(f'{k}:{v}' for k, v in term.most_common()) +
                  ' | fails: ' + ', '.join(f'{k}:{v}' for k, v in fail.most_common(5)))


if __name__ == '__main__':
    main()
