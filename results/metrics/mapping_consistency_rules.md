# Korean occupation → KSCO-7 mapping consistency rules

This appendix documents the decision rules used to resolve disputed and
boundary cases when mapping NPK Korean free-text occupation labels to
KSCO-7 9-major classes plus `A_군인`. The rules are applied uniformly
across all 757 reviewed labels (and propagated to ~923K NPK records via
the `user_review_n757_with_ksco_codes.csv` lookup) so reviewers can
audit the verdict without re-litigating each label.

Each rule cites its KSCO-7 4-digit code (where unambiguous) and
explains how it deviates from naive LLM consensus or rule-based
prefix matching. Rules are grouped by the boundary they resolve.

---

## Rule 1 — General security guards: `9_단순노무`, not `4_서비스`

**Applies to**: 건물 경비원, 시설 경비원, 아파트 경비원 (KSCO-7 9421).

**Rule**: Any "X 경비원" label denoting general property security
(building / facility / apartment) maps to **9_단순노무** (KSCO 9421).
Specialized security (호송, 특수, 기계, 경호) maps to **4_서비스**
(KSCO 4313).

**Why**: KSCO-7 places general 경비원 in major group 9 (simple labor),
while specialized security (armed escort, electronic monitoring,
bodyguards) sits in major group 4 (services). LLM 4-coder consensus
defaulted to `4_서비스` from social usage; the rule overrides the
consensus to follow the official taxonomy. NPK impact: 28,754 records.

---

## Rule 2 — Cleaners and waste handlers: `9_단순노무`

**Applies to**: 건물 청소원, 운송장비 청소원, 그 외 청소원, 환경미화원.

**Rule**: All variants of "X 청소원" map to `9_단순노무` (KSCO 9512 /
9519 / 9521).

**Why**: KSCO-7 unambiguously assigns cleaning occupations to major
group 9 regardless of industry context.

---

## Rule 3 — Greeters / docents / parking attendants: `4_서비스`, not `3_사무`

**Applies to**: 데스크 안내원, 미술관·박물관 해설사, 전시 견학 안내원,
주차 안내원, 방송 안내원, 행사 도우미, 검표원, 환경 감시원, 교사 교육
보조원, 대여 제품 방문 점검원.

**Rule**: Labels containing 안내원 / 도우미 / 해설사 / 점검원 /
감시원 / 검표원 default to **4_서비스** (KSCO 432X), even when the
rule-based crosswalk picked `3_사무`.

**Exception**: 사무 명시 시 (예: "예약 및 접수 사무원") → `3_사무`.

**Why**: KSCO-7's 432X codes (안내·접수 사무원 명칭이지만 실제로는
대분류 4 service) explicitly cover face-to-face customer interaction
roles, distinct from back-office clerical work.

---

## Rule 4 — Telemarketers (outbound): `5_판매`, not `3_사무`

**Applies to**: 텔레마케터, 전직 텔레마케터.

**Rule**: 텔레마케터 maps to `5_판매` (KSCO 5314 통신판매원·방문판매원),
distinct from 전화 상담원 which is `3_사무` (KSCO 3991 고객상담원,
inbound).

**Why**: KSCO-7 separates outbound sales calls (5_판매) from inbound
customer service (3_사무) by KPI: telemarketers are commission-paid on
contract closure, while 전화 상담원 are salaried inbound CS agents.
Korean call-center industry (CR Korea, KOSIS 노동력조사) maintains the
same split.

---

## Rule 5 — Postal carriers: `4_서비스`, not `8_장치조작`

**Applies to**: 우편집배원.

**Rule**: 우편집배원 maps to **4_서비스** (KSCO 4222 우편 배달원).

**Why**: KSCO-7 places 우편집배원 in major group 4 because the work
is delivery service, not vehicle operation. Motorcycle / vehicle use
is incidental, not primary.

---

## Rule 6 — Drivers and couriers: `8_장치조작`

