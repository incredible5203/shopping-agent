# child v4의 숨은 요구 질문 기능 검증

**판정:** child에는 실제 관측 속성으로 질문 순서를 정하고, 상품별로 질문을 배분하며, 답변을 요구 목록과 재검색에 연결하는 구체적인 구조가 있다. 이 구조는 **선별적인 실험 모듈의 설계 근거**로 쓸 가치가 있다. 그러나 공개자료로 “숨은 요구 탐지율이 Ken·REIGN보다 높다”거나 “31개 계수 덕분에 1등했다”고 입증할 수는 없다. **공개 전체 성적, 질문으로 받은 응답, 숨은 요구가 있는 task에 대한 조건부 탐지율은 별개다.**

[전체 결과 JSON](../research/child-hidden-needs.json), [공개 원자료](../research/child-public/), [180개 feedback 수집 상태](../research/child-public/feedback-collection.json)를 보관했다. 코드 원본은 읽기·AST 정적 검토만 했고 실행·import·수정하지 않았다. 공개 응답의 `detail_released: true`인 에피소드만 수집했으며, 공개되지 않은 query나 평가자의 숨은 상태를 복원하지 않았다.

## 1. 정확한 버전과 실제 성적

- 이름: **child**, API 버전 **4**.
- agent_id: `590ac862-0ba5-4752-aaa0-8d294a385b5e`.
- agent_version_id: `06b04862-d027-72e3-8000-e940138627b3`.
- [원본 source](../research/raw-leaders/06b04862-d027-72e3-8000-e940138627b3/agent.py): **325,342 bytes**, 5,364행.
- SHA-256: `b4261eed9381afbdbf7db3f58e88300ebbea701e5bd0e53c9dd1e670c1d5e74c`.
- [metadata](../research/raw-leaders/06b04862-d027-72e3-8000-e940138627b3/metadata.json)의 `latest_final_score: 0.9333`은 예선 기록이다. 예선은 30개 task를 두 validator가 평가한 값이며 race 33의 숨은 요구 탐지율이 아니다.

동일 [suite 160 race 33](../research/child-public/race33-details.json)에서 공개된 비교는 다음과 같다.

| 버전 | 당일 raw | 당일 `window.rank` | pooled | 공식 `race_rank` |
| --- | ---: | ---: | ---: | ---: |
| **child v4** | **0.1445** | **1** | 0.1010 | 2 |
| Ken 이름의 v5 (`06b01d66-2941-7ea6-8000-433778781c6e`) | 0.1000 | 20 | 0.0999 | 3 |
| 공식 승자 K.MBAPPE v33 | 0.0889 | 33 | 0.1036 | 1 |

child는 이 race의 raw 선두였지만 공식 incumbent 승자는 K.MBAPPE다. Ken 비교대상도 보관해 분석했던 **v8이 아니라 이 race의 v5**다. REIGN 이름의 qualifier는 이 race에 없으므로 REIGN과 같은 조건에서 비교했다고 말할 수 없다. 다른 이름·버전의 source나 점수를 섞어 숨은 요구 성능순위를 만들지 않는다.

[공개 runs](../research/child-public/runs.json)에는 child의 race 34 validator 점수 0.2667·0.3333도 있다. 이들은 다른 세계에서의 전체 점수이며 숨은 요구 조건부 성과나 특정 모듈의 효과를 분리해 주지 않는다.

## 2. 공개된 180개 에피소드가 보여 주는 것

Race 33의 서로 다른 task는 **90개**, validator 관측은 **180개**다. 두 run은 각각 14/90·12/90을 통과했다. 총 **26 pass, 154 fail**이며 같은 task가 두 번 모두 통과한 것은 12개, 두 번 모두 실패한 것은 76개, 결과가 갈린 것은 2개다. 공개 점수 0.1556·0.1333과 race에 기록된 0.1445를 원문 그대로 보존했다.

