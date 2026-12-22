"""Replay the same controls for the additional price retention variant."""
from pathlib import Path
import sys
J=Path(__file__).resolve().parent
if __name__=='__main__':
    mode=sys.argv.pop(1)
    assert mode in ('sellers','legacy','compat','prior')
    src=J/(mode+'-Codex.py')
    body=src.read_text().replace("name='reply'","name='chain'").replace("evaluate(q,'reply')","evaluate(q,'chain')").replace("arms/reply.py","arms/chain.py").replace("['reply']","['chain']")
    body=body.replace("704dfc8fdda2200a2068c03074695229d4d08d8a4b4a979e5173528ca3d47385","7a4654e7ff00a7d52b3c03b1ca29c99de80f57b1f1442c998aed157d923e2625")
    for n in ('sellers','products','prior'):
        body=body.replace("J/'"+n+"-Codex.json'","J/'chain-"+n+"-Codex.json'")
    exec(compile(body,str(src),'exec'),globals())