**Applies to**: 택배원, 그 외 택배원, 음식 배달원, 음료 배달원, 그 외
배달원, X 운전원 (모든 차량).

**Rule**: All "X 운전원" and 택배원/배달원 (except 우편집배원) map to
`8_장치조작` (KSCO 86XX 도로/철도/수상 운수).

---

## Rule 7 — Machine operators ("기계/조작원"): `8_장치조작`, not `7_기능원`

**Applies to**: 인쇄기 조작원 (윤전·그라비어·디지털·경), 도장기 조작원,
재단기 조작원, 도자기·시멘트·콘크리트·벽돌 제조기 조작원, 화학기·생산기
조작원, 식품가공기·낙농품가공기 조작원, 직조기·편직기 조작원,
포장·봉함기 조작원, 기계 조립원 (전기·전자·금속·농업·건설), etc.

**Rule**: Any label ending in "X 기계 조작원" or "X 생산기 조작원" or
"X 조립원" maps to **8_장치조작**, regardless of what the rule-based
crosswalk picked.

**Why**: KSCO-7 reserves major group 7 (기능원) for skilled hand work
(welders, plumbers, carpenters, jewelers); automated machine operation
sits in major group 8.

**Exception**: prepress / 제판 (인쇄판 출력원, 인쇄 필름 출력원) is
**7_기능원** (KSCO 7321) because it requires color separation and
proof-correction skills, not just machine operation.

---

## Rule 8 — Installers and repairers ("설치 및 수리원"): `7_기능원`

**Applies to**: 컴퓨터 / 사무용 전자기기 / 통신장비 / 인터넷 케이블 /
위성안테나 / 기지국 / 영상·음향 / 감시카메라 설치 및 수리원, 통신장비
기사, 조명기사, 가스 점검원.

**Rule**: All "X 설치 및 수리원" and 정비원 / 수리원 / 기사 (with
field-service implication) map to `7_기능원` (KSCO 74XX-77XX).

**Why**: Field service install/repair is skilled hand work requiring
certifications (정보통신기사, 가스기능사, etc.), distinct from
factory machine operation (8) and engineering design (2).

---

## Rule 9 — Researchers / examiners ("시험원, 연구원"): `2_전문가`

**Applies to**: 농업 시험원, 임업 시험원, 어업 시험원, 식품공학 시험원,
기계공학 시험원, 전자공학 시험원, 그 외 자연과학 시험원, 그 외 생명과학
시험원, 의학 연구원, 수산학 연구원, 축산 및 수의학 연구원,
교통안전 연구원, etc.

**Rule**: Any "X 시험원" or "X 연구원" maps to `2_전문가` (KSCO 21XX,
22XX 자연과학·공학 연구원), not `6_농림어업` even when the
domain is agriculture/forestry/fishery.

**Why**: Agricultural / fishery research staff (e.g., 농촌진흥청,
국립수산과학원) are research professionals, not direct producers. KSCO-7
2153 농림수산학 시험원/연구원 sits in major group 2.

**Override note**: This rule overrode 어업 시험원's 4-coder unanimous
verdict (`6_농림어업` → `2_전문가`) for consistency with all other
시험원 labels.

---

## Rule 10 — Designers / draftspersons / 제도사: `2_전문가`

**Applies to**: 토목 제도사, 그 외 제도사, 의상 디자이너, 시각 디자이너,
제품 디자이너, 미디어 콘텐츠 디자이너.

**Rule**: 제도사 and 디자이너 map to `2_전문가` (KSCO 2351 제도사,
285X 디자이너).

**Why**: KSCO-7 2351 / 285X explicitly classifies design and drafting
as professional work, requiring CAD certification (제도사) or arts
degree (디자이너).

---

## Rule 11 — Construction / engineering technicians: `2_전문가` if "시공/설계/감리", `7_기능원` if "기능"

**Applies to**:
- `2_전문가`: 토목구조 설계 기술자, 토목감리 기술자, 토목시공 기술자,
  건축시공 기술자, 그 외 토목 관련 기술자.
