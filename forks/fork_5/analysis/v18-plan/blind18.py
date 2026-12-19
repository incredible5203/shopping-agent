"""Last independent store variations after pinning the proposed source digest."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core18 import *
import probes18

def run(code):
    assert sha(code.encode()) in (SHA,'2320605e06ba780c5973c0854fb6ee658b9f10753edcb4106da8449649ee57bc')
    a=ex.load(code)
    rows={}
    for tag in ('match','wrong','price','stock','wrong-category','no-read','denied','reverse','precision','partial'):
        raw,x,y,value='Cut 5.25.','cut','cut 5.25','cut'
        if tag=='wrong':y='cut 5.2'
        if tag=='precision':x='cut 5.250'
        if tag=='reverse':x,y='cut 5.25','cut'
        if tag=='partial':x='cut 5.25 and sky'
        target=[1] if tag=='reverse' else [2] if tag in ('match','precision','partial') else []
        change={'price':'expensive','wrong-category':'shelf','stock':'stock'}.get(tag)
        rows[tag]=cases17.episode(a,tag,(raw,x,y,value,target),'Silver Paper' if tag in ('match','stock','denied') else 'D',
                                  change=change,read=False if tag=='no-read' else 'full')
    for tag,raw,mode,question,valid in (
        ('respectful','Please mauve.','answer',['finish'],True),
        ('punctuation','Mauve','reply','Of these cards, which finish is best?',True),
        ('real-pair','Mauve','bare',['finish','weight'],False),
        ('failed','Mauve','error',['finish'],False),
        ('case','MAUVE!','answer',['finish'],True),
        ('wrapped','Mauve','nested',['finish'],True)):
        rows[tag]=probes18.ask(a,'Design Press','finish',question,raw=raw,mode=mode,target=valid)
    return normalize(dict(confirmation=rows))
