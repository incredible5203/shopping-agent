# 다중 속성 최적화형

이 분류의 향후 갱신은 **`multi_optimizer.v1` 기초마이너**에서 출발합니다. 기준본은 [baselines/v1/agent.py](baselines/v1/agent.py)에 원래 바이트 그대로 보존했습니다. 선택한 코드의 Git commit은 `4be7bf0ee261759b2513196b6f79a5c7cce5b8c1`이고 SHA-256은 `346255585cab66a1287bafc30c9b7188cde4b6d108c8525d038abb7e9eed48a9`입니다.

현재 개발·제출 파일은 이 디렉터리의 `agent.py` 한 파일입니다. 92,883 UTF-8 bytes이며 안전 한도 900,000 bytes보다 작습니다. 상태는 `development_baseline`입니다. 기준본을 덮어쓰지 말고 공통 소스와 현재 개발 파일을 갱신하여 기준본과 비교합니다. [갱신 규칙](../../notes/development-baselines-ko.md)을 따릅니다.

- Destroyer: 조건·순위·근거 단계 분리
- C.RONALDO: 후보 회수 범위 보완
- 하드 조건 교집합 후 요청 순서 비교
- 단위 불명은 unknown
- Decimal 장바구니·쿠폰 계산
- 고정 색상·상품·단위 표 제거
- 4개 초기 표본과 비교 우선 큐

`registry.json`의 `development_baseline`은 실제 갱신 기초이고, `baseline_sources`는 역사적 winner 연구 출처입니다. 옛 코드 전체를 합친 파일이 아니라 검토한 원리를 독립적으로 재구현한 구현입니다. 고정 상품·속성·단위 사전, 경주/검증자/시간대별 분기는 포함하지 않습니다. 원래 성적이 이 새 구현의 성적을 의미하지 않습니다. 로컬 정적 검사와 오프라인 테스트는 서버의 표절·정책 심사를 보장하지 않습니다. 실제 practice 평가는 아직 하지 않았습니다.