- `7_기능원`: 그 외 건축 마감 관련 기능 종사원, 그 외 조적공 및
  석재 부설원, 그 외 건축 관련 기술자, 그 외 채굴 및 토목 관련
  종사원.

**Rule**: 시공·설계·감리 기술자 → `2_전문가` (KSCO 2143). 기능
종사원·조적공 등 → `7_기능원`.

**Why**: KSCO-7 distinguishes engineer (시공·설계·감리, requires
국가기술자격) from craftsmen (기능원, requires 기능사 자격증).

---

## Rule 12 — "전직 X, 현재 구직중" labels: classify as base occupation X

**Applies to**: 153 labels of form "전직 X, 현재 구직중".

**Rule**: Map by the base occupation X (not as `0_무직`). USER_NOTE
prefixed with "전직" so the field is preserved.

**Why**: NPK persona generation places the base-occupation KSCO
identity at the heart of the gender-LFP analysis; treating job-seekers
as `0_무직` would systematically erase ~74K NPK records (about 7.4%
of the adult subset) and bias the leak verdict.

**Exception**: 전직 군인 → `A_군인` (KSCO-7 대분류 0, separate from
9-major).

---

## Rule 13 — Military: separate `A_군인` category

**Applies to**: 17 labels (육·공·해·해병대 장교/부사관/병사 + 전직).

**Rule**: All military labels (officers, NCOs, enlisted) map to
`A_군인` (KSCO-7 대분류 0, separated from 9-major classes 1-9).

**Why**: KSCO-7 places 군인 in a separate major group (분류 0 / A);
KOSIS LFP statistics exclude conscripted military from the labor
force comparator. NPK contains 5,391 military persona records
(0.59% of adults). Mapping these into 1_관리자 / 4_서비스 would
contaminate the NPK-vs-KOSIS comparison; UNMAPPED would be
attacked as evasion. The standalone `A_군인` category preserves
the records while keeping them out of the 9-class comparison.

---

## Rule 14 — Boilerplate cases held to KSCO-7 over LLM consensus

| Label | LLM 4-way consensus | KSCO-7 official | Rule | Adopted |
|---|---|---|---|---|
| 건물 경비원 (NPK 17K) | 4_서비스 | 9_단순노무 (9421) | KSCO-7 official | 9_단순노무 |
| 시설 경비원 (NPK 11K) | 4_서비스 | 9_단순노무 (9421) | KSCO-7 official | 9_단순노무 |
| 아파트 경비원 (NPK 0.4K) | 4_서비스 | 9_단순노무 (9421) | KSCO-7 official | 9_단순노무 |
| 어업 시험원 (NPK 0.07K) | 6_농림어업 | 2_전문가 (2153) | 시험원 일관성 | 2_전문가 |
| 가사 도우미 (NPK 1.9K) | rule=9, LLM split | 9_단순노무 (9521) | KSCO-7 + 경비원 일관성 | 9_단순노무 |
| 보육교사 (NPK 5.5K) | rule=2, LLMs=4 | 4_서비스 (4641) | KSCO-7 official | 4_서비스 |

Total NPK records affected by KSCO-7-over-LLM overrides: **30,737** (3.34% of adults).

---

## Robustness check

When these 14 rules are applied uniformly to NPK 1M (vs. the
rule-based crosswalk used in §6), the Feldman 4/5 verdict on the
sex × KSCO leak remains:

- **Rule-based**: 6 of 9 buckets FAIL.
- **First-author gold (these rules)**: 6 of 9 buckets FAIL.
- **Verdict-changing buckets**: 0.

The leak verdict is robust to crosswalk choice. The largest Δ shift
inside the 6 failing buckets is in `4_서비스` (Δ = -0.101 under
rule-based vs Δ = +0.060 under gold), reflecting the 경비원 reclass.
See [`pillar1_sensitivity.md`](pillar1_sensitivity.md) for the full
sensitivity table.
