"""Summarize saved new evidence and verify protected inputs against HEAD."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
def git(*args):return subprocess.check_output(['git','-c','safe.directory='+str(ROOT),*args],cwd=ROOT).decode().strip()
def rows(name):return json.loads((HERE/(name+'.json')).read_text())
def lines(name):return [json.loads(x) for x in (HERE/(name+'.out')).read_text().splitlines() if x.strip()]
def bought(row):
    line=(row['purchases'] or [{}])[0]
    return line.get('sku',line.get('product_id','none'))
summary={'starting_head':git('rev-parse','HEAD'),'environment':{'PYTHONPATH':'/tmp/oro-private-test-deps','PYTHONDONTWRITEBYTECODE':'1','ORO_PARITY_ARTIFACTS':'1'},'counts':{}}
for name in ['r12-m1','r13-m1']:
    report={}
    for engine in ['M0','M1']:
        rr=[r for r in rows(name) if r['engine']==engine]
        groups={}
        for label,prefix in [('approval',name[:3]+'-A-'),('conditions_honest_and_neutral',name[:3]+'-B-'),('refusal',name[:3]+'-C-'),('facts_including_controls','fact-'),('refusal_need_both_budgets','current-refusal-need-'),('money',name[:3]+'-money-')]:
            group=[r for r in rr if r['case'].startswith(prefix)]
            groups[label]={'runs':len(group),'matching_expected':sum(bought(r)==r['expected'] for r in group)}
        report[engine]=groups
    summary['counts'][name]=report
summary['counts']['whole_r13_current']={name:sum(bool(r['purchases']) for r in lines('r13-m2') if r['target']==name) for name in ['agent.py','agent_v1.py']}
summary['counts']['whole_r13_v8']={name:sum(bool(r['purchases']) for r in lines('r13-m2-v8') if r['target']==name) for name in ['agent.py','agent_v1.py']}
summary['counts']['published_whole_sweep']={}
for engine in ['M0','M1']:
    summary['counts']['published_whole_sweep'][engine]={}
    for n in [10,11,12,13]:
        rr=[r for r in rows('characterize') if r['engine']==engine and r['case'].startswith('whole-r'+str(n)+'-')]
        summary['counts']['published_whole_sweep'][engine][str(n)]={'runs':len(rr),'purchases':sum(bool(r['purchases']) for r in rr)}
summary['focused_existing_tests']={'passed':1082,'failed':0,'stdout':'focused-regression.out','junit':'focused-regression.xml'}
episode_counts={'r12_m1':len(rows('r12-m1')),'r13_m1':len(rows('r13-m1')),'r13_m2_current':len(lines('r13-m2')),'r13_m2_v8':len(lines('r13-m2-v8')),'r13_m3':2*len(lines('r13-m3')),'characterize':len(rows('characterize')),'wrong_scope':len(rows('wrong-scope')),'refusal_controls_including_excluded_exploration':len(rows('refusal-controls')),'authority_controls':len(rows('authority-controls'))}
summary['entrypoint_episodes']=episode_counts;summary['entrypoint_episodes_total']=sum(episode_counts.values())
rr=sum([rows(name) for name in ['r12-m1','r13-m1','characterize','wrong-scope','refusal-controls','authority-controls']],[])
summary['detailed_runs']={'runs':len(rr),'escaped_errors':sum(bool(r['error']) for r in rr),'hangs':sum(bool(r['hung']) for r in rr)}
protected=[ROOT/'miners/02_multi_optimizer/REVIEW_Wesley_six_candidates_r7.md',ROOT/'notes/wesley-six-candidate-r6-feedback-reply.md']
protected += [ROOT/p for p in rows('current-inputs')]
for folder in ['round12-6a2e845','round13-ec62c34']:
    base=ROOT/'notes/review-evidence/wesley-probes'/folder
    protected += [p for p in (base/'multi').glob('r1[23]_m*') if p.is_file()]
preservation={}
for path in protected:
    rel=str(path.relative_to(ROOT));data=path.read_bytes()
    expected=git('rev-parse','HEAD:'+rel);actual=git('hash-object',str(path))
    preservation[rel]={'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'head_blob':expected,'current_blob':actual,'matches_head':actual==expected}
assert all(r['matches_head'] for r in preservation.values())
summary['protected_files_verified']=len(preservation)
(HERE/'protected-inputs.json').write_text(json.dumps(preservation,indent=2)+'\n')
(HERE/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({'entrypoint_episodes':summary['entrypoint_episodes_total'],'detailed_runs':summary['detailed_runs'],'protected_files':len(preservation),'focused_tests':1082}))
