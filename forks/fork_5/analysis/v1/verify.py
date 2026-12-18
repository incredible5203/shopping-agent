"""Reproduce the v1 offline checks and check frozen provenance."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
ROOT=FORK.parents[1]
sys.path[:0]=[str(HERE),str(ROOT/"forks/fork_1")]
import build_fork as builder

def read(name):
    return json.loads((HERE/name).read_bytes())

def verify(frozen,raw):
    builder.use_line("fork_5")
    path=FORK/("agent_v1.py" if frozen else "agent.py")
    src=path.read_bytes()
    text=src.decode("utf-8")
    sha=hashlib.sha256(src).hexdigest()
    assert len(src)<900000
    tree=ast.parse(text)
    assert not builder.security(tree)+builder.dunder_strings(tree)+builder.identities(text)+builder.explanatory_text(text)
    assert not builder.new_identity(tree)[0]
    gate=read("build.json")
    assert gate["ok"] and gate["artifact_bytes"]==len(src) and gate["artifact_sha256"]==sha
    audit=read("audit.json")
    assert audit["sha256"]==sha==read("checks.json")["sha256"]
    assert audit["reference"]==hashlib.sha256((FORK/"agent_v0.py").read_bytes()).hexdigest()
    assert not any(audit[k] for k in ("changes_unreachable","newly_dead","new_matches","unparsed"))
    assert not read("observations.json")["unmatched_shapes"]
    if frozen:
        version=read("../../agent_v1.json")
        assert version["version"]==1 and version["artifact"]["sha256"]==version["source"]["sha256"]==sha
        assert version["gates"]["ok"] and version["artifact"]["bytes"]==len(src)
        for file in ("agent.py","dist/agent.py"):
            ref=version["build_commit"]+":forks/fork_5/"+file
            assert subprocess.check_output(["git","show",ref],cwd=ROOT)==src
        for md in [FORK/"README.md",HERE/"README.md"]:
            for link in re.findall(r'\]\(([^)#]+)',md.read_text()):
                if not link.startswith("https://"):
                    assert (md.parent/link).is_file(),link
    else:
        assert src==(FORK/"dist/agent.py").read_bytes()
    args=[sys.executable,"-IB",str(HERE/"check.py"),"--verify"]
    if frozen:
        args.append("--frozen")
    subprocess.run(args,cwd=ROOT,check=True)
    if raw:
        args=[sys.executable,"-IB",str(HERE/"observations.py")]
        if frozen:
            args.append("--frozen")
        assert subprocess.check_output(args,cwd=ROOT)==(HERE/"observations.json").read_bytes()
    print("Verified",path.name,len(src),sha)

if __name__=="__main__":
    assert __debug__
    parser=argparse.ArgumentParser()
    parser.add_argument("--raw",action="store_true")
    parser.add_argument("--working",action="store_true")
    args=parser.parse_args()
    verify(not args.working,args.raw)
