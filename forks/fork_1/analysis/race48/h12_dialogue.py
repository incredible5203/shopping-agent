"""H1/H2: question width, wording and re-asks against confused replies and passes, within the same task.

Input: a directory of compact race-48 episode records (one JSON per episode: task_id, passed,
failure_category, tools, messages[{at, text, reply}]) built from public episode feedback.
Every effect is a mean over tasks that have both groups, so task difficulty is held fixed.
Usage: python3 -I h12_dialogue.py COMPACT_DIR
"""
import collections, glob, json, re, statistics as st, sys

CONF = re.compile(r"(?i)(?:don'?t (?:follow|understand|get (?:it|that|what))|not following|what do you mean|lost me|in simpler|simpler (?:terms|form|words|version)|clearer version|plainly|plain (?:words|english|terms)|confus\w*|rephrase|say that again|come again|over my head|too technical|jargon|could not decode|did not land|flew past|pardon\?|not sure what you)")
RAW_KEY = re.compile(r"\b[a-z]+_[a-z_]+\b|\bfa [a-z]+|\b[a-z]{2,}(?: [a-z]{2,})? (?:type|class|range|family)\b")


def width(text):
    return len(re.findall(r',| or | and ', text)) + 1


def within(rows, group, outcome):
    by_task = collections.defaultdict(lambda: ([], []))
    for r in rows:
        g = group(r)
        if g is None:
            continue
        by_task[r['task_id']][0 if g else 1].append(outcome(r))
    diffs = [st.mean(a) - st.mean(b) for a, b in by_task.values() if a and b]
    n_a = sum(len(a) for a, b in by_task.values() if a and b)
    n_b = sum(len(b) for a, b in by_task.values() if a and b)
    return {'tasks': len(diffs), 'episodes': [n_a, n_b], 'effect': round(st.mean(diffs), 3) if diffs else None}


def main():
    rows = []
    for path in glob.glob(sys.argv[1] + '/*.json'):
        e = json.load(open(path))
        msgs = e.get('messages') or []
        if not msgs:
            continue
        conf = [i for i, m in enumerate(msgs) if CONF.search(m['reply'])]
        first = msgs[0]
        reask = None
        if conf:
            k = conf[0]
            nxt = msgs[k + 1] if k + 1 < len(msgs) else None
            if nxt is not None:
                said = set(re.findall(r'[a-z]{4,}', msgs[k]['text'].lower()))
                again = set(re.findall(r'[a-z]{4,}', nxt['text'].lower()))
                reask = width(nxt['text']) <= width(msgs[k]['text']) and len(said & again) >= max(1, len(again) // 3)
        rows.append({'task_id': e['task_id'], 'passed': bool(e['passed']), 'first_width': width(first['text']),
                     'first_confused': bool(CONF.search(first['reply'])), 'any_confused': bool(conf),
                     'first_raw_key': bool(RAW_KEY.search(first['text'].lower())), 'reask': reask, 'messages': len(msgs),
                     'process': e.get('failure_category') == 'process_requirement_missed'})
    out = {
        'episodes_with_messages': len(rows),
        'H1_width1_vs_wider__first_reply_confused': within(rows, lambda r: r['first_width'] == 1, lambda r: r['first_confused']),
        'H1_width_le2_vs_wider__first_reply_confused': within(rows, lambda r: r['first_width'] <= 2, lambda r: r['first_confused']),
        'H1b_raw_key_wording__first_reply_confused': within(rows, lambda r: r['first_raw_key'], lambda r: r['first_confused']),
        'H2_reask_vs_move_on__passed (episodes with a confused reply)': within([r for r in rows if r['reask'] is not None], lambda r: r['reask'], lambda r: r['passed']),
        'confused_vs_not__passed': within(rows, lambda r: r['any_confused'], lambda r: r['passed']),
        'confused_vs_not__process_missed': within(rows, lambda r: r['any_confused'], lambda r: r['process']),
        'width1_vs_wider__passed': within(rows, lambda r: r['first_width'] == 1, lambda r: r['passed']),
        'base_rates': {'first_confused': round(st.mean(r['first_confused'] for r in rows), 3), 'any_confused': round(st.mean(r['any_confused'] for r in rows), 3),
                       'passed': round(st.mean(r['passed'] for r in rows), 3), 'first_width_1': round(st.mean(r['first_width'] == 1 for r in rows), 3)},
    }
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
