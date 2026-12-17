"""Measure reachable overlap with historical ridge artifacts, without loading wallets."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

root=Path(__file__).resolve().parents[3]
fork=root/'forks/fork_4'
sys.path.insert(0,str(fork/'analysis/v1-build'))
import originality as audit


def features(raw):
    # The fork-only inheritance audit assumes Heron, which other lines lack.
    # It does not feed reachability or shingles.
    with patch.object(audit,'conflicts',return_value=set()):
        _,_,live,_,words,structure=audit.inspect_source(raw)
    fp=audit.fingerprints(audit.tree_for(raw))
    return structure,words,set(fp['functions']),set(fp['paragraphs']),len(live)


def compare():
    source=(fork/'agent_v11.py').read_bytes()
    a,p,f,t,n=features(source)
    _,_,public,paragraphs,_=features((fork/'agent_v0.py').read_bytes())
    summary=dict(sha256=sha256(source).hexdigest(),reachable=n,rows=[])
    others=[(label,audit.team.git_bytes(commit,path)) for label,commit,path in audit.team.SUBMITTED]
    for version in (0,5):
        others.append((f'hot1 fork_3 v{version}',(root/f'forks/fork_3/agent_v{version}.py').read_bytes()))
    for label,raw in others:
        b,q,g,u,m=features(raw)
        summary['rows'].append(dict(peer=label,sha256=sha256(raw).hexdigest(),reachable=m,
            structure=audit.ratio(len(a&b),len(a|b)),candidate_contained=audit.ratio(len(a&b),len(a)),
            peer_contained=audit.ratio(len(a&b),len(b)),prompt=audit.ratio(len(p&q),len(p|q)),
            functions=len(f&g),paragraphs=len(t&u),additional_functions=len((f&g)-public),
            additional_paragraphs=len((t&u)-paragraphs)))
    return summary


if __name__=='__main__':
    print(json.dumps(compare(),indent=2,sort_keys=True))
