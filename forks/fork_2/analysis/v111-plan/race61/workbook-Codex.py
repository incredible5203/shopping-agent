"""Optional cross-check of the local analyst workbook against the committed projection."""
from collections import Counter, defaultdict
from pathlib import Path
import csv, hashlib, json, lzma, sys, zipfile, xml.etree.ElementTree as ET
N=Path(__file__).resolve().parent
R=N.parents[4]/'winners/research/race61-2026-12-22'
p=Path(sys.argv[1])
digest=hashlib.sha256(p.read_bytes()).hexdigest()
assert digest=='339aa843be62a8afb7fcfd34388a4832a507812642941b5338243922f7c51b74'
z=zipfile.ZipFile(p)
def xml(f):return ET.fromstring(z.read('xl/'+f+'.xml'))
def cat(c):return ''.join(t.text or '' for t in c.findall('.//{*}t'))
strings=[cat(c)for c in xml('sharedStrings')] if 'xl/sharedStrings.xml'in z.namelist()else[]
def sheet(i):
    for row in xml('worksheets/sheet'+str(i)).findall('.//{*}row')[3:]:
        def cell(c):
            v=c.findtext('{*}v')
            return strings[int(v)] if c.get('t')=='s' else v or cat(c)
        yield [cell(c)for c in row.findall('./{*}c')]
with lzma.open(R/'products.jsonl.xz','rt') as f:products={p['id']:p for p in (json.loads(l)['product'] for l in f)}
with (R/'episodes.csv').open(encoding='utf-8-sig')as f:episodes={(r['no'],r['run']):r for r in csv.DictReader(f) if r['run'] in ('T1','T2','K1','K2')}
assert len(episodes)==360
conflict={r[0]for r in sheet(5) if r[6]}
assert len(conflict)==73
attrs=list(sheet(6))
assert len(attrs)==20674 and all(str(products[r[0]]['item_attributes'][r[2]])==r[3]for r in attrs)
rows=list(sheet(7))
assert len(rows)==11060
runs={'train ①':'T1','train ②':'T2','kite ①':'K1','kite ②':'K2'}
tools=defaultdict(Counter)
seen=defaultdict(dict)
for r in rows:
    run=runs[r[2]]
    key=r[0],run
    assert episodes[key]['task']==r[1]
    tools[run[0]][r[4]]+=1
    if r[4]=='item_describe' and not r[10]:
        seen[key].setdefault(r[5],r[3])
paths=defaultdict(list)
for row in sheet(4):
    assert row[1]==episodes[row[0],'T1']['task']
    paths[row[0]].append(row)
flows=[]
for no,links in paths.items():
    for run,j in zip(runs.values(),range(9,13)):
        steps=[seen[no,run].get(r[7],'—') for r in links]
        assert steps==[r[j]for r in links],(no,run,steps)
        e=episodes[no,run]
        flows.append(dict(no=no,run=run,steps=steps,condition=links[0][3],revealed=bool(e['reply_with_specific_value']),shown=e['shown_attribute'],result=e['verdict']))
assert len(flows)==24
data=dict(workbook=digest,tool_rows=len(rows),tools=tools,normalized_conflicts=len(conflict),checked_values=len(attrs),paths=flows)
print(tools)
print([(r['no'],r['run'],r['steps'],r['revealed'],r['shown'],r['result'])for r in flows if r['run'][0]=='T'])
Path(sys.argv[2],'workbook-Codex.json').write_text(json.dumps(data,sort_keys=True,indent=1,ensure_ascii=False)+'\n')
