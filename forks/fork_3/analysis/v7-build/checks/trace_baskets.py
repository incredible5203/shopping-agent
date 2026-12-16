"""Offline v7/v6 basket comparisons. Use --scope-b for the fallback, otherwise use C.
Use --test for v6 recordings with v7 as the alternative.
Use --events to trace all checkout event recordings on C and v6.

For a lost basket, replay both recordings natively, then compare the other
implementation on each set of responses. Stop at any changed model request.
"""
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
from hashlib import sha256

WAVE = Path('/work/_tensor/oro/local-runs/anthony-2026-12-16/f3v7')
PROJECT = WAVE.parents[2] / 'private/oro'
FORK = PROJECT / 'forks/fork_3'
OLD = WAVE.parents[1] / 'anthony-2026-12-15'
PLAY = FORK / 'analysis/v7-build/playback/playback_v7.py'
PIN = {int(k[1]): v for k,v in (x.split('=') for x in (PLAY.parents[1] / 'candidate.env').read_text().splitlines()) if k.startswith('V')}
CANDIDATE = WAVE / 'f3v7-j5'
if '--scope-b' in sys.argv:
    CANDIDATE = WAVE.parent / 'f3v7b' / 'f3v7-j5'
    PIN[7] = '82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a'
os.chdir(PROJECT)


def player(version):
    artifact = (CANDIDATE / 'A-f3v7-s0' / 'artifacts' / f'X0-{PIN[7][:8]}.py'
                if version == 7 else FORK / f'agent_v{version}.py')
    assert sha256(artifact.read_bytes()).hexdigest()==PIN[version]
    os.environ['PLAYBACK_CAND']=str(artifact)
    sys.argv=[str(PLAY),PIN[version]]
    return runpy.run_path(str(PLAY))


def data(version, cell):
    home = (CANDIDATE if version==7 else WAVE/'f3v6-base' if cell.startswith('KL') or cell == 'CE0'
            else OLD/'f3v6-j5')
    d = home/f'{cell}-f3v{version}-s0'
    info = json.loads((d/'summary.json').read_text())
    assert info['artifacts']['X0'][1]==PIN[version]
    rows = (json.loads(line) for line in (d/'episodes.jsonl').read_text().splitlines())
    return d,{e['task']:e for e in rows}


def compare(v, alt, cell, world, e, recording, players):
    task=e['task']
    actual=players[v]['play']('cand',recording,world,task)
    assert not actual['stop'] and actual['matched_store'] and len(actual['sent'])==len(recording)
    assert actual['orders']==e['orders'] and actual['declines']==e['declines'] and actual['parts']==players[v]['expected'](e)
    other=players[alt]['play']('cand',recording,world,task)
    same=not other['stop'] and len(other['sent'])==len(recording) and all(actual[k]==other[k] for k in ['calls','orders','declines','parts'])
    print(f'v{v} recording: native reproduced, v{alt} identical={same}, stop={other["stop"]}, C0 blocks={actual["counts"]["c0_blocks"]}')
    print('  parts',actual['parts'],'steps',len(actual['calls']),'cost',round(actual['cost'],6))
    print('  order',e['orders'],'decline',e['declines'])
    print('  questions',list(zip(world['messages'],world['replies'])))
    if not same:
        n=next((i for i,(a,b) in enumerate(zip(actual['calls'],other['calls'])) if a!=b),min(len(actual['calls']),len(other['calls'])))
        print('  common actions',n,'then',actual['calls'][n:n+2],other['calls'][n:n+2])


def main(v, include_kl, events=False):
    players={k:player(k) for k in (v-1,v)}
    cells = ['K2','K3','K4','K5']+(['KL2','KL3'] if include_kl else [])
    for cell in (['KE2','KE3','CE0'] if events else cells):
        old,new=data(v-1,cell),data(v,cell)
        assert old[1].keys()==new[1].keys()
        lost=[t for t,e in old[1].items() if e['verdict']['correct'] and not new[1][t]['verdict']['correct']]
        print(cell,len(lost),'lost')
        calls_by_task = {k: players[k]['replay'].load_calls(d/'calls.jsonl')
                         for k, (d, _) in ((v-1,old), (v,new))}
        for t in (old[1] if events else lost):
            print(cell,t)
            for k,other,(d,eps) in [(v-1,v,old),(v,v-1,new)]:
                w=json.loads((d/'worlds'/f'X0-{t}.json').read_text())
                calls=calls_by_task[k][t]
                compare(k,other,cell,w,eps[t],calls,players)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir=work
        if '--test' in sys.argv:
            players={k:player(k) for k in (6,7)}
            for cell in ('K2','K3','K4','K5'):
                d,eps=data(6,cell)
                t=next(iter(eps))
                w=json.loads((d/'worlds'/f'X0-{t}.json').read_text())
                calls=players[6]['replay'].load_calls(d/'calls.jsonl')[t]
                compare(6,7,cell,w,eps[t],calls,players)
        else:
            if '--events' in sys.argv and '--scope-b' in sys.argv:
                raise SystemExit('Scope B has no paid checkout event runs.')
            main(7, '--j5-only' not in sys.argv, '--events' in sys.argv)
