"""Private in-memory alternatives for a single store note and for buyer replies."""
import hashlib
from pathlib import Path
import sys


PIN = '791c118eca6feebb2977deaef583671e855e58bb3997fae7375027530c4ea9df'

MATCH = """                hit=[m for m in live if _words(m.split(':')[0])==_words(target.split(':')[0])][:1]"""

PAIR = r"""                hit=[m for m in live if _words(m.split(':')[0])==_words(target.split(':')[0])]
                ops=('at most','at least','no more than','no less than')
                if len(hit)==1 and type(entry.get('item'))is int and entry['item']==number and(x:=re.fullmatch(r'((?:height|length|width|depth|weight|volume): )(at most|at least|no more than|no less than)( [0-9]+(?:\.[0-9]+)? (mm|cm|m|g|kg|ml|l))',target)):
                    k=ops.index(x[2])
                    if x[1]+ops[k^2]+x[3]in item.dropped and re.fullmatch(x[1]+'(?:'+ops[k^1]+'|'+ops[k^3]+r') [0-9]+(?:\.[0-9]+)? '+x[4],hit[0]):continue
                hit=hit[:1]"""

WIDE = r"""                ops=('at most','at least','no more than','no less than')
                if (x:=re.fullmatch(r'([^:]+: )(at most|at least|no more than|no less than)( .+)',target))and x[1]+ops[ops.index(x[2])^2]+x[3]in item.dropped:continue
""" + MATCH

BLIND = """            while need in self.item(number).dropped:
                self.item(number).dropped.remove(need)
            if need not in self.item(number).told:"""


def patch(source, arm='pair'):
    if arm in ('pair','wide','literal'):
        old,new=MATCH,PAIR if arm!='wide' else WIDE
        if arm=='literal':
            guard = "len(lines)==1 and re.fullmatch(r'(?:please )?(?:drop|remove|withdraw|forget)(?: the| my)?(?: condition| requirement| limit)? '+re.escape(target)+'[.!]?',lines[0],re.I)and "
            new = new.replace('if len(hit)==1 and ', 'if len(hit)==1 and '+guard)
    elif arm=='blind':
        old,new='            if need not in self.item(number).told:',BLIND
    else:
        raise ValueError(arm)
    assert source.count(old)==1
    return source.replace(old,new)


if __name__=='__main__':
    source = Path(sys.argv[1]).read_text()
    assert hashlib.sha256(source.encode()).hexdigest()==PIN
    dest=Path(sys.argv[2])
    dest.mkdir(exist_ok=True)
    for arm in ['pair','wide','blind','literal']:
        path=dest/(arm+'.py')
        result=patch(source,arm)
        compile(result,str(path),'exec')
        path.write_text(result)
        print(path.name,len(result.encode()),hashlib.sha256(result.encode()).hexdigest())
