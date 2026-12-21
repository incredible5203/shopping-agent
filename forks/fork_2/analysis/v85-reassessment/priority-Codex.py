"""Cross-tabulate the two published validators for each task. No scorer reconstruction."""
from pathlib import Path
from collections import Counter, defaultdict
import csv, json

R=Path('winners/research')
A=R/'race60-Codex_train/adaptation'
C=R/'race60-Codex_jasmine/episodes_jasmine.csv'
def read(p):
    with p.open() as f:return list(csv.DictReader(f))

def report():
    evidence=json.loads((A/'results-Codex_train.json').read_bytes())['matches']
    tasks={r['task']:r for r in read(A/'boundary-Codex_train.csv')}
    group=defaultdict(Counter)
    examples=defaultdict(list)
    train=[r for r in read(C) if r['agent']=='train']
    assert len(tasks)==90 and len(train)==180
    for r in train:
        key=r['task']+'/'+r['validator']
        t=tasks[r['task']]
        path=t['store']+('/frequent' if int(t['field_242'])>=121 else '/other')
        if r['outcome']=='pass':k='success'
        elif r['end']=='declined':
            if key in evidence:k='matched'
            elif int(r['adds']):k='other_cart'
            elif int(r['asks']):k='asked_only'
            else:k='no_question'
        else:k=r['outcome']
        s=group[path]
        s[k]+=1
        if k in ('no_question','matched'):
            if r['notice']=='False':s[k+'_without_notice']+=1
            if int(t['train_2'])==1:s[k+'_sibling_success']+=1
            if any(m['common'] and m['same_total'] for m in evidence.get(key,())):s[k+'_same_validator_total']+=1
            examples[path+'/'+k].append(key)
    assert sum(c['success'] for c in group.values())==29
    assert sum(c['matched'] for c in group.values())==16
    assert sum(c['no_question']+c['matched'] for k,c in group.items() if k.endswith('/frequent'))==23
    for k,v in group.items():
        v['attempts']=sum(2 for t in tasks.values() if t['store']==k[0] and (int(t['field_242'])>=121)==k.endswith('/frequent'))
        assert sum(v[n] for n in v if n!='attempts' and not n.endswith(('_without_notice','_sibling_success','_same_validator_total')))==v['attempts']
    return dict(by_store=group,targets={k:sorted(v)for k,v in examples.items()})
if __name__=='__main__':
    assert __debug__
    print(json.dumps(report(),sort_keys=True,indent=1))
