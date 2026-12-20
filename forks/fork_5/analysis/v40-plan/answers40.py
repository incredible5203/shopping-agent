"""Fix the extraction result. Measure scheduling and facts separately from live inference."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial40 import *
def split(need):
    f,_,v=need.partition(':')
    return ' '.join(f.lower().split()),' '.join(v.split())
def typed(need):
    f,v=split(need)
    if f=='length':
        m=re.fullmatch(r'(?:(at least|at most|no more than) )?(\d+) (mm|cm|m)( or more)?',v)
        if m and not (m[1] and m[4]):
            bound='min' if m[1]=='at least' or m[4] else 'max' if m[1] else 'exact'
            return f,bound,int(m[2])*{'mm':1,'cm':10,'m':1000}[m[3]]
    if f=='color' and v.isascii() and v.isalpha():return f,v.lower()
    return f,v
def run():
    rows=[]
    for field,previous,same,opposed in [
        ('color','black','BLACK','not black'),
        ('length','at least 2 m','200 cm or more','at most 2 m'),
        ('length','1 m','1000 mm','1000 cm'),
        ('connector','A to B','A to B','B to A'),
        ('size','M','M','m'),
        ('pack size','6 packs','6 packs','6 pieces'),
        ('style code','AB','AB','ab')]:
        old=field+': '+previous
        for kind,n,value,expected in [
            ('verbatim',1,old,'restate'),('other spelling',1,field.upper()+': '+same,'restate'),
            ('different value',1,field+': '+opposed,'different'),('other item',2,old,'unresolved'),
            ('other field',1,'pack '+field+': '+previous,'unresolved'),
            ('no extraction',1,'','unresolved')]:
            obj=sem.state()
            sem.step(obj,[field],previous,[(1,old)])
            # Reopen only this scheduling label. Keep the prior statement available.
            obj.done_labels.discard((1,m._words(field)))
            assert old in obj.items[0].told
            response='Could you repeat that?' if not value else 'My answer is '+value+'.'
            sem.step(obj,[field],response,[(n,value)] if value else [])
            x,y=split(old),split(value)
            bucket=lambda same:'unresolved' if n!=1 or not value or x[0]!=y[0] else 'restate' if same else 'different'
            rows.append(dict(field=field,first=old,case=kind,owner=n,next=value,expected=expected,
                literal=bucket(old==value),casefold=bucket(old.casefold()==value.casefold()),
                tokens=bucket(set(x[1].casefold().split())==set(y[1].casefold().split())),
                typed=bucket(typed(old)==typed(value)),retired=(1,m._words(field)) in obj.done_labels,
                kind=obj.reply_kind,current=str(obj.items[0].told),second=str(obj.items[1].told)))
    save('answers.csv',rows)
    print(Counter((z['expected'],z['kind']) for z in rows))
    for k in ('literal','casefold','tokens','typed'):
        print(k,Counter(z['expected'] for z in rows if z[k]!=z['expected']))
if __name__=='__main__':
    _,_,store=setup(Path(sys.argv[1]))
    with patch.object(sys,'argv',['semantic',sys.argv[1]]):
        import semantics as sem
    m=sem.m
    # Compare every original transition with the same scripted extraction on v39.
    def compare(name,records):
        with (Q/name).open() as f:
            assert [{k:str(v) for k,v in x.items()} for x in records]==list(csv.DictReader(f)),name
    with patch.object(sem,'write',compare):sem.run()
    run()
