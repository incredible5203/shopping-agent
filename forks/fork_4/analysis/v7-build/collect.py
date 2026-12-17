"""Collect only verified aggregates after running the six isolated checks."""
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import revision as r

TESTS=('prefixes','panels','interactions','matrix','decisions','limits')


def collect(label):
    path=dict(zip(('source','distribution'),r.FILES))[label]
    assert __debug__ and r.revised().encode()==path.read_bytes()
    assert r.v.info(r.revised())['sha256']==r.PIN
    report=dict(file=str(path.relative_to(r.v.FORK)),**r.v.info(r.revised()))
    for name in TESTS:
        row=r.v.read(r.LAB/label/(name+'.json'))
        assert row['file']==label and row['test']==name and row['sha256']==r.PIN
        result=row['result']
        if name=='limits':
            assert not result['needs_review'] and result['sha256']==r.PIN
        else:
            assert result['equal_except_verified_file_identity']
        report[name]=result
    return report


def originality(report):
    """Keep the full scan digest and all gate results without other lines' file inventories."""
    team=report['team']
    assert report['sha256']==r.PIN and report['static_checks_pass']
    rows=team.pop('peers')
    assert len(rows)==team['distinct_peer_hashes']==len({x['sha256'] for x in rows})
    assert sum(len(x['files']) for x in rows)==team['comparisons']
    assert not any(x['beyond_reference_functions'] or x['beyond_reference_paragraphs'] for x in rows)
    team['peer_table_sha256']=sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
    return report


if __name__=='__main__':
    data=originality(json.load(sys.stdin)) if sys.argv[1]=='--originality' else collect(sys.argv[1])
    print(json.dumps(data,sort_keys=True,indent=2))
