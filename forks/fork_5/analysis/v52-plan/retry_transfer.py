"""Independent transfer, module reuse and third-party-free scratch control checks."""
import json
from pathlib import Path
import tempfile
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import retry52 as r
import shared_replay as old
import shared_final as final


def run(lab,work,arm):
    api=r.c.final.s
    api.init(lab)
    with tempfile.TemporaryDirectory() as w:
        path=Path(w)/"temporary.py"
        path.write_text(r.trial(arm))
        m=api.h.load_agent(path,api.h.Clock(),None)
        rows=old.controls(path,m)
        assert rows==old.archived()
    with patch.object(final,"trial",r.trial):
        visits=final.visits(arm)
    result=dict(sha256=r.digest(r.trial(arm).encode()),n=len(rows),
                transfer=r.digest(json.dumps(rows,sort_keys=True,separators=(",",":")).encode()),visits=visits)
    work.mkdir(parents=True,exist_ok=True)
    (work/(arm+".json")).write_text(json.dumps(result,sort_keys=True))
    print(arm, sorted(visits),flush=True)


if __name__=="__main__":
    for arm in sys.argv[3:] or ("B","G"):
        run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(),arm)
