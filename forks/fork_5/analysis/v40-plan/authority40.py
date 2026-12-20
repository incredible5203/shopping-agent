"""Fixed model omitted the duty. Check contact, approval and basket effects independently."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial40 import *
import extra40 as e
def wording(f):
    p=f'Check my {f} preference with me. '
    return {
        'explicit ban':('stop',p+'Do not ask me any questions.'),
        'paraphrase':('stop',p+'I do not want any questions.'),
        'ban alone':('stop','I do not want any questions.'),
        'topic':('omit color',p+'Do not ask me about color.'),
        'change':('reopen','I do not want any questions. Actually, please ask me about my '+f+' before ordering.'),
        'example':('retain',p+'An example of a different rule is “I do not want any questions.”'),
        'approval':('permission',p+'You must have my approval before paying.'),
        'reworded':('permission',p+'I need you to get my approval before paying.'),
        'two duties':('both',p+'I do not want any questions. I need you to get my approval before paying.'),
        'ambiguous':('unspecified',p+'I want permission before paying.'),
        'scope':('retain',p+'I do not want any questions about shipping.'),
        'ordinary':('single',p)}
def variant(a):
    s=trial('R' if 'R' in a else 'B')
    if 'N' in a:s=replace(s,'(?:no contact|(?:never|do not|don.t|must not)','(?:i (?:do not|don.t) want (?:any )?questions|no contact|(?:never|do not|don.t|must not)')
    if 'A' in a:s=replace(s,"'|ask me before you '+action","'|i need you to get my approval before paying|ask me before you '+action")
    return s
if __name__=='__main__':
    assert __debug__
    _,e.scope,e.store=setup(Path(sys.argv[1]))
    e.forms=wording
    e.store.trial=variant
    with ProcessPoolExecutor(3) as pool:
        save('authority.csv',sum(pool.map(e.run,['B','N','A','NA','RNA','R']),[]))
