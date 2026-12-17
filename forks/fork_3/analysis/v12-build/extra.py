"""Check untracked fork versions beyond the tracked team manifest using the same definitions."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

ROOT=Path(__file__).resolve().parents[4]
lib=runpy.run_path(str(ROOT/'forks/fork_3/analysis/v0-build/team_overlap_public.py'))
tc, items = lib['tc'],lib['items']


def check(source):
    raw=source.read_bytes()
    assert __debug__ and len(raw)<900000
    mine=items(source)
    tracked=set(tc.other_forks(Path(__file__)))
    report={}
    for path in sorted((ROOT/'forks').glob('fork_*/agent_v*.py')):
        label=path.relative_to(ROOT).as_posix()
        if path.parent==Path(__file__).resolve().parents[2] or label in tracked:
            continue
        data=path.read_bytes()
        same=[a & b for a,b in zip(mine,items(path))]
        assert data==path.read_bytes()
        row=report[label]=dict(sha256=sha256(data).hexdigest(),shared=list(map(len,same)),public=[])
        tc.bf.use_line('fork_3')
        for original in [tc.bf.CONTROL,*sorted((ROOT/'winners').rglob('agent.py'))]:
            if not any(same):
                break
            before=list(map(len,same))
            try:
                public=items(original)
            except (SyntaxError,UnicodeDecodeError,ValueError):
                continue
            same=[a-b for a,b in zip(same,public)]
            if before!=list(map(len,same)):
                row['public'].append(dict(sha256=sha256(original.read_bytes()).hexdigest(),
                                          attributed=[n-len(b) for n,b in zip(before,same)]))
        row['remaining']=list(map(len,same))
        assert not any(same),label
    assert raw==source.read_bytes()
    print(json.dumps(dict(sha256=sha256(raw).hexdigest(),versions=report),indent=2))


if __name__=='__main__':
    check(Path(sys.argv[1]))