| 공개 evaluator 실패 범주 | 관측 수 |
| --- | ---: |
| `process_requirement_missed` | 67 |
| `request_not_met` | 66 |
| `did_not_finish` | 16 |
| `not_the_best_option` | 5 |
| `needs_not_found` | **0** |

**`needs_not_found = 0`은 탐지율 100%가 아니다.** 모든 180 feedback의 `query`는 null이고 task 가족은 `world`뿐이다. 숨은 요구의 유무·개수·정답 속성·충분한 탐지 기회가 있었는지에 대한 전체 라벨과 분모가 공개되지 않았다. 표시된 실패 범주 하나만으로 다른 요구 누락까지 없었다고 판정할 수도 없다. 따라서 JSON의 숨은 요구 조건부 탐지 **분자·분모·비율은 모두 null**로 남겼다.

실제로는 180개 모두에서 `What … would you like for …?` 형태의 속성질문이 관찰됐고, 이 템플릿 호출은 **536회**였다. `userSay` 전체 호출은 624회다. 이 수는 질문 활동량이며 정확한 숨은 요구 발견 수가 아니다. `Which …` 묶음질문 템플릿은 이 race에서 0회여서 묶음질문 거절 후 전환 분기의 성능도 이 자료로 측정할 수 없다.

질문에 구체적인 조건이 돌아온 실제 사례는 있다.

- [소재 질문 후 cotton 응답](../research/child-public/feedback/68390ddf-8b81-45ac-a434-b8f09f4f5b5c.json): 최종 pass.
- [planter style 질문 후 wall-mounted 응답](../research/child-public/feedback/c8a8c5fa-fb75-41e9-9d85-bbae84f9847d.json): 최종 pass.
- [frame shape 질문 후 aviator 응답](../research/child-public/feedback/06e992f3-3cb8-435f-8f1d-0098467ea35c.json): 최종 `process_requirement_missed`.
- [pattern이 다른 상품 페이지를 참조하는 응답](../research/child-public/feedback/23f48bc2-2df4-4b0d-ac16-03a012173ca9.json): 최종 pass.

이 사례들은 실제 속성질문·응답과 최종 결과를 확인하는 근거다. 원래 요청이 공개되지 않아 그 조건이 처음부터 명시돼 있었는지, 완전한 숨은 요구 중 몇 개를 알아냈는지는 확정할 수 없다. 질문으로 조건을 받아도 절차·검색·카트가 틀리면 전체 task는 실패할 수 있다.

16개의 미완료 중 15개는 공개 `end_reason: budget_exhausted`이고 한 개는 `agent_stopped`다. 15개는 `_miner_inference_key_exhausted: true`가 기록된 validator run에 속한다. 이는 비용·종료 여유를 함께 검증해야 한다는 실제 근거이며, 31-feature 질문점수기만으로 전체 성적을 설명하면 안 되는 이유다.

## 3. 실제로 연결되는 질문 경로

