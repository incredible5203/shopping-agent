# 혼합 적응형

이 분류의 향후 갱신은 **`mixed_adaptive.v1` 기초마이너**에서 출발합니다. 기준본은 [baselines/v1/agent.py](baselines/v1/agent.py)에 원래 바이트 그대로 보존했습니다. 선택한 코드의 Git commit은 `4be7bf0ee261759b2513196b6f79a5c7cce5b8c1`이고 SHA-256은 `2af0783f7972c7d6c8656bcd920c967adc3f88debb20acae9e965e6ca1dd8d73`입니다.

현재 개발·제출 파일은 이 디렉터리의 `agent.py` 한 파일입니다. 92,882 UTF-8 bytes이며 안전 한도 900,000 bytes보다 작습니다. 상태는 `development_baseline`입니다. 기준본을 덮어쓰지 말고 공통 소스와 현재 개발 파일을 갱신하여 기준본과 비교합니다. [갱신 규칙](../../notes/development-baselines-ko.md)을 따릅니다.

- REIGN: 현재 세계의 검색·변경·최종 점검
- Ken: 질문 계획·부정 조건·호환 및 참조 요구
- 요구·절차·장바구니 revision 분리
- 최신 증거만 stale 상태 해제
- 수량 변경 뒤 승인 재요구
- 질문 및 종료 예산의 의존관계 예약
- 5개 초기 표본과 변경·질문 우선 큐

`registry.json`의 `development_baseline`은 실제 갱신 기초이고, `baseline_sources`는 역사적 winner 연구 출처입니다. 옛 코드 전체를 합친 파일이 아니라 검토한 원리를 독립적으로 재구현한 구현입니다. 고정 상품·속성·단위 사전, 경주/검증자/시간대별 분기는 포함하지 않습니다. 원래 성적이 이 새 구현의 성적을 의미하지 않습니다. 로컬 정적 검사와 오프라인 테스트는 서버의 표절·정책 심사를 보장하지 않습니다. 실제 practice 평가는 아직 하지 않았습니다.
