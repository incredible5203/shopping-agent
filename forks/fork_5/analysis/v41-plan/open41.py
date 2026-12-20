"""Test a strong competing intervention under the stored-answer selector, including combined behavior."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
import reader41 as reader
from reader41 import driver
from trial41 import *
def variant(a):
    if a not in ('F','FY'):return trial(a)
    k=sub(trial('D'),'if len(keys)==1 and not re.search(r"[?;]',
          'if len(keys)==1 and (not pair or plain(rest)) and not re.search(r"[?;]')
    if a=='F':return k
    first,last='    def next_question(','    def lane_pick('
    s=trial('Y')
    s=sub(s,s[s.index(first):s.index(last)],k[k.index(first):k.index(last)])
    i,j=s.index('class Ending:'),s.index('class _Pending:')
    adjusted=s[:i]+re.sub('^        ','      ',s[i:j],flags=re.M)+s[j:]
    assert ast.dump(ast.parse(adjusted))==ast.dump(ast.parse(s))
    return adjusted
def designs():
    for i,case in enumerate(driver.designs()):
        if case[0] in ('reader','transfer','new replies','missing under pressure','duty reader'):yield str(i),case
    for i,case in enumerate(itertools.product(('direct','preference'),(0,1),('plain','first','tolerant','named'),
                                        (10,12,13,16,19,30),(4,15))):
        style,flip,reply,steps,latency=case
        yield 'further-'+str(i),('other need',3,style,flip,reply,1,'good',steps,latency)
def group(arm):
    src=variant(arm)
    assert len(src.encode())+89<900000
    m=driver.store.load(arm)
    rs={i:reader.run(m,case) for i,case in designs()}
    print(arm,len(src.encode()),len(rs),Counter((r['reader'],r['grade']) for r in rs.values()),flush=True)
    return dict(bytes=len(src.encode()),sha256=sha(src.encode()),rows=rs)
if __name__=='__main__':
    driver.scope,driver.store=setup(Path(sys.argv[1]))
    driver.h=driver.scope.h
    driver.store.trial=variant
    labels=['B','Y','D','F','FY']
    with ProcessPoolExecutor(4) as pool:
        out=dict(zip(labels,pool.map(group,labels)))
    write('opening.json.xz',out)