실효 정적 경로는 [agent_main:5347](../research/raw-leaders/06b04862-d027-72e3-8000-e940138627b3/agent.py#L5347) → `Kyo.run:5253` → `work:5288` → `ready_to_ask:2589` → [interview:2687](../research/raw-leaders/06b04862-d027-72e3-8000-e940138627b3/agent.py#L2687) → `plan_message:3258` → `plan_labels:3261` → `plan_all:3164` → [hn_rank_all:3092](../research/raw-leaders/06b04862-d027-72e3-8000-e940138627b3/agent.py#L3092) → [_hn_order:553](../research/raw-leaders/06b04862-d027-72e3-8000-e940138627b3/agent.py#L553)다. 여러 구현이 덮어쓰는 class stack이나 Ken의 공유 `__dict__` 질문엔진 구조는 아니다.

`ready_to_ask`는 상품 수의 3배+1개 상세를 읽었거나 일정 step에 도달했을 때 질문을 시작한다. cart/buy/decline을 먼저 제안해도 아직 질문하지 않았고 여유가 있으면 `work`가 인터뷰를 끼워 넣는다. 실제 인터뷰에는 메시지 여유, 남은 step, `CLOSING + QUESTION_TIME`보다 많은 시간이 필요하다. 따라서 “초기에 언제나 몇 개를 읽고 곧바로 질문한다”는 보장은 아니다.

| 구조 | 소스 관찰 | 재사용 가치와 한계 |
| --- | --- | --- |
| 실제 상품별 속성 표 | [hn_records:3072](../research/raw-leaders/06b04862-d027-72e3-8000-e940138627b3/agent.py#L3072), `key_table:1742` | 열린 상품의 fact block을 item/category별로 모은다. 고정 상품별 속성목록을 요구하지 않는 장점이 있다. 잘못 추정한 category나 유사 키 병합은 다른 속성을 섞을 수 있다. |
| 일반 feature + LLM 순위 | `RANK_PLAN:505`, `_hn_order:553` | coverage, 고유값 수, entropy, 상수·숫자·긴 값·묶음값 비중, 요청어 겹침, LLM 순위·story 표시 등 **31개 feature**를 사용한다. feature 종류는 상품별 고정 속성표가 아니다. 그러나 HN_W/MU/SD의 학습자료·정답·방법·독립검증 근거는 확인되지 않았다. |
| 요청 story와 관측 키 연결 | [read_hints:2646](../research/raw-leaders/06b04862-d027-72e3-8000-e940138627b3/agent.py#L2646) | 관측 키를 고르고 요청문의 3단어 이상 인용이 실제로 있는지 확인한다. 다만 `STORY_POINTERS=False`, `MODEL_ITEMS=1`, `HINT_ITEMS=3`이므로 이 별도 helper는 **2-item task에서만** 활성화된다. 모든 task에서 인용 검증을 하는 것은 아니다. |
| 질문의 상품별 배분 | `interview:2694–2819` | 상품별 읽힌 속성량, main/story item, 질문횟수와 발견 여부를 써서 순서를 정한다. 복수 item은 `BASKET_ALONE=True`로 한 속성씩 묻는다. 아래의 발견 후 starvation 위험은 별도 보강해야 한다. |
| 답변 거절에 따른 형식 변경 | `interview:2778–2793`, `settle_list:2873` | 묶음질문을 거절하면 `lists_off=True`로 바꾸고 미답변 키를 재시도 목록에 넣는다. 이번 race의 실제 묶음질문 표본이 없어 효과는 미측정이다. |
| 답변→요구→재검색 | [stated_needs:3433](../research/raw-leaders/06b04862-d027-72e3-8000-e940138627b3/agent.py#L3433), `take_heard:3466`, [value_search:2958](../research/raw-leaders/06b04862-d027-72e3-8000-e940138627b3/agent.py#L2958) | 새 요구를 item별 told 목록에 넣고 version을 갱신해 재검색한다. child의 이 검색 경로는 미발견만으로 told를 삭제하지 않는다. 다만 답변값·철회 근거를 엄격한 원문 인용으로 보증하는 구조는 부족하다. |

`hn_rank_all`은 모델이 정한 story 순위와 generic feature를 결합한다. 한 item에서는 모델 상위 제안 중 최대 두 가지 서로 다른 속성군을 앞에 둘 수 있고, 복수 item에서는 같은 override를 사용하지 않는다. 또한 `cov_cat == cov_task`, `ent_cat == ent_task`는 이 소스에서 같은 표본으로 계산된다. 이미 조건을 만족하는 후보 집합에 별도로 조건화한 정보량이 아니다. 계수의 정밀한 소수점은 검증된 학습의 증거가 아니다.

## 4. 안전하게 가져올 부분과 가져오지 않을 부분

1. **관측 키를 그대로 근거와 함께 관리한다.** 상품을 몇 개 읽고 실제 key/path·값·소유 item·source를 질문 후보로 만든다는 원리는 유용하다. 표본의 coverage/entropy는 질문 우선순위 보조자료로 쓸 수 있다. 하지만 property 경로를 줄이거나 비슷한 이름·같은 표본값만으로 합치면 안 된다. 희소한 compatibility·안전 조건을 저빈도라는 이유로 제거하지 않는다.

2. **상품별 질문 ledger를 둔다.** 무엇을 물었는지, 어느 질문에 응답했는지, no preference인지, 형식 거절인지, 해석실패인지 구분한다. child처럼 “이 item에서 하나 찾음”만으로 계속 후순위로 밀면, 한 item에 두 숨은 요구가 있고 다른 item에는 없을 때 두 번째 요구가 굶을 수 있다. 미해결 속성의 정보·위험·남은 예산도 배분에 반영해야 한다.

3. **한 번에 하나를 요구한 실제 답변에 적응한다.** 형식 거절은 요구가 없다는 뜻이 아니다. 질문 묶음에서 첫 속성만 답했다면 나머지를 미응답으로 남긴다. child의 `settle_list`는 단일 item에서 묶은 이름 전부를 asked로 표시할 수 있어 그대로 복사하지 않는다.

4. **질문 추정과 고객 요구를 분리한다.** 높은 순위의 속성은 물어볼 후보이지 새 hard requirement가 아니다. no preference·빈 응답·해석실패를 구별하고, 답변의 실제 값과 명시 철회에 출처·인용을 요구한다. `stated_needs`는 주로 property가 답변/질문/관측 키에 있는지를 검사하므로 값까지 입증하는 검증을 대체하지 못한다. `take_heard`의 drop 역시 별도 인용 검증 없이 적용될 수 있다.

5. **필수 절차와 선택 재시도 예산을 구분한다.** source의 `ok_spare`는 기본 승인 reserve 위에 더한 선택 재승인 여유이며, `free_ok_spare`는 그 추가분만 돌려준다. 필수 승인 예산 전체를 가져오는 코드라고 단정하지 않는다. 독립 구현은 필수 메시지·절차별 비용과 선택 재시도 reserve를 따로 계산하고, 실제 사용량·최종 종료 여유·inference 잔액까지 함께 예약해야 한다.

6. **31개 고정 계수와 구시험 가정을 옮기지 않는다.** 임의 고정 property 표가 없는 generic feature 원리는 참고하되 계수·평균·분산·질문 폭을 새 환경의 검증 없이 승계하지 않는다. category 추정, 긴 값/묶음값의 감점, 문자열 기반 twin 판정도 실제 의미를 보존하는지 확인한다. source의 `read_request:1084`는 단일 item의 요청 수량이 1이 아니면 1로 강제하는 별도 결함도 있다. 질문 모듈을 가져오면서 이 수량 동작이나 unresolved reference를 무시하라는 정책까지 가져오면 안 된다.

## 5. 통합 판단과 필요한 검증

현재 정당화되는 통합은 **관측 키에 근거한 질문 후보, 상품별 응답 상태, 실제 one-at-a-time 거절 적응, 질문 이후 요구·카트 재검증을 독립적으로 구현한 선택적 실험 모듈**이다. 기존 검증된 마이너 버전을 보존하고, 이 모듈을 추가한 버전은 별도로 측정해야 한다. child가 전체 raw 선두였다는 사실은 실험 우선순위의 근거이며 숨은 요구 탐지 우월성의 증명은 아니다.

검증은 같은 새 세계·동일 설정에서 모듈 유무를 비교하고, 숨은 요구가 있는 task의 전체 정답 라벨과 분모를 합법적으로 확보한 경우에만 조건부 탐지율을 계산한다. 반드시 포함할 경우는 한 item에 두 요구/다른 item에 없음, 희소 핵심속성, 서로 다른 상품군, 중복된 표본, 묶음질문에 첫 속성만 응답, no preference와 parse 실패, 값의 명시 철회, 승인·비용이 빡빡한 task다. 전체 task 성공률·요구 발견·잘못 만든 요구·메시지 비용·최종 절차 누락을 따로 기록해야 한다.
