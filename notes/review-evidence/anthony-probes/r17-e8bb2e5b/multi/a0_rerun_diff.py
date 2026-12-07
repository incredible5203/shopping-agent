"""A0 - Part A: row-by-row diff of Anthony's r16 MULTI probes (original *.out = r16 bytes M0 v19/M1 v17)
against the rerun on the current delivery (*.v20.out = M0 v20/M1 v18). Prints, per probe, every row whose
outcome/steps/messages/compiles/stop changed for curM0/curM1, plus per-row outcome tallies."""
import re, sys, collections
OLD = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', '..', 'r16-497a90f0', 'multi', '')
NEW = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', 'r16-rerun', 'multi', '')
PROBES = ['p01_compile_gate', 'p02_money_30', 'p03_money_debt', 'p04_post_compile', 'p05_live_rows', 'p06_goal_table']
ROW = re.compile(r'^(curM0|curM1|subM0) (.*?) \| (BUY[^|]*|NOFINISH|DECLINE) \| steps=(\d+) msgs=(\d+) infer=(\d+) compiles=(\d+) stop=(\[.*?\]) ')

def rows(path):
    out, hdr = collections.OrderedDict(), ''
    for ln in open(path):
        ln = ln.rstrip('\n')
        if ln.startswith('==='):
            hdr = ln[:110]
            continue
        m = ROW.match(ln)
        if m:
            key = (hdr, m.group(1), m.group(2))
            out[key] = (m.group(3).strip(), int(m.group(4)), int(m.group(5)), int(m.group(6)), int(m.group(7)), m.group(8)[-90:])
    return out

def table_rows(path):  # p06 format: goal | config | subM0 | curM0 | curM1
    out = {}
    for ln in open(path):
        parts = [p.strip() for p in ln.split(' | ')]
        if len(parts) == 5 and parts[0] != 'goal':
            for eng, cell in zip(('subM0', 'curM0', 'curM1'), parts[2:]):
                out[(parts[0], eng, parts[1])] = cell
    return out

for p in PROBES:
    a, b = OLD + p + '.out', NEW + p + '.v20.out'
    print(f'\n######## {p}')
    if p == 'p06_goal_table':
        A, B = table_rows(a), table_rows(b)
    elif p == 'p02_money_30':
        A = {}; B = {}
        for src, dst in ((a, A), (b, B)):
            task = ''
            for ln in open(src):
                if ln.startswith('t-'):
                    task = ln.split(' | ')[0]
                m = re.match(r'\s+(curM0|curM1|subM0): (.*)', ln)
                if m:
                    dst[(task, m.group(1), '')] = m.group(2).strip()
    else:
        A, B = rows(a), rows(b)
    changed = collections.Counter(); same = collections.Counter(); trans = collections.Counter()
    for k in list(A) + [k for k in B if k not in A]:
        if k[1] == 'subM0':
            continue
        va, vb = A.get(k), B.get(k)
        oa = va[0] if isinstance(va, tuple) else va
        ob = vb[0] if isinstance(vb, tuple) else vb
        if va == vb:
            same[k[1]] += 1
            continue
        changed[k[1]] += 1
        if isinstance(va, tuple) and isinstance(vb, tuple):
            trans[(k[1], oa.split(' ')[0], ob.split(' ')[0])] += 1
            if oa != ob or va[1:5] != vb[1:5]:
                print(f'  {k[1]} [{k[0][4:70]}] {k[2][:70]}\n      r16: {va}\n      v20: {vb}')
        else:
            print(f'  {k[1]} [{k[0][:60]}] {k[2][:60]}\n      r16: {str(va)[:200]}\n      v20: {str(vb)[:200]}')
    print('  unchanged', dict(same), 'changed', dict(changed))
    print('  outcome transitions', dict(trans))
