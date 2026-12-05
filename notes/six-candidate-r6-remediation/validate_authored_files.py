"""Check syntax and local links in this repair's authored files."""
from __future__ import annotations

import ast
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def main():
    paths = [ROOT / "notes/six-candidate-r6-remediation.md", ROOT / "AGENTS.md",
             ROOT / "prepare_miners.py", ROOT / "prepare_six_miners.py"]
    paths += [p for p in OUT.rglob("*") if p.is_file()]
    paths += [p for p in (ROOT / "implementations").glob("*/*")
              if p.name in {"agent.py", "alternate.py", "README.md", "ALTERNATE.md"}]
    paths += [ROOT / "tests" / name for name in
              ("test_single_r6_remediation.py", "test_multi_r6_remediation.py",
               "test_mixed_r6_remediation.py")]
    counts = {"python": 0, "json": 0, "markdown_local_links": 0}
    violations = []
    for path in sorted(set(paths)):
        if path.suffix == ".py":
            ast.parse(path.read_text(), filename=str(path))
            counts["python"] += 1
        elif path.suffix == ".json":
            json.loads(path.read_bytes())
            counts["json"] += 1
        elif path.suffix == ".md" and (path.is_relative_to(OUT) or path.name == "six-candidate-r6-remediation.md"):
            text = path.read_text()
            # Code samples may contain Markdown-like regexes or metavariables.
            text = re.sub(r"```.*?```", "", text, flags=re.S)
            for target in re.findall(r"\[[^\]\n]+\]\(([^)\n]+)\)", text):
                target = target.split("#", 1)[0].strip("<>")
                if not target or re.match(r"[a-zA-Z][\w+.-]*:", target):
                    continue
                counts["markdown_local_links"] += 1
                if not (path.parent / target).exists():
                    violations.append({"path": str(path.relative_to(ROOT)), "missing_target": target})
    report = {"valid": not violations, **counts, "violations": violations,
              "scope": "Authored Python/JSON syntax and new remediation Markdown local links; historical documents remain unchanged."}
    (OUT / "authored-files-validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    assert not violations


if __name__ == "__main__":
    main()
