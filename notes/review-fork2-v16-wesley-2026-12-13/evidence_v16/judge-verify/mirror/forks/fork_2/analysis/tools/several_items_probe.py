"""How to question the shopper in several-item tasks (next update after v3; Wesley's F8, the dialogue part).

Reads the public race feedback harvested by notes/qualifying-replica/collect.py (kept outside the repository). Nothing
downloaded is executed.

**Question.** In several-item tasks, v0 to v3 ask one property per item when messages are short, while `sasu_v8`
stacks several properties in each message. Within tasks, single questioning was +7 points in race 49 and -5 in race
50 (analysis section 7f). The candidate policy is: stack by default, and switch to single questions after a pacing
reply, as v1 already does for one item. Whether that wins in both worlds depends on when the shopper sends a pacing
reply.

**What this measures.**
1. **Pacing by message width.** For each race, the share of replies that ask for one question at a time, by the number
   of properties the message asked. The pacing forms of both races' shoppers are covered.
2. **Several-item tasks.** A task counts when the median episode asked about two or more distinct items. Each
   episode's style is read from its messages:
   - **single:** every message asks one property;
   - **stacked, no pacing:** the first message asks two or more, and no pacing reply follows;
   - **stacked, then pacing:** the first message asks two or more, and a pacing reply follows.
   Pass rate, process-miss rate and properties asked are compared within tasks that have both styles.

Usage: python3 -I several_items_probe.py RAW_DIR [--agents NAME ...]
"""
import argparse
import collections
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import decline_probe as D  # noqa: E402

PACING = re.compile(
    r"first (bit|matter|question|thing|one)\b|the first,|the first on its own|only (answer|manage) the first|give me the first|"
    r"ask (me )?(only )?the first|ask me only the first|\bone (question|query|subject|matter|thing|enquiry)\b( at a| each| and| then| until|,|\.|$)|"
    r"just the one|singly|split (that|it) up|in turns?\b|one at a (time|go)|hold the rest|don't stack|stack your questions|"
    r"after i've answered|lone query|landing together|then wait|wait for my (answer|reply)|before the next|"
    r"too many (questions|balls)|in a breath|let me reply", re.I)
SEGMENT = re.compile(r"(?:what|which) (.+?)(?: would you like| do you want| should (?:it|they) (?:be|have))? for (?:the |your |a |an )?(.+?)(?=, and (?:what|which)|; and |\? |\?$|$)", re.I)


def parse(message):
    """[(item, [properties])] asked in one message."""
    out = []
    for props, item in SEGMENT.findall(message.strip()):
        names = [p.strip() for p in re.split(r',|\bor\b|\band\b', props) if p.strip()]
        out.append((re.sub(r'\W+', ' ', item.lower()).strip(), names))
    return out


def messages_of(calls):
    rows = []
    for k, (_, call, shopper) in enumerate(calls):
        if not shopper:
            continue
        text = ' '.join(str(v) for v in (call.get('args') or {}).values() if isinstance(v, str))
        reply = call.get('observation')
        reply = reply.get('value') if isinstance(reply, dict) and isinstance(reply.get('value'), str) else str(reply)
        asked = parse(text)
        if asked:
            rows.append((asked, reply))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('--agents', nargs='*', default=[])
    args = ap.parse_args()
    episodes = D.load(args.raw)
    width_pacing = collections.defaultdict(lambda: [0, 0])
    per_task_items = collections.defaultdict(list)
    rows = []
    for name, body, calls in episodes:
        msgs = messages_of(calls)
        items = {i for asked, _ in msgs for i, _ in asked}
        per_task_items[body['task_id']].append(len(items))
        for asked, reply in msgs:
            w = sum(len(p) for _, p in asked)
            cell = width_pacing[min(w, 5)]
            cell[0] += 1
            cell[1] += bool(PACING.search(reply))
        if not msgs:
            continue
        first = sum(len(p) for _, p in msgs[0][0])
        paced = any(PACING.search(r) for _, r in msgs)
        style = 'single' if all(sum(len(p) for _, p in a) == 1 for a, _ in msgs) else (
            'stacked, then pacing' if first >= 2 and paced else 'stacked, no pacing' if first >= 2 else 'single first, later stacked')
        asked_total = len({(i, p.lower()) for a, _ in msgs for i, ps in a for p in ps})
        rows.append({'agent': name, 'task': body['task_id'], 'style': style, 'asked': asked_total, 'messages': len(msgs),
                     'passed': body['passed'], 'process': body.get('failure_category') == 'process_requirement_missed'})
    print('pacing replies by the number of properties a message asked (all tasks):')
    for w in sorted(width_pacing):
        n, p = width_pacing[w]
        print(f"  {w if w < 5 else '5+'} properties: {n:5d} messages, pacing {p / n:6.1%}")
    several = {t for t, v in per_task_items.items() if statistics.median(v) >= 2}
    print(f'\nseveral-item tasks: {len(several)} of {len(per_task_items)}')
    sev = [r for r in rows if r['task'] in several]
    by = collections.defaultdict(list)
    for r in sev:
        by[r['style']].append(r)
    for style, rs in sorted(by.items()):
        print(f"  {style:28s} n={len(rs):4d}  passed {sum(r['passed'] for r in rs) / len(rs):5.1%}  process missed "
              f"{sum(r['process'] for r in rs) / len(rs):5.1%}  properties asked {statistics.mean(r['asked'] for r in rs):.1f}")
    print('\nwithin several-item tasks, against "single" (mean of per-task differences, tasks with both):')
    tasks = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in sev:
        tasks[r['task']][r['style']].append(r)
    for style in ('stacked, no pacing', 'stacked, then pacing', 'single first, later stacked'):
        dp, dm, da, n = [], [], [], 0
        for t, groups in tasks.items():
            if groups.get('single') and groups.get(style):
                a, b = groups['single'], groups[style]
                rate = lambda g, k: sum(r[k] for r in g) / len(g)
                dp.append(rate(b, 'passed') - rate(a, 'passed'))
                dm.append(rate(b, 'process') - rate(a, 'process'))
                da.append(statistics.mean(r['asked'] for r in b) - statistics.mean(r['asked'] for r in a))
                n += 1
        if n:
            print(f"  {style:28s} tasks {n:3d}: passed {statistics.mean(dp):+.1%}, process missed {statistics.mean(dm):+.1%}, "
                  f"properties asked {statistics.mean(da):+.1f}")
    for agent in args.agents:
        mine = [r for r in sev if r['agent'] == agent]
        if mine:
            print(f'\n{agent}: ' + ', '.join(f'{s} {n}' for s, n in collections.Counter(r['style'] for r in mine).most_common()))


if __name__ == '__main__':
    main()
