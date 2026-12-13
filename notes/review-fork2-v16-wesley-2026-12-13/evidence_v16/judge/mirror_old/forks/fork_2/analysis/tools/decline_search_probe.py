"""Failed declines on tasks some run bought and passed: how far the declining run got with a listing the passing runs
bought, and, when it never saw one, how the passing runs found it.

Reads the public race feedback (field_divergence.py's loader for outcomes and orders; the interaction is read again
for the calls). Nothing downloaded is executed.

- **Accepted listings:** listings in the final cart of a passing order of the task.
- **Reach** of a failed decline: an accepted listing was carted, opened (named alone in a call's arguments), shown (in
  any observation), or never shown.
- **How a passing run found it:** the first call whose observation shows an accepted listing. That call is a search
  (with its query words and its page number) or another call.
- **For a never-shown decline:** whether it sent a search with the same query words as a finding search (any order),
  whether it searched with every word of one, and how many search calls it made. Where it sent the same query: on
  which call of that query (page) the passing run found the listing, and how many calls of it the declining run sent.

Usage: python3 -I decline_search_probe.py RAW_DIR [--agents NAME ...]
"""
import argparse
import collections
import glob
import gzip
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_divergence as FD  # noqa: E402

PID = re.compile(r'p-[0-9a-f]{12}')
PAGE = re.compile(r'token|after|cursor|page|offset|onward|next|start', re.I)
SEARCH = re.compile(r'search|hunt|query|find|explore|browse|shelf|lookup|seek|scan|list', re.I)


def calls(raw, eid):
    paths = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
    body = json.load(gzip.open(paths[0]))['body']
    out = []
    for step in body.get('interaction') or []:
        for call in step.get('calls') or []:
            args = call.get('args') or {}
            text = [str(v) for k, v in args.items() if isinstance(v, str) and not PID.fullmatch(str(v)) and not PAGE.search(k)]
            paged = any(PAGE.search(k) and v not in (None, '', 0, 1) for k, v in args.items())
            out.append({'tool': str(call.get('tool_name')), 'query': ' '.join(text), 'paged': paged,
                        'arg_ids': set(PID.findall(json.dumps(args))), 'shown': set(PID.findall(json.dumps(call.get('observation'))))})
    return out


def qwords(query):
    return frozenset(w for w in re.findall(r'[a-z0-9]+', query.lower()) if len(w) > 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('--agents', nargs='*', default=[])
    args = ap.parse_args()
    runs = FD.load(args.raw)
    selection = json.load(open(args.raw + '/race-selection.json'))['agents']
    eids = {}
    for agent in selection:
        doc = json.load(gzip.open(f"{args.raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                eids[(agent['agent_name'], item['item_id'], item['validator_hotkey'])] = item['episode_result_id']
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    reach = collections.defaultdict(collections.Counter)
    found_by = collections.Counter()
    never = collections.Counter()
    page_of = collections.defaultdict(list)
    depth = []
    for t, g in by.items():
        passers = [r for r in g if r['passed'] and r['placed']]
        if not passers:
            continue
        accepted = set().union(*[r['order'] for r in passers])
        finding = []
        for r in passers:
            pages = collections.Counter()
            for c in calls(args.raw, eids[(r['agent'], t, r['validator'])]):
                if SEARCH.search(c['tool']) and c['query']:
                    pages[qwords(c['query'])] += 1
                if c['shown'] & accepted:
                    if SEARCH.search(c['tool']) and c['query']:
                        finding.append((qwords(c['query']), c['paged']))
                        page_of[(t, qwords(c['query']))].append(pages[qwords(c['query'])])
                        found_by['search, later page' if c['paged'] else 'search, first page'] += 1
                    else:
                        found_by['another call (' + c['tool'][:20] + ')'] += 1
                    break
        for r in g:
            if r['passed'] or r['placed']:
                continue
            if args.agents and r['agent'] not in args.agents:
                continue
            got = ('carted' if r['carted'] & accepted else 'opened' if r['opened'] & accepted else
                   'shown' if r['seen'] & accepted else 'never shown')
            reach['all agents'][got] += 1
            reach[r['agent']][got] += 1
            if got != 'never shown':
                continue
            mine = [c for c in calls(args.raw, eids[(r['agent'], t, r['validator'])]) if SEARCH.search(c['tool']) and c['query']]
            queries = {qwords(c['query']) for c in mine}
            same = any(q in queries for q, _ in finding)
            mine_pages = collections.Counter(qwords(c['query']) for c in mine)
            for q, _ in finding:
                if q in queries and page_of[(t, q)]:
                    depth.append((min(page_of[(t, q)]), mine_pages[q]))
                    break
            superset = any(any(q <= mq for mq in queries) for q, _ in finding if q)
            never['never-shown declines'] += 1
            never['sent a finding query (same words)'] += same
            never['sent every word of a finding query'] += superset
            never['finding query was on a later page'] += any(p for q, p in finding if q in queries)
            never['search calls'] += len(mine)
    print('==', os.path.basename(os.path.dirname(args.raw.rstrip('/'))))
    print('   failed declines on tasks some run bought and passed, by reach of an accepted listing:')
    for name, c in sorted(reach.items(), key=lambda kv: kv[0] != 'all agents'):
        n = sum(c.values())
        print(f'     {name[:20]:20s} {n:4d}  ' + ', '.join(f'{k} {c[k] / n:.0%}' for k in ('never shown', 'shown', 'opened', 'carted')))
    n = sum(found_by.values())
    print(f'   how passing runs first saw an accepted listing ({n} runs): ' + ', '.join(f'{k} {v / n:.0%}' for k, v in found_by.most_common(6)))
    m = max(never['never-shown declines'], 1)
    print(f'   never-shown declines {never["never-shown declines"]}: sent a finding query with the same words {never["sent a finding query (same words)"] / m:.0%}; '
          f'sent every word of one {never["sent every word of a finding query"] / m:.0%}; of the same-word ones, the finding was on a later page '
          f'{never["finding query was on a later page"] / max(never["sent a finding query (same words)"], 1):.0%}; search calls per run {never["search calls"] / m:.1f}')
    if depth:
        print(f'   same-query cases ({len(depth)}): the passing run found it on page (calls of that query) median '
              f'{sorted(d[0] for d in depth)[len(depth) // 2]}; the declining run sent that query median {sorted(d[1] for d in depth)[len(depth) // 2]} '
              f'times; it stopped before the finding page in {sum(1 for a, b in depth if b < a)} of {len(depth)}')


if __name__ == '__main__':
    main()
