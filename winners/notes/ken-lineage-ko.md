# Ken 다승·코드 계보·기초마이너 검토

기준일은 2026-12-03이다. [기계 판독용 결과](../research/ken-lineage.json), [공개 API 응답](../research/ken-public/), [정확한 함수 AST 일치 결과](../research/ken-function-lineage.json)를 함께 보관한다. 원본 마이너 코드는 읽기와 `ast.parse`만 수행했으며 실행·import·수정하지 않았다. 아래의 **소스 관찰**과 **개선 가설**을 구별해야 한다. 성적과 코드가 함께 있다는 사실만으로 특정 기능이 우승의 원인임을 입증할 수는 없다.

## 1. Ken의 3연승을 어떻게 해석해야 하는가

보관된 227개 완료 race의 공식 `winner_agent_name` 빈도는 Bno8 4회, Loopler 4회이며 Ken은 3회다. 단, 이 이름별 빈도는 서로 다른 suite·날짜·시험 난도를 섞은 값이므로 종합 실력순위가 아니다. **현재 suite 160에서 Ken의 공식 3연승은 중요한 실적이지만 당일 raw 성적 1위 3회라는 뜻은 아니다.**

OpenAPI의 `RaceQualifierPublic.weighted_score` 설명은 “3-race pooled ('weighted') score across the current window.”다. `race_score`, `weighted_score`, `race_rank`, 각 `window` 항목의 `raw_score`·`rank`·`anchor`·`delta`를 별도로 보존해야 한다. `[top]` 응답에도 incumbent를 교체하기 위한 `challenge_threshold`와 `margin`이 별도 필드로 존재한다. `winner_score` 하나로 raw 최고 마이너나 개별 기능의 우수성을 판정하면 오판한다.

| suite 160 race | 공식 승자 | Ken raw | Ken의 당일 `window.rank` | Ken pooled | Ken 공식 `race_rank` | 당일 raw 최고 마이너 / raw |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 37 | Markkefir | 0.2389 | 21 | 0.2315 | 38 | hiro v19 / 0.2834 |
| 38 | Cahokia | 0.2333 | 4 | 0.2124 | 4 | COMET v3 / 0.2500 |
| 39 | Ken | 0.3167 | 5 | 0.3019 | 1 | Carmen / 0.3445 |
| 40 | Ken | 0.2000 | 30 | 0.2231 | 1 | Elon / 0.2334 |
| 41 | Ken | 0.2111 | 99 | 0.2360 | 1 | Egeskov / 0.2612 |
| 42 | REIGN | 0.0222 | 81 | 0.1051 | 147 | REIGN v2 / 0.4111 |

출처는 각 [race 37](../research/ken-public/race37-details.json), [38](../research/ken-public/race38-details.json), [39](../research/ken-public/race39-details.json), [40](../research/ken-public/race40-details.json), [41](../research/ken-public/race41-details.json), [42](../research/ken-public/race42-details.json)의 동일 qualifier 항목과 그 race 번호의 window 항목이다. 동점이 있을 때 임의로 다시 만든 순위 대신 API가 제공한 `window.rank`를 표시했다.

Race 39·40에서는 Ken의 pooled가 가장 높다. Race 41에서는 Isaac의 pooled가 0.2397, Chime이 0.2372로 Ken의 0.2360보다 높지만 공식 승자는 incumbent Ken이다. 이는 incumbent 교체 문턱이 있는 공개 top 정책과 일치한다. 개별 시점의 내부 판정 과정을 재현한 결과는 아니므로 정확한 문턱값을 역산해 단정하지는 않는다.

