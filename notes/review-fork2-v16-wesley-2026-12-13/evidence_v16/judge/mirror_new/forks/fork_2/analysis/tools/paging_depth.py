"""How deep each agent pages one search query, and how deep the search result lists are.

For every run: the calls of each search query (same query words, any page), the deepest query's call count, and the
store's reported result total where the observation gives one. Per agent: the median of the deepest query's calls, the
share of runs that sent one query five or more times, and the pass rate of those runs against the rest. Per race: the
median reported result total.

Usage: python3 -I paging_depth.py RAW_DIR [RAW_DIR ...]
"""
import collections
import glob
import gzip
import json
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import decline_search_probe as D  # noqa: E402

TOTAL = re.compile(r'"(?:result_tally|total[a-z_]*|count|hits|matches|num_results)": (\d+)')


def main():
    for raw in sys.argv[1:]:
        selection = json.load(open(raw + '/race-selection.json'))['agents']
        rows = collections.defaultdict(list)
        totals = []
        for agent in selection:
            doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
            for group in (doc.get('body') or {}).get('generated_results') or []:
                for item in (group.get('items') or {}).get('items') or []:
                    paths = glob.glob(f"{raw}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz")
                    if not paths:
                        continue
                    body = json.load(gzip.open(paths[0]))['body']
                    per_query = collections.Counter()
                    for step in body.get('interaction') or []:
                        for call in step.get('calls') or []:
                            args = call.get('args') or {}
                            text = ' '.join(str(v) for k, v in args.items() if isinstance(v, str) and not D.PID.fullmatch(str(v)) and not D.PAGE.search(k))
                            if D.SEARCH.search(str(call.get('tool_name'))) and text:
                                per_query[D.qwords(text)] += 1
                                hit = TOTAL.search(json.dumps(call.get('observation')))
                                if hit:
                                    totals.append(int(hit.group(1)))
                    rows[agent['agent_name']].append((max(per_query.values(), default=0), bool(body.get('passed'))))
        print('==', os.path.basename(os.path.dirname(raw.rstrip('/'))), f'(median reported result total {statistics.median(totals) if totals else "n/a"})')
        print('   agent                 deepest query calls (median)  runs with 5+ calls of one query  pass rate 5+ / under 5')
        for name, rs in sorted(rows.items(), key=lambda kv: -sum(p for _, p in kv[1]) / len(kv[1])):
            deep = [p for d, p in rs if d >= 5]
            shallow = [p for d, p in rs if d < 5]
            print(f'   {name[:20]:20s}  {statistics.median(d for d, _ in rs):5.0f}  {len(deep) / len(rs):6.0%}'
                  f'   {sum(deep) / max(len(deep), 1):5.0%} / {sum(shallow) / max(len(shallow), 1):5.0%}')


if __name__ == '__main__':
    main()
