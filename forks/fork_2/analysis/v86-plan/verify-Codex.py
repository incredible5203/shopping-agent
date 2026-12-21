"""Audit the scope against the frozen bytes, including independent orders and adverse controls."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy
from hashlib import sha256
if not __debug__:raise SystemExit('Require assertions')
J=Path(__file__).parent
E=runpy.run_path(str(J/'evidence-Codex.py'))
read,unpack=E['read'],E['unpack']
T=E['T']
F=J.parent.parent
a='attributed'
r=read(J/'audit-Codex.json')
data=unpack(J/'cases-Codex.json.xz')
assert dict(E['evaluate'](data),archive=sha256((J/'cases-Codex.json.xz').read_bytes()).hexdigest())==r
assert (F/'agent_v85.py').read_text()==T['base']
if '--installed'in sys.argv:
    assert all((F/p).read_text()==T['base']for p in ('agent.py','dist/agent.py'))
trial=r['sources'][a]
assert trial['bytes']==899957 and trial['room']==42
hist=read(J/'retained-Codex.json')
old=read(J.parent/'v85-reassessment/audit-Codex.json')
b=old['history']
assert hist['trial']==trial and hist['control']==b['candidate']==r['sources']['control']
assert hist['replay']==b['replay'] and hist['historical']==b['historical']and hist['current']==49
assert set(hist['reconciled'])==set(b['equivalent']) and hist['checked_locations']==470 and hist['moved']==68
gates=read(J/'gates-Codex.json')
team=(J/'team-Codex.txt').read_text().splitlines()
assert [team[0],team[-1]]==[hist['team'],'worst 0']==gates['team']
assert len(team)-2==hist['entries']==157 and all(t.endswith(' 0 0')for t in team[1:-1])
assert gates==dict(read(J.parent/'v85-reassessment/gates-Codex.json'),**trial,team=gates['team'])
report=read(J/'comparison-Codex.json')
assert report['ok']and report['compared']==hist['compared']==139 and report['artifact_sha256']==trial['sha256']
assert all(not report[k]for k in ('identity_findings','security_faults','explanatory_text','team_identity'))
panels=read(J/'panels-Codex.json')
ref=old['panels']
assert panels==dict(ref,arm=a,groups=panels['groups'])and panels['groups'].keys()==ref['groups'].keys()
for n,o in ref['groups'].items():
    wanted=o.copy()
    if 'selected'in o:
        gain=12 if n=='ribbons'else 0
        wanted.update(v85=o['selected'],gains_since_v85=gain,different_from_priced=gain,selected=o['selected']+gain,gains=o['gains']+gain)
    assert panels['groups'][n]==wanted,n
rest=data['requirements']['restorations']
assert [sum(rest[k]['losses'].values())for k in ('literal','pair','wide')]==[0,96,144]
assert [rest['blind'][k] for k in ('false_restorations','duplicates','silent')]==[18,11,11]
assert [data['requirements']['withdrawals'][k]['correct']for k in ('control','literal','pair')]==[200,200,216]
new=unpack(J/'after-freeze-Codex.json.xz')
base,rows=new['control'],new[a]
assert base.keys()==rows.keys()and len(rows)==90
assert sum(not v['errors']for v in base.values())==36
assert Counter(k.split('/')[1]for k,v in rows.items()if v['errors'])==dict(subject=6,personal=6,retracted=6)
for k,v in rows.items():
    p,q=base[k]['public'],v['public']
    assert set(v['errors'])<=set(base[k]['errors'])and q['steps']<=p['steps']
    assert all(p[n]==q[n]for n in ('cost','messages','paid','attempts','models','receipt','status'))
    if p!=q:assert v['goal']=='stop' and not v['errors']and not q['writes']
print('Verified frozen control, local v86 decision and archived counterexamples',trial['sha256'])
