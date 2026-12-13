# V8.9.3 조사 기준선

GitHub의 세 기존 실행에서 article 체크 주석과 저장된 진단 요약을 대조했다. 요청 순서는 usage_records의 attempt 기준이다. batches_records와 단계·입력 바이트가 15건 모두 일치했다. 전체 로그 ZIP 및 article-preview 다운로드는 Forbidden으로 거부됐다. 아래 표의 검증 요청 수량은 검증 통과 개수가 아니다.

| 실행 | 후보 | 요청 번호 | 1차 입력 | 2차 입력 | 최종 근거 | 검증 기관 | 신규 근거/요청 |
|---|---|---|---|---|---|---|---|
| [49152756318](https://github.com/future-in-60/better-life-blogger-ai/actions/runs/49152756318) | homewater | 1–2 | 45 | 6 | 5 | 2 | 2.50 |
| [49152995640](https://github.com/future-in-60/better-life-blogger-ai/actions/runs/49152995640) | needs | 1–4 | 45+33 | 9+6 | 6 | 2 | 1.50 |
| 동일 | breaks | 5–7 | 45+24 | 8 | 7 | 6 | 2.33 |
| 동일 | goals | 8–11 | 45+36 | 3+13 | 5 | 2 | 1.25 |
| 동일 | outdoorwalk, sleepdiary | 미호출 | 0 | 0 | 0 | 0 | 산출 불가 |
| [49153302507](https://github.com/future-in-60/better-life-blogger-ai/actions/runs/49153302507) | outdoorwalk | 1–2 | 48 | 11 (503) | 0 | 0 | 0 |

과거에는 원본 다운로드 페이지 수, 추출 성공 페이지 수, 중복 제거 전 2차 통과 수, 중복 및 간접 관련성에 따른 개별 탈락 수, 최종 근거의 기관별 배분이 기록된 주석이 없다. 한 후보에서 검증 요청이 여러 번이면 최종 근거를 개별 요청에 배분할 수 없다. 재사용은 모두 0개였다.

## 사전 검사에서 키워드가 일치한 텍스트 단위 수

아래는 기존 screen()이 기록한 coverage다. 페이지 수나 검증된 근거 수로 사용하지 않는다.

- homewater — epa.gov 134, usgs.gov 5, energystar.gov 17
- needs — gottman.com 87, vic.gov.au 80, helpguide.org 190, nhs.uk 23, clevelandclinic.org 34
- breaks — uga.edu 69, usa.edu 52, unc.edu 31, snhu.edu 41, uw.edu 29, cornell.edu 14, clevelandclinic.org 38
- goals — nih.gov 45, vic.gov.au 24, helpguide.org 22
- outdoorwalk — helpguide.org 74, nhs.uk 15, cdc.gov 59, vic.gov.au 38, nih.gov 11
- sleepdiary — helpguide.org 59, nhs.uk 88, cdc.gov 20, nih.gov 12, vic.gov.au 35

## 재검증

별도 승인 후 AUTO preview 1회에서 이전 원장과 최신 원장 해시를 대조한다. 원문이 동일하면 야외 걷기 검증 대기분과 집중력 후보의 기존 근거를 비교한다. 특정 주제를 강제하지 않는다. research-yield.jsonl의 request는 실행 내 조사 요청 번호다. null은 실제 요청으로 합산하지 않는다. new는 해당 검증 단계에서 추가된 순 근거다. 모델이 보고하지 않은 탈락 이유는 unspecified로 둔다. 캐시에서 복원한 근거는 새 근거로 세지 않는다. 최종 집필 기준과 429·503 즉시 중단 정책은 유지한다.
