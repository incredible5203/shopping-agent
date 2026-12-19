"""New contrasting controls after the first combined source was measured."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core18 import *
import probes18

def run(code):
    a=ex.load(code)
    data={}
    for brand in ('A','Gallery Masters'):
        for label,case in {
            'same-code':('Run 1.75.','run 1.7','run 1.75','run',[2]),
            'already-exact':('Run 1.75.','run 1.75','run 1.7','run 1.75',[1]),
            'explicit-number':('Run 1.75.','run 1.8','run 1.75','1.75',[2]),
            'contradiction':('Run 1.75.','run 1.6','run 1.75','run 1.6',[2]),
            'none':('Run 1.75.','run','run 1.7','run',[]),
            'alternate':('Clay or granite.','clay','granite','clay or granite',[1,2]),
            'polite':('Please granite!','clay','granite','granite',[2]),
            'different':('Please granite!','clay','granite','clay',[2]),
            'only':('Only granite.','clay','granite','granite',[2]),
            'special':('Graphite 24.','graphite 24 / clay','graphite 24','graphite 24',[2]),
            'guard':('Avoid graphite.','graphite','graphite','graphite',[]),
            'missing':('Only granite.','clay','slate','granite',[]),
            'response':('Granite please.','clay','granite','granite',[2]),
            'unread':('Run 1.75.','run','run 1.75','run',[]),
            'restricted':('Run 1.75.','run','run 1.75','run',[]),
            'unknown':('Only unknown.','unknown','granite','unknown',[]),
            'cancelled':('Cancel please.','cancel','granite','cancel',[]),
        }.items():
            data[brand+'/'+label]=cases17.episode(a,'denied' if label=='restricted' else label,
                           case,brand,read=False if label=='unread' else 'full')
        for label,question,mode,valid in [
                ('question',['finish'],'reply',True),
                ('together',['finish','weight'],'bare',False),
                ('comma','For this item, what finish would you like?','answer',True),
                ('other','What weight would you like for this item?','bare',False),
                ('status','What finish would you like?','status',False),
                ('category','What finish for the cards and their envelope?','reply',True)]:
            data[brand+'/'+label]=probes18.ask(a,brand,'finish',question,mode=mode,target=valid)
    return normalize(dict(extra_stores=data))
