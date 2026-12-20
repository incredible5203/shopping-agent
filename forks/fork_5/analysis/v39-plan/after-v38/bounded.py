"""Alternative to an unbounded prefix match. Only build ephemeral local sources."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import variants39 as base
prior=base.trial
def trial(arm):
    if arm=='K':
        w=trial('W')
        start=w.index('            if (not apart and len(labels)>1')
        stop=w.index('            fitted,text=self.compose(number,labels,apart)',start)
        lines=w[start:stop].splitlines(keepends=True)
        return w[:start]+''.join(x[2*((len(x)-len(x.lstrip())-12)//4):] for x in lines)+w[stop:]
    if arm=='W':return strict(trial('U'))
    if arm!='U':return prior(arm)
    s=prior('T')
    start=s.index('                    keys=re.findall(',s.index('    def next_question('))
    stop=s.index('            fitted,text=self.compose(number,labels,apart)',start)
    s=s[:start]+r'''                    keys=re.findall(r"(?:^|[.!?:] )(?:(?:please )?ask me (?:about |for )(?:my |the )?([a-z]+(?: [a-z]+){0,3}?)|(?:see |find out |i haven't said )?(?:what|which) ([a-z]+(?: [a-z]+){0,3}) i (?:want|prefer|need)(?: (?:on|for) the [a-z]+)?[,]? (?:so )?ask me)(?: first| before (?:you (?:choose|order|buy)|choosing|ordering|buying))?(?:[.!?]|$)",q)
                    if len(keys)==1 and not re.search(r"\b(?:and|or)\b",keys[0][0] or keys[0][1]):
                        hit=[x for x in labels if re.search(r'\b'+re.escape(_words(x))+r'\b',q)]
                        if len(hit)==1 and _words(hit[0])==(keys[0][0] or keys[0][1]) and not self.told_about(number,hit[0]):labels=hit
'''+s[stop:]
    return base.sub(s,'rather|without asking|only if','rather|without asking|only if|ignore|including|include|same (?:question|message)|as part|check with|correction|example|disregard|cannot|mustn.t|plus|along with|no questions|no contact|no messages')
def strict(s):
    s=base.sub(s,'                    keys=re.findall(r"(?:^|[.!?:] ', '                    rule=re.compile(r"(?:^|[.!?:] ')
    s=base.sub(s,'(?:[.!?]|$)",q)\n                    if len(keys)==1',r"""(?:[.!?]|$)")
                    keys=rule.findall(q)
                    rest=rule.sub('.',q)
                    if len(keys)==1 and not re.search(r"[?;]|\b(?:ask|tell|find out|check|preference|please|question|too|also|clarify|contact|whether|which|what)\b",rest) and all(re.match(r" *(?:i(?:'m|'ve| need| want| am)|buy|choose|order|if|finish|you have|my budget)\b",v) for v in rest.split('.') if v.strip())""")
    return s
if __name__=='__main__':
    s=trial('K')
    compile(s,'<agent>','exec')
    print(len(s.encode()),base.sha(s.encode()))