Ken의 race 37–41 평균 raw는 **0.2400**, 같은 기간 평균 `delta`는 **+0.01808**이다. Race 42까지 포함하면 평균 raw는 **0.2037**, 평균 delta는 **−0.00598**로 내려간다. 따라서 Ken은 최근 여러 race에서 경쟁력을 보였던 보강 대상이며, 12월 3일 세계까지 포함해 언제나 가장 강한 일반형이라고 보기는 어렵다. REIGN v2의 0.4111과 Ken의 0.0222는 **같은 race 42**의 비교이므로 서로 다른 race 최고점의 비교보다 유의미하다. 반대로 REIGN v2는 이 조사에서 같은 버전으로 확인되는 최신 race 관측이 1회라 장기 안정성까지 증명되지는 않는다.

## 2. 이름과 실제 버전 갱신을 분리한다

보관 manifest에서 대소문자를 무시한 정확한 이름 `Ken`은 아래 1개 버전이다. 같은 `agent_id` 또는 `miner_hotkey`를 사용하는 다른 이름·버전도 이 winner archive에는 없다.

- `agent_id`: `8803e040-a067-4e82-9214-65e34296d006`
- `agent_version_id`: `06b09b00-4a6a-7ea4-8000-24cdb7213321`
- `version_number`: **8**
- `miner_hotkey`: `5G4gL3HkEPB3fzMCk4q1W1iTQRCPKn3CKTM6UFt4deGoaBCg`
- 제출시각 원문: `2026-11-27T16:29:57.450023`
- 공개시각 원문: `2026-11-30T03:34:32.473747`
- 원본 크기: **621,844 bytes**
- SHA-256: `e4bb720f55c10c164c911ca8100e69f5e409c9e22b4e863c5cb3be9993137994`

Race 39·40·41의 공식 우승은 모두 **이 동일 버전**이다. 그 사이의 점수 변화는 코드 갱신의 증거가 아니다. 공식 race-winner 사건은 3건, emissions top 진입 사건은 1건, 서로 다른 공개 우승 소스는 1개다. 예선의 `latest_final_score: 0.85`도 race 점수와 다르다. 원문과 상태는 [Ken details](../research/ken-public/ken-details.json), [status](../research/ken-public/ken-status.json), [runs](../research/ken-public/ken-runs.json)에 보존했다.

공개 OpenAPI에는 `agent_id`로 v1–v7을 열거하는 공개 API가 없다. 버전목록은 인증이 필요한 `/v1/miner/agents/{agent_id}/versions` 경로에만 있다. 따라서 **v1→v8의 실제 변경 내역은 현재 공개자료로 복원할 수 없다.** 다른 이름에서 비슷한 코드를 찾았다는 이유로 Ken의 옛 버전이나 동일 운영자라고 선언해서는 안 된다.

보조적으로, race 상세에 Markkefir v1·v5·v7, REIGN v1·v2, Cahokia v1·v2·v3 등이 실제로 나타난다. 이것은 이름과 버전번호를 함께 관리해야 하는 이유다. 이 문서의 성적 비교에서 이름만 같은 서로 다른 버전의 성적을 하나의 코드 성능으로 합치지 않았다.

## 3. Ken의 실제 실행 구조와 참고할 만한 발전 방향

Ken은 [agent_main:10568](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L10568)이 `Cairn`을 만든다. [Cairn.run:6620](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L6620)은 요청을 분석하고 명시 조건·수량을 보정한 뒤 초기 검색, 부정조건 검색, director 반복, 최종 정리를 수행한다. 질문은 [turns:6672](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L6672)에서 `km_interview()`로 넘어간다. [km_engine:3279](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L3279)은 `KmAsk`의 필요한 초기상태를 주입한 다음 `Cairn`과 **같은 `__dict__`**를 사용하는 별도 객체를 만든다.

즉 `Cairn.interview`가 파일에 있어도 주 질문경로는 [KmAsk.interview:8724](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L8724)다. 주요 엔진은 Cairn 244개 메서드와 KmAsk 148개 메서드이며, 106개 메서드 이름이 겹친다. 기능 수를 단순히 합치면 같은 역할을 중복 계산하게 된다.

