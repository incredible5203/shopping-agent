"""Cross-item fits in race orders: device listings carry a model code and a 'fits part series'/'compatible' line; part
listings carry a part code or a 'goes with <model>' line. For placed orders of several-item tasks: does the order hold a
device-part pair whose codes agree, in passing orders versus failing ones?"""
import pickle, collections, re, sys
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/cache'
MODEL = re.compile(r'\bModel:\s*([A-Z]{2,4}-?\d{3,5})', re.I)
SERIES = re.compile(r'\bFits part series\s+([A-Z]{1,4}\d{1,3})', re.I)
FITS = re.compile(r'\bFits:\s*([A-Z]{2,4}-?\d{3,5})', re.I)
GOES = re.compile(r'\b(?:Goes with|Compatible with:?|Fits)\s+(?:every\s+)?([A-Z]{2,4}-?\d{1,5}x*)', re.I)
PART = re.compile(r'\(part\s+([A-Z]{1,4}\d{3,6})\)|\[([A-Z]{2}\d{5})\]', re.I)
for race in (49, 50, 51):
    eps = pickle.load(open(f'{C}/eps{race}.pkl', 'rb'))
    per_task, texts = pickle.load(open(f'{C}/labels{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for e in eps:
        by[e['task']].append(e)
    stat = collections.Counter(); tasks_pair = set(); tasks_any = set()
    for t, g in by.items():
        sizes = collections.Counter(len(e['order']) for e in g if e['term'] == 'placed_order' and e['order'])
        if not sizes or sizes.most_common(1)[0][0] < 2:
            continue
        for e in g:
            if e['term'] != 'placed_order' or len(e['order']) < 2:
                continue
            blob = {p: ' '.join(texts.get(p, {}).values()) for p in e['order']}
            models = {p: set(m.upper() for m in MODEL.findall(b)) for p, b in blob.items()}
            series = {p: set(s.upper() for s in SERIES.findall(b)) for p, b in blob.items()}
            parts = {p: set((a or b2).upper() for a, b2 in PART.findall(b)) for p, b in blob.items()}
            goes = {p: set(x.upper() for x in GOES.findall(b)) | set(x.upper() for x in FITS.findall(b)) for p, b in blob.items()}
            has_dev = any(series[p] or models[p] for p in e['order'])
            has_part = any(parts[p] or goes[p] for p in e['order'])
            if has_dev and has_part:
                tasks_any.add(t)
            ok = False
            for d in e['order']:
                for q in e['order']:
                    if d == q:
                        continue
                    if any(pc.startswith(s) for s in series[d] for pc in parts[q]):
                        ok = True
                    if any(m.replace('-', '') == x.replace('-', '') or (x.endswith('XX') and m.replace('-', '').startswith(x.replace('-', '').rstrip('X'))) for m in models[d] for x in goes[q]):
                        ok = True
            stat[(e['passed'], ok)] += 1
            if ok:
                tasks_pair.add(t)
    print(f'== race {race}: several-item placed orders: passed & code-matched pair {stat[(True, True)]}, passed & none {stat[(True, False)]}, '
          f'failed & matched {stat[(False, True)]}, failed & none {stat[(False, False)]}; tasks with any matched pair {len(tasks_pair)}; tasks whose orders hold a device and a part {len(tasks_any)}')
