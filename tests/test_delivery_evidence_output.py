"""New validation evidence must not overwrite an earlier successful report."""
import json
from pathlib import Path

import verify_strategy_delivery as verifier


def test_selected_report_retains_prior_evidence(tmp_path, monkeypatch):
    monkeypatch.setattr(verifier, "ROOT", tmp_path)
    prior = tmp_path / "notes/strategy-delivery-validation.json"
    prior.parent.mkdir()
    prior.write_bytes(b'{"historical": true}\n')
    monkeypatch.setattr(verifier, "REPORT", prior)
    monkeypatch.setattr(verifier, "verify", lambda: {"valid": True, "stats": {"scope": "fixture"}})
    selected = Path("notes/new-run/delivery-validation.json")
    assert verifier.main(selected) == 0
    assert json.loads((tmp_path / selected).read_text())["valid"] is True
    assert prior.read_bytes() == b'{"historical": true}\n'


def test_failed_validation_does_not_replace_selected_evidence(tmp_path, monkeypatch):
    monkeypatch.setattr(verifier, "ROOT", tmp_path)
    selected = tmp_path / "existing.json"
    selected.write_bytes(b'{"earlier_run": true}\n')
    def reject():
        raise verifier.ValidationError("fixture failure")
    monkeypatch.setattr(verifier, "verify", reject)
    assert verifier.main(selected) == 1
    assert selected.read_bytes() == b'{"earlier_run": true}\n'
