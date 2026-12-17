"""Build the isolated checkout experiment from a pinned file or the v10 builder."""
import argparse
from contextlib import redirect_stdout
from hashlib import sha256
import io
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
PARENT = "08e45cd77673df6c7346e851d49646bc128a0877ed8e131e78b76752f1809dcb"
STAGES = {
    "space": (), "neutral": (), "A": ("bill",), "B": ("bill", "limits"),
    "C": ("bill", "limits", "consent"), "T": ("terminal",),
    "core": ("bill", "limits", "consent", "terminal"),
}
for name, extra in (("evidence", ("recovery",)), ("schedule", ("schedule",)),
                    ("checkout", ("recovery", "schedule"))):
    STAGES[name] = STAGES["core"] + extra


def verify(name, source):
    data = source.encode('utf-8')
    print(name, len(data), sha256(data).hexdigest(), flush=True)
    assert len(data) < 900000
    compile(source, name, 'exec')


def build(stage, parent=None):
    if parent is None:
        builder = runpy.run_path(str(HERE.parent / 'v10-build/build.py'))
        with redirect_stdout(io.StringIO()):
            src = builder['build']('checkout')
    else:
        src = parent.read_bytes().decode('utf-8')
    assert sha256(src.encode()).hexdigest() == PARENT
    verify("v10", src)
    steps = ('space',) if stage == 'space' else ('space', 'cleanup', *STAGES[stage])
    for step in steps:
        src = runpy.run_path(str(HERE / (step + '.py')))['patch'](src)
        verify(step, src)
    if stage == "checkout":
        src = runpy.run_path(str(HERE / "shared.py"))["patch"](src)
        verify("shared", src)
    return src


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('output', type=Path)
    arg.add_argument('--parent', type=Path)
    arg.add_argument('--stage', choices=STAGES, default='checkout')
    args = arg.parse_args()
    output = args.output.resolve()
    assert not output.is_relative_to(HERE.parents[1])
    data = build(args.stage, args.parent).encode()
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.open('xb') as stream:
        stream.write(data)
