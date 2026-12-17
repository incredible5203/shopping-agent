"""Reproduce the pre-installation solo check on the three original plan inputs."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent / "v30-plan"
FORK = HERE.parents[1]


def main():
    check = runpy.run_path(str(PLAN / "choice-check-Codex.py"))
    pins = json.loads((PLAN / "sources-Codex.json").read_bytes())["trials"]
    with TemporaryDirectory() as work:
        root = Path(work)
        for name in ("agent.py", "agent_v29.py", "dist/agent.py"):
            data = subprocess.check_output(["git", "show", "252e6d5f3:forks/fork_2/"+name], cwd=FORK)
            assert sha256(data).hexdigest() == pins["base"]["sha256"]
            target = root / name
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(data)
        # Preserve the three-file equality assertion in the historical reader.
        check["C"]["source"].__globals__["FORK"] = root
        result = check["main"]()
    assert result["arms"]["trial"]["sha256"] == pins["c"]["sha256"]
    encoded = json.dumps(result, indent=1) + "\n"
    assert encoded == (PLAN / "choice-check-Codex.json").read_text()
    print(encoded, end="")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    main()
