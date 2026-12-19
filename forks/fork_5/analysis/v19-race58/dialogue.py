from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import *
from surface import CORPUS
import csv,io
WORDS=re.compile(r'\b(?:simpler|at a time|separately|one by one|split (?:them|those|these) up|slow down)\b',re.I)
def rows():
    ids={r['url'].split('/')[-2]:r['agent'] for r in csv.DictReader((RACE/'episodes.csv').read_text().splitlines())}
    for n in range(52,59):
        path=RACE/'feedback.jsonl.xz' if n==58 else CORPUS/f'source/race{n}.jsonl.xz'
        with lzma.open(path,'rt') as f:
            for line in f:
                x=json.loads(line)
                b=x if n==58 else x['body']
                eid=b['episode_result_id']
                who=ids[eid] if n==58 else 'leader'
                if n==58 and who not in ('SPAIN','train','fork4','jasmine'):continue
                turns=[s for s in b['interaction'] if s.get('shopper_message')]
                for i,s in enumerate(turns):
                    hit=WORDS.search(s['shopper_message'])
                    if not hit:continue
                    after=turns[i+1] if i+1<len(turns) else {}
                    nxt=after.get('message') or ''
                    yield [n,who,b['family'],b['task_id'],eid,s['step_index'],hit[0].lower(),len(turns)-i-1,
                           int('?' in nxt),int(bool(re.search(r'\b(?:amount|total|cost)\b',nxt,re.I))),b['termination_code'],int(b['passed'])]
def render():
    buf=io.StringIO()
    out=csv.writer(buf,lineterminator='\n')
    out.writerow('race who family task episode step marker later_replies next_question_mark next_amount_word ending passed'.split())
    data=list(rows())
    out.writerows(data)
    for k in ('leader','SPAIN','train','fork4','jasmine'):
        r=[v for v in data if v[1]==k]
        print(k,len(r),len(set(v[4] for v in r)),sum(v[7]==0 for v in r),sum(v[9] for v in r),sum(v[11] for v in r))
    return buf.getvalue()
if __name__=='__main__':
    text=render()
    path=HERE/'dialogue.csv'
    if sys.argv[1:]==['--record']:path.write_text(text)
    assert path.read_text()==text
