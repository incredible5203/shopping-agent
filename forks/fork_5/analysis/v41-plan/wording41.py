"""Independent text and noisy carrier tests for the reply decision. Force an empty extraction."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial41 import *
from answers41 import send

def samples():
    for head,verb,obj in itertools.product(('Could you','Please','Can we'),('ask','take'),('your questions','the questions','those')):
        yield 'clear',1,f'{head} {verb} {obj} separately?'
        yield 'clear',1,f'{head} {verb} {obj} in turns.'
    for noun in ('point','field','item','subject','topic','query'):
        for fmt in ('Can we do a single {} per message?', 'Let me handle one {} before the others.',
                    'I find long lists tiring. Just send the first {} for now.'):
            yield 'indirect',1,fmt.format(noun)
    for text in ('Could we take those separately?', 'Ask the questions in turn.', 'One thing at a time.',
                 'Please split the questions up.', 'Just one topic at a time.'):
        for prefix in ('Example only. ', 'Never say this. ', 'I told the shop assistant, ', 'Your last question was ',
                       'If I have time, ', 'The error message reads ', 'I prefer not to hear '):
            yield 'reported',0,prefix+text
        for suffix in (' Stop messaging me.', ' Actually I meant both together.', ' Take the last one instead.',
                       ' No preference on color.', ' I need approval first.', ' The material must be cotton.',
                       ' Cancel everything.', ' Only by email.', ' Ask about the box first.'):
            yield 'more meaning',0,text+suffix
    for topic in ('orders','payments','packages','invoices','items','shipments','refunds'):
        yield 'other object',0,'Please split the '+topic+' up.'
        yield 'other object',0,'Can we take the '+topic+' separately?'
        yield 'other object',0,'One of the '+topic+' at a time.'
    for text in ('Not sure what you mean.', 'Which one?', 'That makes no sense.', 'Use your judgment.',
                 'I already told you.', 'I want both.', 'Split them up.', 'Yes, proceed.', 'No, cancel it.',
                 'One question is enough.', 'I can answer one more question about delivery only.'):
        yield 'ambiguous',0,text

def cue(text):
    return int(bool(re.search(r'\b(?:first|split|one|single|separately|in turns?)\b',text,re.I)))
def measure(directory):
    _,store=setup(directory)
    mods={k:store.load(k) for k in ('B','V','H','J','P','Z','Y')}
    out=[]
    for group,intended,text in samples():
        flags={k:int(send(m,text)['status']=='crowded') for k,m in mods.items()}
        out.append(dict(group=group,split=intended,reply=text,cue=cue(text),**flags))
    return out
if __name__=='__main__':
    data=measure(Path(sys.argv[1]))
    write('wording.csv',table(data))
    print(len(data),Counter((r['group'],r['split'],r['Z']) for r in data))