기존 공개 소스와의 정확한 AST 함수 해시를 비교하면 다음과 같다. 함수명·상수·변수명을 그대로 둔 비교이며, Ken의 549개 함수 정의 중 내용이 완전히 같은 정의를 중복 제거한 **514개 해시**를 분모로 삼았다.

| 비교 소스 | 제출일 원문 날짜 | Ken과 정확히 같은 함수 해시 수 | 이 수치의 해석 |
| --- | --- | ---: | --- |
| Cairn v2 | 2026-11-07 | 115 | 일부 공통 구현 확인 |
| Giyu v17 | 2026-11-08 | 192 | 이름을 보존한 비교에서 가장 큰 일치 |
| PIRATE v1 | 2026-11-12 | 187 | 다수의 공통 구현 확인 |
| SPIRIT v9 | 2026-11-19 | 177 | 다수의 공통 구현 확인 |
| Sarabande v1 | 2026-11-23 | 161 | 다수의 공통 구현 확인 |

이들 모두 Ken과 다른 `agent_id`·hotkey다. **이는 코드 계열의 유사성이지 운영자 계보가 아니다.** REIGN과 Markkefir처럼 이름을 바꾼 코드에서는 exact match가 0이어도 비슷한 설계가 있을 수 있다. 0을 독립개발의 증거로 해석하면 안 된다. `shared_lines`는 중첩 함수 구간이 겹칠 수 있어 순수 코드비율로 쓰지 않았다.

Ken의 Cairn 클래스와 기존 Cairn v2를 같은 메서드명으로 비교하면 80개는 동일하고 106개는 변경됐으며 58개는 Ken 쪽에 추가돼 있다. Giyu v17과 비교하면 126개 동일, 67개 변경, 51개 추가다. 이 비교는 Ken의 비공개 v1–v7 변화가 아니라 **공개된 두 소스 사이의 구현 차이**다.

### 기능별 강점과 우승 기여 가설

| 기능 | 실행되는 소스 근거 | 해결하려는 문제 | 우승 기여에 대해 말할 수 있는 범위 |
| --- | --- | --- | --- |
| 상품을 본 뒤 숨은 선호를 질문 | `ready_to_ask:3237`, `KmAsk.interview:8724`, `KmAsk.plan_lanes:9402`, `name_needs:9804` | 보유 속성에 맞는 질문, 아이템별 질문 예산, 상품명에 묻힌 조건 탐색 | 다중속성·숨은요구 경쟁에 적합한 구조다. 제거 비교가 없어 이 기능 때문에 3승했다고 확정할 수는 없다. |
| 검색의 ANY/ALL 및 정렬 관측 | `learn_words:2767`, `lone_store:2800`, `lone_probe:2895`, `more_pages:1811` | 단어를 늘릴수록 결과가 퍼지는 검색에서 희소 단어와 추가페이지 사용 | store에 맞춘 검색이라는 명확한 강점이나, 아래 질문엔진과의 충돌이 있다. |
| 부정조건 별도 탐색 | `not_x_pass:2681`, `check_negatives:3976` | “빨강 제외”, “다른 재질” 등을 긍정 키워드 검색만으로 처리하는 오류 | 단일속성 경쟁에도 필요한 범용 보강 후보다. 동의어·부재 판정은 별도 검증해야 한다. |
| 호환 조합의 총가격 비교 | `pair_fits:4352`, `screened:4364`, `cheaper_set:4392`, `fit_faults:4463` | 가장 싼 본체와 가장 싼 부품을 따로 골라 호환이 깨지는 문제 | 다중상품·호환성·가격 혼합 경쟁에서 가져올 가치가 큰 모듈이다. 탐색된 후보 범위 안의 개선이며 전역 최적을 증명하지 않는다. |
| 참조 제품과 연쇄 페이지 근거 | `start_clash:4922`, `walk_link:5078`, `support:5448`, `proof_hold:5467`, `slice_hold:5554` | 다른 제품 페이지가 진짜 속성값을 정하는 상황, 근거를 실제로 열어야 하는 절차 | 참조·근거·절차 우선 유형의 기능 공여자로 유용하다. store 고유 문장 패턴에 대한 과적합 여부를 점검해야 한다. |
| 변경·품절·예산 변동 처리 | `u1_repick:2124`, `u2_new_budget:2193`, `reread_offers:5363`, `KmAsk.take_note:9724` | 나중에 바뀐 조건·가격·재고에 맞춰 카트와 검색 갱신 | 동적 혼합 유형의 강점 후보다. 두 엔진의 메모·캐시가 한 상태를 쓰므로 통합회귀가 중요하다. |
| 최종 절차와 수량 보정 | `tail:1092`, `fix_counts:4687`, `run_calls:6195`, `finish:6557` | 승인 메시지, 수량, 마지막 종료 단계를 보존 | 모든 유형에서 공유할 안전장치의 후보지만 LLM 검토는 아래처럼 fail-open이다. |

