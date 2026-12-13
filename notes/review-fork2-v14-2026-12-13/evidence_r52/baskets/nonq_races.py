"""World-agnostic check across races: messages that are not item-property questions ("What X would you like for
Y?") per run, train vs sasu_v8, task-paired. For each task: did train send a non-question message that sasu_v8 did
not (and vice versa), and the pass outcomes. Also field-wide pass rate of runs with / without a non-question
message on tasks where train sent one. Usage: python3 -I -B nonq_races.py RAW [RAW...]"""
import json, gzip, glob, sys, re, collections


def ordered_props(msg):
    m = re.search(r'(?:what|which) (.+?) (?:would you like|should|do you)', msg.split('?')[0].lower())
    return [p.strip() for p in re.split(r',| or ', m.group(1)) if p.strip()] if m else []


def load(raw):
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    runs = []
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        for g in doc['body']['generated_results']:
            for it in g['items']['items']:
                p = glob.glob(f"{raw}/feedback/{it['episode_result_id'][:2]}/{it['episode_result_id']}.json.gz")
                if not p:
                    continue
                b = json.load(gzip.open(p[0]))['body']
                msgs = []
                for st in b.get('interaction') or []:
                    if st.get('shopper_message'):
                        text = ' '.join(str(v) for c in st.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
                        msgs.append((text, st['shopper_message']))
                runs.append({'agent': a['agent_name'], 'task': b['task_id'], 'family': b['family'], 'validator': it['validator_hotkey'],
                             'passed': bool(b.get('passed')), 'msgs': msgs, 'nonq': [m for m, _ in msgs if not ordered_props(m)]})
    return runs


def main():
    for raw in sys.argv[1:]:
        runs = load(raw)
        by = collections.defaultdict(list)
        for r in runs:
            by[r['task']].append(r)
        print('=====', raw.split('/')[-2])
        for ag in ('train', 'sasu_v8', 'Curlew2'):
            mine = [r for r in runs if r['agent'] == ag]
            if not mine:
                continue
            w = [r for r in mine if r['nonq']]
            print(f"  {ag:8s} runs {len(mine)} msgs {sum(len(r['msgs']) for r in mine)} non-question msgs {sum(len(r['nonq']) for r in mine)} in {len(w)} runs (passed {sum(r['passed'] for r in w)}); runs without: passed {sum(r['passed'] for r in mine if not r['nonq'])}/{len(mine) - len(w)}")
        # tasks where train sent a non-question message and sasu did not
        only_t = collections.Counter()
        rows = []
        for t, g in by.items():
            tr = [r for r in g if r['agent'] == 'train']
            sv = [r for r in g if r['agent'] == 'sasu_v8']
            if not tr or not sv:
                continue
            tn = sum(bool(r['nonq']) for r in tr); sn = sum(bool(r['nonq']) for r in sv)
            if tn > sn:
                field_w = [r for r in g if r['nonq'] and r['agent'] not in ('train',)]
                field_wo = [r for r in g if not r['nonq'] and r['agent'] not in ('train',)]
                rows.append((t, g[0]['family'][:6], f'train non-q runs {tn}/{len(tr)} pass {sum(r["passed"] for r in tr)}', f'sasu non-q {sn}/{len(sv)} pass {sum(r["passed"] for r in sv)}',
                             f'field(-train) with non-q pass {sum(r["passed"] for r in field_w)}/{len(field_w)}, without {sum(r["passed"] for r in field_wo)}/{len(field_wo)}',
                             [m[:70] for r in tr for m in r['nonq']][:2]))
        print('  tasks where train sent more non-question messages than sasu_v8:', len(rows))
        tp = sum(int(x[2].split('pass ')[1]) for x in rows); sp = sum(int(x[3].split('pass ')[1]) for x in rows)
        print(f'  passes on those tasks: train {tp}, sasu_v8 {sp}')
        for x in sorted(rows):
            print('   ', *x)


if __name__ == '__main__':
    main()
