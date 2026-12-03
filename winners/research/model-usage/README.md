# Archived miner model-usage evidence

See the [comparison and Ken summary](../../notes/miner-model-usage.md).
This evidence describes available source in the December 3, 2026 archive,
not an exhaustive account history or a live deployment inventory.

- [Ken analysis](ken-audit.md), [machine-readable Ken evidence](ken-audit.json).
- [Selected miners](selected-miners-audit.json): actual model-selection paths,
  request controls, source excerpts and line numbers for nine versions/eight
  names, excluding the separately audited Ken.
- [Static scanner](scan_models.py) and [full literal inventory](literal-model-inventory.json):
  333 available versions, verified source hashes and AST-only extraction.
- [Evidence manifest](manifest.json): exact input, output and summary hashes.

Run only the research scanner, from `private/oro`:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 winners/research/model-usage/scan_models.py
```

It parses source as data and never imports or executes an archived agent.
Rerunning updates its own inventory timestamp. Literal frequencies alone do
not establish actual routing; use the manual audits for the selected paths.
Unknown, missing or rejected thinking controls are not proof of disabled
provider reasoning. Source identifiers do not verify current availability
or prices. No inference, network request, practice run or submission occurred.

All original source files, source manifests, frozen bases and current
submission candidates remain unchanged. Candidate behavior and model choice
were not updated by this research.