## 4. Ken을 기초마이너로 쓸 때 먼저 고칠 부분

### P0. 검색전략은 주엔진과 질문엔진에 공통으로 적용해야 한다

**소스 관찰:** [Cairn.value_search:3463](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L3463)는 `lone_store()`일 때 단어별 검색 `lone_values()`로 분기한다. 하지만 실제 질문경로의 [KmAsk.interview:8748](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L8748)는 `self.value_search()`를 호출하며, 이때 메서드는 [KmAsk.value_search:8891](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L8891)다. 후자는 `lone_store` 분기가 없고 여러 요구값을 `' '.join(words)`로 합친다.

**위험:** 주엔진이 ANY 검색이라고 학습해도 인터뷰 후 재검색은 긴 질의를 사용한다. 희소한 요구값 하나로 줄일 수 있는 결과를 다시 넓히고 질문으로 알아낸 핵심 조건을 놓칠 수 있다. 기능 두 개를 합칠 때 생기는 구체적인 전략 충돌이다.

**보강:** query builder를 하나로 만들고 모든 검색 생산자가 동일한 tool·mode별 search profile을 받아야 한다. 단어 집합의 수와 count 차이만으로 전역 ANY를 확정하지 말고 표본수·count cap·구조필터·관련도/가격/ID 정렬을 따로 기록한다. 정확한 단어쌍 비교가 없는 도구는 unknown으로 둔다. 다른 범주·다른 mode의 검색은 별도 상태를 유지한다.

### P0. 검색에서 못 찾았다는 이유로 고객 요구를 지우면 안 된다

**소스 관찰:** [KmAsk.value_search:8962](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L8962)는 해당 종류의 결과가 없고 관측한 상품에서도 단어를 찾지 못하면 `item.told`에서 그 요구를 제거한다. 뒤이어 “no usable value; it is not a requirement”라고 요약한다. `whole`은 현재 시행한 질의와 보이는 paging의 범위에 대한 값이며 전체 store 완전탐색의 증명이 아니다.

**위험:** 숨은 선호 질문에서 받은 정확한 필수값이 희소하거나, 검색이 그 필드를 색인하지 않거나, category 추정이 잘못됐으면 요구 자체가 사라질 수 있다. 명시 조건 보존보다 검색결과에 과적합하는 동작이다.

**보강:** 요구마다 `source=shopper|explicit_request|inferred_name`, 정확한 인용, hard/soft, revision을 둔다. 결과 미발견은 unresolved/infeasible 후보 상태만 만들고 요구는 지우지 않는다. 고객의 철회나 명시적 정정만 삭제 근거로 허용한다. 상품명에서 추정한 `name_needs`도 추론이라는 사실을 보존한다.

### P0. 공유 캐시가 복구정책을 무력화한다

