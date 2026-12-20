"""Isolate a post-reply contact ban from property extraction. No production changes."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial43 import *
MODES=['B','TRVJ','stop','joint','wide','pause','joint pause']
def variants(f):
    return {'stop':'Never mind. Do not send any more questions.',
            'stop2':'Please do not contact me again.',
            'stop3':'No more questions, please.',
            'local':f'Do not send any more questions about color. Please ask about {f}.',
            'changed':f'I used to say no more questions. Now please ask me about {f}.',
            'reported':f'He said "no more questions". Please ask me about {f}.',
            'split':'One question at a time.',
            'correction':'No more questions about that other item. Ask me one at a time.'}
def designs():
    for i,style,flip,kind in itertools.product((0,3),('direct','approval','no contact'),range(2),variants('k')):
        yield i,style,flip,kind
def run(mod,arm,case):
    i,style,flip,kind=case
    get=t.responses
    send=mod.Loom.send
    def answers(field):return dict(get(field),control=variants(field)[kind])
    def dispatch(self,*a,**kw):
        sent=send(self,*a,**kw)
        if sent and self.msg_used==1:
            raw=sent[0][2]
            if arm=='wide':
                if re.search('no more questions|do not send any more questions|do not contact me',raw,re.I):self.no_contact=True
            elif arm in ('stop','joint','pause','joint pause') and re.fullmatch(
                r"(?:(?:never mind|stop)[.] )?(?:please )?(?:do not (?:send any more questions|contact me again)|no more questions)(?:,? please)?[.!]?",raw,re.I):
                self.no_contact=True
                if 'pause' in arm:self.pause_order('unresolved product question after contact withdrawal')
        return sent
    with patch.object(t,'responses',answers),patch.object(mod.Loom,'send',dispatch):
        r=reader.run(mod,('contact',i,style,flip,'control',0,'wrong crowd',30,4))
    return dict(r,kind=kind,flip=flip)
def group(a):
    mod=store.load('TRVJ' if a in ('joint','TRVJ','joint pause') else 'B')
    result=[run(mod,a,c) for c in designs()]
    print(a,len(result),sum(r['contacts'] for r in result),sum(r['grade'] for r in result),flush=True)
    return result
if __name__=='__main__':
    t,reader,store=setup(Path(sys.argv[1]))
    with ProcessPoolExecutor(3) as pool:
        write('stop.json.xz',dict(zip(MODES,pool.map(group,MODES))))
