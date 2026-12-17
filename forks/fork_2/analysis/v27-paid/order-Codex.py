"""Present complete calls in dispatch order to readers that expect serial completion."""
from collections import defaultdict
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory


def dispatch(raw):
    groups = defaultdict(list)
    lines = raw.splitlines(keepends=True)
    for i, line in enumerate(lines):
        row = json.loads(line)
        number = row["call"]
        if not line.endswith(b"\n") or type(number) is not int:
            raise ValueError(f"Incomplete or unnumbered row {i+1}")
        groups[row["episode"]].append((i, number))
    differences = []
    ordered = lines.copy()
    for episode, records in groups.items():
        numbers = [n for i, n in records]
        if sorted(numbers) != list(range(1, len(records)+1)):
            raise ValueError(f"Missing or duplicate call in {episode}")
        for (i, n), (j, m) in zip(records, sorted(records, key=lambda x: x[1]), strict=True):
            if i != j:
                differences.append(dict(episode=episode, raw_row=i+1, received=n, expected=m))
                ordered[i] = lines[j]
    return b"".join(ordered), differences


@contextmanager
def view(base, name, pin=None):
    original = base / (name+"-v27-s0")
    raw = (original / "calls.jsonl").read_bytes()
    source = sha256(raw).hexdigest()
    if pin is not None and source != pin:
        raise ValueError(f"Changed raw log for {name}")
    ordered, moves = dispatch(raw)
    proof = dict(raw_sha256=source, dispatch_sha256=sha256(ordered).hexdigest(), moved_rows=moves)
    if not moves:
        yield base, proof
        return
    with TemporaryDirectory() as tmp:
        target = Path(tmp)/original.name
        target.mkdir()
        for child in original.iterdir():
            if child.name != "calls.jsonl":
                (target / child.name).symlink_to(child.resolve())
        (target / "calls.jsonl").write_bytes(ordered)
        yield Path(tmp), proof
