"""Static source triage for additional released raw-score leaders."""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from analyze_winners import analyze


def build_index(manifest):
    lines = ["# 공개 원점수 최상위 소스 색인", "",
             "완료 경주 227개의 공개 `race_score` 최댓값을 동점 모두 포함해 수집했다. 폐기된 제출은 제외했다. API에 기록된 pooled/incumbent winner와 별도다. 277개 버전 중 122개는 원래 archive에 있고 152개는 추가 확보했으며 3개는 미공개다.", "",
             "소스 노트는 조건부 정적 분석이며 모든 코드의 수동 검토를 뜻하지 않는다. [기능별 수동 분석](notes/competition-strategy-taxonomy-ko.md), [Ken 검토](notes/ken-lineage-ko.md), [정확한 manifest](research/raw-leader-source-manifest.json)를 함께 본다. 동일 버전의 반복 등장과 실제 소스 갱신을 구분한다.", "",
             "| 이름 / 버전 | 정확한 버전 ID | 원점수 동점 1위 경주 | 소스 | 약점 분석 |", "|---|---|---|---|---|"]
    for row in manifest["records"]:
        identity = row["identity"]
        name = str(identity["agent_name"]).replace("|", "\\|").replace("\n", " ")
        races = ", ".join(f"{race['suite_id']}/{race['race_number']}" for race in row["races"])
        if row["status"] in {"downloaded", "original_archive"}:
            path = row["source_path"]
            review = str(Path(path).with_name("analysis.md"))
            source_link, review_link = f"[원본]({path})", f"[노트]({review})"
        else:
            source_link, review_link = "공개 API 미배포 (404)", "분석 불가 — 코드 없음"
        lines.append(f"| {name} v{identity.get('version_number', '?')} | `{row['agent_version_id']}` | {races} | {source_link} | {review_link} |")
    (ROOT / "RAW_LEADERS.md").write_text("\n".join(lines) + "\n")


def main():
    manifest = json.loads((ROOT / "research/raw-leader-source-manifest.json").read_text())
    assert manifest["complete"]
    results = []
    for row in manifest["records"]:
        if row["status"] == "downloaded":
            folder = ROOT / "research/raw-leaders" / row["agent_version_id"]
            record = {**row.get("metadata", {}), "agent_version_id": row["agent_version_id"], "agent_name": row["identity"]["agent_name"], "races": row["races"], "top_events": [], "review_scope": "raw_score_leaders"}
            review = analyze(record, folder)
            results.append({"agent_version_id": row["agent_version_id"], "findings": len(review["findings"]), "review": str((folder / "analysis.md").relative_to(ROOT))})
    report = {"raw_leader_versions": manifest["expected_versions"], "statuses": dict(Counter(r["status"] for r in manifest["records"])), "additional_sources_reviewed": len(results), "scope": "Conditional static triage; specific manual reviews are linked separately. No archived agent executed.", "reviews": results}
    (ROOT / "research/raw-leader-review-summary.json").write_text(json.dumps(report, indent=2)+"\n")
    build_index(manifest)
    print(json.dumps({k:v for k,v in report.items() if k != "reviews"}))


if __name__ == "__main__":
    main()
