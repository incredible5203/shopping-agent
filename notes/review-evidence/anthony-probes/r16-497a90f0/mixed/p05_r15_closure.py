"""Round-15 closure: row-by-row comparison of Anthony's r15 probe outputs (original *.out, X0 v18 / X1 v16) with the
reruns on the current files (*.v19.out, X0 v19 fcc3b46a / X1 v17 18b354e9). Only outcome tokens are compared;
step/call counts are shown for changed rows. The banner line differs by construction and is skipped."""
import re, os, collections
D = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', 'r15-rerun', 'mixed')
OLD = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', '..', 'r15-62b7640', 'mixed')
PROBES = ['p01_x1_controls', 'p02_x0_hidden', 'p03_x0_approval_refresh', 'p04_x1_hidden', 'p05_x0_tools', 'p06_x1_tools', 'p07_x0_events', 'p08_x1_events']
OUT = re.compile(r'(CORRECT-BUY|WRONG-BUY|UNFINISHED|DECLINE[^\s]*|orders=\[\]|orders=\[\[.*?\]\]|finished=(?:True|False))')
def outcome(line):
    toks = OUT.findall(line)
    if 'orders=' in line:
        o = re.search(r"orders=(\[.*?\]) finished=(True|False)", line)
        if o:
            return ('ORDER ' + ','.join(sorted(set(re.findall(r"'sku': '([^']+)'", o.group(1))))) if o.group(1) != '[]' else 'NO-ORDER') + ' fin=' + o.group(2)
    return ' '.join(toks[:2]) if toks else None
def label(line):
    return re.split(r'\s+->\s+|\s{2,}orders=', line)[0].strip()
for p in PROBES:
    old = open(os.path.join(OLD, p + '.out')).read().splitlines()[1:]
    new = open(os.path.join(D, p + '.v19.out')).read().splitlines()[1:]
    cnt_old, cnt_new = collections.Counter(), collections.Counter()
    changed = []
    for a, b in zip(old, new):
        oa, ob = outcome(a), outcome(b)
        if oa is None and ob is None:
            continue
        k = lambda o: (o or '').split(' ')[0]
        cnt_old[k(oa)] += 1; cnt_new[k(ob)] += 1
        if oa != ob:
            changed.append((label(a)[:70], oa, ob, re.findall(r'steps=\s*\d+|msgs=\d+|infer=\d+|asked=\[[^\]]*\]', a), re.findall(r'steps=\s*\d+|msgs=\d+|infer=\d+|asked=\[[^\]]*\]', b)))
    other = sum(1 for a, b in zip(old, new) if a != b) - len(changed)
    print('\n### %s: rows old=%d new=%d; outcome counts old=%s new=%s; outcome changed in %d rows; %d other lines differ (counts/feedback/labels)' % (
        p, len(old), len(new), dict(cnt_old), dict(cnt_new), len(changed), other))
    for lab, oa, ob, sa, sb in changed:
        print('  %-70s | %-40s -> %-40s | %s -> %s' % (lab, oa, ob, ' '.join(sa), ' '.join(sb)))
