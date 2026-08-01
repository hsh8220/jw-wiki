---
type: overview
title: "JW Wiki 개요"
updated: 2026-07-31
---

# JW Wiki 개요

여호와의 증인 온라인 출판물(jw.org · wol.jw.org)의 내용을 수집해 만든 지식 베이스의 진입점.

이 위키는 연설을 **주제·사상·연사·성구**로 찾고, source 페이지만으로 중심 논지와
근거·사례·적용을 파악하도록 설계되어 있다. `raw/`는 세부 표현을 검증할 때만 연다.

## 탐색

- **[전체 카탈로그 →](../index.md)** — 모든 페이지 목록
- **소스** `sources/` — 수집한 기사·동영상별 요약
- **개념** `concepts/` — 교리·주제 (평화, 하느님의 왕국 …)
- **인물·장소** `entities/` — 예수, 사도, 길르앗 학교 …
- **성구** `scriptures/` — 인용된 성경 구절과 그 맥락 (이 위키의 핵심 연결 그래프)

### 검색 예

```bash
# 여러 핵심어가 모두 포함된 결과(기본 AND 검색)
.venv/bin/python tools/wikisearch.py "평화 갈등" --type source

# 정식 주제·연사·성구 축으로 좁히기
.venv/bin/python tools/wikisearch.py --topic "인내와 위로" --type source
.venv/bin/python tools/wikisearch.py --speaker "제프리 W. 잭슨" --type source
.venv/bin/python tools/wikisearch.py --scripture "요한복음 14:27" --type source
```

## 현재 규모

- **동영상 소스 570편** 수집 (연사 56명):
  - 연설(StudioTalks) 102편 · 아침 숭배(VODPgmEvtMorningWorship) 325편
  - 연례 총회(VODPgmEvtAnnMtg) 81편 · 월간 프로그램(StudioMonthlyPrograms) 61편 · 기타 1편
  - 전사본 558편(한국어 다수 + 영어 폴백 38편), 자막 미발행 12편은 메타데이터만.
- 기사 2편을 포함한 source **572건** 중 전사본/본문이 있는 **560건은 모두**
  `한 줄 요약 + 핵심 내용` 정리를 완료했다. 자막 미발행 12건은 추측 없이
  `summary_status: unavailable`로 명시했다.
- 성구 그래프: 65권의 성경책에서 인용된 **2,412개 구절 항목·4,219회 인용**이 소스들과 연결됨
  (예: [[scriptures/시편]] 155구절·203회, [[scriptures/요한복음]]).
- 연사별 페이지에서 한 연사의 모든 연설을 연대순으로 볼 수 있음
  (예: [[entities/M. 스티븐 레트]] 24편, [[entities/제프리 W. 잭슨]] 25편).
- 개념 페이지 **33개**가 source 전체를 가로질러 연결되며, 모든 source가 1개 이상의
  정식 `topics`와 양방향 concept 링크를 갖는다.

## 다루는 주제

- **핵심 관계와 덕목**: [[concepts/여호와에 대한 신뢰와 가까움]] · [[concepts/예수의 본과 제자도]] · [[concepts/사랑]] · [[concepts/겸손과 교만]] · [[concepts/회중 연합과 형제 관계]]
- **영적 습관과 성장**: [[concepts/기도]] · [[concepts/성경과 영적 양식]] · [[concepts/영적 장성과 훈련]] · [[concepts/지혜와 분별력]] · [[concepts/전파와 봉사]]
- **시련과 보호**: [[concepts/인내와 위로]] · [[concepts/믿음과 희망]] · [[concepts/미움과 박해 속의 행복]] · [[concepts/사탄과 영적 전쟁]] · [[concepts/중립과 세상과 구별됨]]
- **교리·숭배 축**: [[concepts/대속과 용서]] · [[concepts/성령과 하느님의 인도]] · [[concepts/여호와의 이름과 목적]] · [[concepts/경건한 두려움과 숭배]] · [[concepts/진리와 거짓]]
- **조직과 역사**: [[concepts/조직의 발전과 역사]] — 연례 총회·길르앗·건축 보고·새 발표물과 조정
- **생활 적용**: [[concepts/가정과 결혼]] · [[concepts/자녀와 청소년 교육]] · [[concepts/물질주의]] · [[concepts/관대함과 감사]] · [[concepts/격려와 세워 주는 말]] · [[concepts/회개와 양심과 변화]] · [[concepts/기쁨과 행복]] · [[concepts/공정성과 편파 없음]]