**소스 관찰:** [Cairn.read_shape:1728](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L1728)는 추론 전에 `shapes[name] = None`을 기록하고, 이후 키가 있으면 즉시 반환한다. [KmAsk.read_shape:8367](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L8367)는 두 번 실패 후에만 None을 확정하는 정책을 갖지만 공유 `__dict__`의 기존 None을 먼저 반환하므로 주엔진의 1회 실패를 복구하지 못한다.

**보강:** 성공 스키마와 retryable failure를 별도 타입으로 표현하고 tool+mode+response signature 범위로 캐시한다. 새 응답이 들어오면 재시도 가능성을 남긴다. 한 행만 있는 결과도 결정적 파서와 독립 메타데이터로 읽을 수 있어야 한다.

### P0. 카테고리·예산·숫자에는 의미와 단위를 보존해야 한다

**소스 관찰:** [category_key:1553](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L1553)와 [KmAsk.category_key:8195](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L8195)는 짧은 문자열 컬럼을 열거형 겹침과 **낮은 고유값 수**로 고른다. enum 겹침이 0이어도 반환할 수 있어 currency·seller·stock 같은 상수 메타데이터가 category가 될 수 있다. [KmAsk.other_unit:10474](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L10474)는 관측 가격 3개 이상이 전부 예산의 10배를 넘으면 단위 차이라고 추정하고 가격부적합을 완화한다.

**보강:** 공통 메타데이터를 상품군 근거로 쓰지 않는다. 실제 상품 몇 개에서 경로·의미·분산·schema 설명을 함께 보고 family confidence와 unknown/mixed를 유지한다. 고객 예산과 상품의 currency, amount, unit/pack basis를 별도로 파싱한다. 가격이 높다는 이유만으로 예산 제한을 무시하지 않는다. 경계값·범위·단위변환은 의미가 보존되는 결정적 비교로 분리한다.

### P1. 최종 검토는 pass/fail/unknown으로 나눠야 한다

**소스 관찰:** [check_key:4725](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L4725)는 ID 목록과 version만 사용하고 수량은 빠진다. [check_cart:4728](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L4728)는 검토 전에 `checked.add(key)`를 수행한다. 응답이 없거나 `ok is not False`이면 차단 사유를 반환하지 않는다. `verdicts`는 빈 응답에 False여도 일반 종료 경로가 항상 이를 통과조건으로 사용하는 것은 아니다.

**보강:** affirmative typed pass가 있을 때만 성공검토 캐시에 넣는다. 키에는 수량·요구 revision·가격/재고 revision·참조근거 hash를 포함한다. unknown은 결정적 검증과 필요한 부분 재확인으로 처리하고 성공으로 읽지 않는다.

### P1. 최신 성능하락은 도메인 과적합과 API 실패를 따로 조사한다

| race | 포함된 validator run 수 | inference 실패 / 총수 | 비율 |
| --- | ---: | ---: | ---: |
| 37 | 2 | 24 / 3,056 | 0.79% |
| 38 | 2 | 8 / 3,304 | 0.24% |
| 39 | 2 | 12 / 3,520 | 0.34% |
| 40 | 2 | 51 / 4,157 | 1.23% |
| 41 | 2 | 30 / 3,876 | 0.77% |
| 42 | 2 | 376 / 4,237 | 8.87% |

이는 [실제 공개 runs 응답](../research/ken-public/ken-runs.json)의 `inference_failure_count` / `inference_total` 합계다. Race 42의 두 validator 성적은 모두 0.0222다. API 실패 증가와 성능하락이 함께 보이지만, 이 자료만으로 실패 원인이나 복구했을 때의 점수는 알 수 없다. 고정 모델·시간·비용상수와 두 엔진의 retry 정책이 영향을 줬는지는 별도의 오류응답·재생 실험이 필요하다. 타임아웃, 허용모델 부재, 잘못된 응답을 unknown으로 기록하고 남은 실행시간·종료 reserve 내에서 복구하도록 보강한다.

