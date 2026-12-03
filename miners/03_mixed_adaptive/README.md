# 혼합 적응형

이 분류의 향후 갱신은 **`mixed_adaptive.v1` 기초마이너**에서 출발합니다. 기준본은 [baselines/v1/agent.py](baselines/v1/agent.py)에 원래 바이트 그대로 보존했습니다. 선택한 코드의 Git commit은 `4be7bf0ee261759b2513196b6f79a5c7cce5b8c1`이고 SHA-256은 `2af0783f7972c7d6c8656bcd920c967adc3f88debb20acae9e965e6ca1dd8d73`입니다.

현재 개발·제출 파일은 이 디렉터리의 `agent.py` 한 파일입니다. 131,652 UTF-8 bytes이며 안전 한도 900,000 bytes보다 작습니다. 상태는 `development_candidate`입니다. 기준본을 덮어쓰지 말고 공통 소스와 현재 개발 파일을 갱신하여 기준본과 비교합니다. [갱신 규칙](../../notes/development-baselines-ko.md)을 따릅니다.

- REIGN: 현재 세계의 검색·변경·최종 점검
- Ken: 질문 계획·부정 조건·호환 및 참조 요구
- 요구·절차·장바구니 revision 분리
- 최신 증거만 stale 상태 해제
- 수량 변경 뒤 승인 재요구
- 질문 및 종료 예산의 의존관계 예약
- 5개 초기 표본과 변경·질문 우선 큐
- 실제 관측 속성 키·요청 힌트·품목 간 질문 배분과 답변 출처 원장
- 필수 승인 예산을 보존하는 단일 속성 질문
- 현재 가격·수량별 eligible/excluded/pending 후보 분리
- 선언된 최종 비용의 정확한 장바구니·revision 결합 및 낡은 검색 가격 복원 차단

child의 숨은 요구 검출 우월성은 아직 입증되지 않았습니다. 이번 후보는 [공개 근거와 코드 검토](../../winners/notes/child-hidden-needs-ko.md)에서 확인한 질문 절차를 독립적으로 보강한 실험 후보이며, 원본의 학습 계수는 사용하지 않습니다. [세부 요구·통합 수량·가격 대책](../../notes/competition-requirements-and-variants-ko.md)을 함께 봅니다.

`registry.json`의 `development_baseline`은 실제 갱신 기초이고, `baseline_sources`는 역사적 winner 연구 출처이며 `feature_sources`는 추가 기능 검토 출처입니다. 옛 코드 전체를 합친 파일이 아니라 검토한 원리를 독립적으로 재구현한 구현입니다. 고정 상품·속성·단위 사전, 경주/검증자/시간대별 분기는 포함하지 않습니다. 원래 성적이 이 새 구현의 성적을 의미하지 않습니다. 로컬 정적 검사와 오프라인 테스트는 서버의 표절·정책 심사를 보장하지 않습니다. 실제 practice 평가는 아직 하지 않았습니다.