## 5. 분류별 기초와 합칠 기능의 권고

Ken의 whole-file을 모든 분류에 복사하는 것은 권하지 않는다. 최신 공정 비교와 분류별 표본 성적을 기초선 선정의 1차 근거로 삼고, Ken에서는 필요한 모듈을 가져온다. 특히 최근 한 race의 고득점도 “모든 기능 유형에서 최고”라는 뜻은 아니다.

| 경쟁형의 기능 우선도 | Ken의 역할 | 결합할 보강 | 분리해야 할 정책 |
| --- | --- | --- | --- |
| 단일속성·빠른 최저가/최댓값 | 경량 후보 생성·부정조건·정확한 정렬/가격 관측 공여 | money/units, cap precision, 완전탐색 여부, 싼 후보 재검색 | 숨은 선호 전수질문, 긴 참조탐색은 필요할 때만 켠다. |
| 다중속성·숨은 요구 | `KmAsk`의 아이템별 질문계획을 우선 공여 | 요구 provenance, 질문 정보량, 희소필수속성, unknown 유지 | 상품에서 못 본 값을 삭제하거나 흔한 속성만 질문하는 정책은 제거한다. |
| 호환성·참조·절차 혼합 | `pair_fits`, `cheaper_set`, 참조 근거와 승인 reserve를 우선 공여 | 관계그래프, 전체 조합비용, 열린 근거증명, 절차 ledger | 단어겹침만으로 호환성을 확정하거나 가격탐색으로 승인단계를 잠식하지 않는다. |
| 재고·가격·요구 변경 혼합 | 새 note→revision→재검색이라는 흐름 공여 | 사건별 무효화, freshness, 안전한 카트 대체, 재승인 | 변화가 없는 부분까지 전부 다시 탐색하거나 이전 승인을 새 카트 승인으로 재사용하지 않는다. |

공통으로 합칠 것은 schema normalization, 근거·요구 ledger, store profile, schema에 맞춘 호출, 예산·종료 reserve다. 전략을 나눌 것은 질문 투입량, 검색 완전성의 요구 수준, 호환/참조 그래프의 활성화, live-offer 갱신빈도다. 초기 3–5개의 **서로 다른 유용한 상품**을 예산에 맞춰 관찰해 프로필을 세우되, category와 hidden needs가 아직 불명확하면 일반형을 유지하고 새 증거로 다시 분기한다. profile은 요구를 만들거나 삭제하지 않는다.

**크기 주의:** Ken 원본 자체가 621,844 bytes다. 다른 809,366-byte winner 전체와 합치는 식의 구현은 제출 크기 문제뿐 아니라 겹치는 메서드·retry·캐시·질문정책 충돌을 늘린다. 원본은 그대로 보존하고, 우리 제출물은 필요한 공통 코어+해당 전략으로 별도 생성한다. 실제 backend가 검사하는 **UTF-8 byte 수와 적용 한도**를 확인해 제출 직전 fail-fast gate를 두어야 하며, 줄 수나 압축파일 크기로 대체하면 안 된다.

## 6. 다음 검증에서 필요한 판정

분류마다 동일한 새 세계와 설정에서 기초형과 보강형을 비교하고, Ken 질문계획만 추가, 공통 검색profile만 추가, strict 요구보존만 추가, 관계조합만 추가하는 식으로 기능을 하나씩 제거/추가해야 한다. 특히 ANY/ALL/unknown, 상수 currency 옆 category, 희소 숨은 조건, 질문 후 값 미발견, 한 번 실패한 schema 추론의 복구, 소수 가격·단위, 양만 바뀐 카트, 승인이 필요한 동적 변경을 교차 검증한다. 이 조합 검증이 통과하기 전에는 “기능이 많아서 더 강함” 또는 “3승 Ken이므로 안전함”으로 승격하지 않는다.
