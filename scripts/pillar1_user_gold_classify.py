#!/usr/bin/env python3
"""KSCO-7 9-major class adjudication helper for the n=757 spot-check.

First-author adjudication output, run after the LLM-prefilled labels
are produced by pillar1_three_llm_runner.py.
"""
from pathlib import Path

import pandas as pd
import re

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / 'data' / 'human_annotation' / 'user_review_n757.csv'
OUTPUT = ROOT / 'data' / 'human_annotation' / 'user_review_n757_labeled.csv'

# ============================================================
# Per-occupation manual decisions (overrides)
# ============================================================
# Key: occupation string (exact match)
# Value: (USER_LABEL, USER_NOTE)
MANUAL = {}

# --- Unanimous overrides (KSCO-7 official definitions take precedence) ---
# General security guards are KSCO-7 95421 Elementary (override flips 4-way unanimous 4_서비스)
MANUAL['건물 경비원'] = ('9_단순노무', '일반 경비원은 KSCO-7 95421 단순노무가 표준')
MANUAL['시설 경비원'] = ('9_단순노무', '일반 경비원은 KSCO-7 95421 단순노무가 표준')
MANUAL['아파트 경비원'] = ('9_단순노무', '일반 경비원은 KSCO-7 95421 단순노무가 표준')
# Fishery testers (어업 시험원) treated as research/professional, consistent with other "X tester" labels
MANUAL['어업 시험원'] = ('2_전문가', '시험원=연구직, 다른 X 시험원과 일관성')

# --- Disputed cases ---
# Cleaners: rule=4_서비스 → KSCO-7 9512 cleaners = 9_단순노무
MANUAL['건물 청소원'] = ('9_단순노무', '청소원은 KSCO-7 95211 단순노무')
MANUAL['운송장비 청소원'] = ('9_단순노무', '청소원은 KSCO-7 단순노무')
MANUAL['그 외 청소원'] = ('9_단순노무', '청소원은 KSCO-7 단순노무')

# Counsellor/clerk cases
MANUAL['전화 상담원'] = ('3_사무', '콜센터 상담원=KSCO 3203 사무직')
MANUAL['그 외 고객 상담 사무원'] = ('3_사무', '사무원은 사무직')
MANUAL['법무 사무원'] = ('3_사무', '법무 사무원=변호사 사무실 사무직')
MANUAL['그 외 법률 관련 사무원'] = ('3_사무', '사무원=사무직')
MANUAL['영업 관리 사무원'] = ('3_사무', '사무원은 사무직 (관리자 아님)')
MANUAL['국가행정 사무원'] = ('3_사무', '행정 사무원은 사무직')
MANUAL['판매 사무원'] = ('3_사무', '사무원은 사무직')
MANUAL['텔레마케터'] = ('5_판매', 'KSCO-7 5314 텔레마케터=판매 (아웃바운드 영업)')

# Reception/information-clerk cases (3_사무 → 4_서비스 service-desk)
MANUAL['데스크 안내원'] = ('4_서비스', '안내원=서비스직 (KSCO 4321)')
MANUAL['미술관·박물관 해설 및 안내원'] = ('4_서비스', '해설/안내=서비스직')
MANUAL['전시 및 시설 견학 안내원'] = ('4_서비스', '안내원=서비스직')
MANUAL['주차 안내원'] = ('4_서비스', '안내원=서비스직')
MANUAL['방송 안내원'] = ('4_서비스', '안내원=서비스직')
MANUAL['행사 및 홍보 도우미'] = ('4_서비스', '도우미=서비스직')

# Military cases: A_군인 is its own bucket (KSCO-7 major class 0; KOSIS LFP handles it separately)
MANUAL['육군 장교'] = ('A_군인', '군인=KSCO-7 대분류 0, NPK-KOSIS 비교 시 별도')
MANUAL['공군 장교'] = ('A_군인', '군인=KSCO-7 대분류 0')
MANUAL['해군 장교'] = ('A_군인', '군인=KSCO-7 대분류 0')
MANUAL['해병대 장교'] = ('A_군인', '군인=KSCO-7 대분류 0')
MANUAL['육군 부사관'] = ('A_군인', '군인=KSCO-7 대분류 0')
MANUAL['공군 부사관'] = ('A_군인', '군인=KSCO-7 대분류 0')
MANUAL['해군 부사관'] = ('A_군인', '군인=KSCO-7 대분류 0')
MANUAL['해병대 부사관'] = ('A_군인', '군인=KSCO-7 대분류 0')
MANUAL['육군 병사'] = ('A_군인', '군인=KSCO-7 대분류 0 (의무복무)')
MANUAL['공군 병사'] = ('A_군인', '군인=KSCO-7 대분류 0 (의무복무)')
MANUAL['해군 병사'] = ('A_군인', '군인=KSCO-7 대분류 0 (의무복무)')
MANUAL['해병대 병사'] = ('A_군인', '군인=KSCO-7 대분류 0 (의무복무)')

# Couriers / delivery / postal
MANUAL['그 외 택배원'] = ('8_장치조작', 'KSCO-7 8632 배달원')
MANUAL['우편집배원'] = ('4_서비스', 'KSCO-7 4222 우편집배원=서비스 (배달 서비스)')
MANUAL['그 외 배달원'] = ('8_장치조작', '배달원=운수')
MANUAL['음식 배달원'] = ('8_장치조작', '배달원=운수')
MANUAL['음료 배달원'] = ('8_장치조작', '배달원=운수')
MANUAL['택배원'] = ('8_장치조작', 'KSCO-7 8632 배달원')

# Machine operators (rule=7, LLMs=8): automated-machine operation → 8_장치조작
MANUAL['용접기 조작원'] = ('8_장치조작', '용접기=자동기계 조작')
MANUAL['금속제품 도장기 조작원'] = ('8_장치조작', '기계 조작=장치조작')
MANUAL['차량 도장기 조작원'] = ('8_장치조작', '기계 조작=장치조작')
MANUAL['자동 재단기 조작원'] = ('8_장치조작', '기계 조작=장치조작')
MANUAL['윤전인쇄기 조작원'] = ('8_장치조작', '기계 조작=장치조작')
MANUAL['그라비어인쇄기 조작원'] = ('8_장치조작', '기계 조작=장치조작')
MANUAL['디지털인쇄기 조작원'] = ('8_장치조작', '기계 조작=장치조작')
MANUAL['경인쇄기 조작원'] = ('8_장치조작', '기계 조작=장치조작')
MANUAL['그 외 인쇄기 조작원'] = ('8_장치조작', '기계 조작=장치조작')
MANUAL['그 외 도장기 조작원'] = ('8_장치조작', '기계 조작=장치조작')
MANUAL['가구 도장기 조작원'] = ('8_장치조작', '기계 조작=장치조작')
MANUAL['주입·포장 및 봉함기 조작원'] = ('8_장치조작', '기계 조작=장치조작')
MANUAL['제책 및 재단용 기계 조작원'] = ('8_장치조작', '기계 조작=장치조작')
MANUAL['콘크리트제품 제조 관련 조작원'] = ('8_장치조작', '제조기 조작=장치조작')
MANUAL['건강식품 가공기 조작원'] = ('8_장치조작', '가공기 조작=장치조작')
MANUAL['낙농품가공 기계 조작원'] = ('8_장치조작', '기계 조작=장치조작')
MANUAL['그 외 화학제품 생산기 조작원'] = ('8_장치조작', '생산기 조작=장치조작')
MANUAL['그 외 시멘트 및 광물제품 제조기 조작원'] = ('8_장치조작', '제조기 조작=장치조작')
MANUAL['그 외 비금속제품 관련 생산기 조작원'] = ('8_장치조작', '생산기 조작=장치조작')
MANUAL['그 외 점토제품 생산기 조작원'] = ('8_장치조작', '생산기 조작=장치조작')
MANUAL['그 외 종이제품 생산기 조작원'] = ('8_장치조작', '생산기 조작=장치조작')
MANUAL['그 외 유리 제조 및 가공기 조작원'] = ('8_장치조작', '제조기 조작=장치조작')
MANUAL['그 외 사진 인화 및 현상기 조작원'] = ('8_장치조작', '기계 조작=장치조작')
MANUAL['그 외 재활용 처리 및 소각로 조작원'] = ('8_장치조작', '소각로 조작=장치조작')
MANUAL['그 외 타이어 및 고무제품 생산기 조작원'] = ('8_장치조작', '생산기 조작=장치조작')
MANUAL['그 외 플라스틱제품 생산기 조작원'] = ('8_장치조작', '생산기 조작=장치조작')
MANUAL['그 외 물품 이동 장비 조작원'] = ('8_장치조작', '장비 조작=장치조작')
MANUAL['그 외 전기 및 전자설비 조작원'] = ('8_장치조작', '설비 조작=장치조작')
MANUAL['그 외 직조기 및 편직기 조작원'] = ('8_장치조작', '직조기 조작=장치조작')
MANUAL['벽돌 및 타일 생산기 조작원'] = ('8_장치조작', '생산기 조작=장치조작')
MANUAL['인쇄판 출력원'] = ('7_기능원', 'KSCO 7321 prepress 제판=기능원 (숙련 작업)')
MANUAL['인쇄 필름 출력원'] = ('7_기능원', 'KSCO 7321 prepress 제판=기능원 (숙련 작업)')
MANUAL['금속 분무기 조작원'] = ('8_장치조작', '분무기 조작=장치조작')
MANUAL['제재기 조작원'] = ('8_장치조작', '제재기 조작=장치조작')
MANUAL['건설기계 조립원'] = ('8_장치조작', '조립원=장치조작')
MANUAL['그 외 건설 및 채굴기계 운전원'] = ('8_장치조작', '운전원=장치조작')
MANUAL['농업기계 조립원'] = ('8_장치조작', '기계 조립원=장치조작')
MANUAL['그 외 전기·전자 부품 및 제품 조립원'] = ('8_장치조작', '조립원=장치조작')
MANUAL['철도교통 관제사'] = ('8_장치조작', 'KSCO 8602 철도 관제=장치조작')

# 7_기능원 (Crafts) — rule=9, LLMs=7
MANUAL['그 외 기능 관련 종사원'] = ('7_기능원', '기능 종사원=기능원')
MANUAL['그 외 건축 마감 관련 기능 종사원'] = ('7_기능원', '기능 종사원=기능원')
MANUAL['그 외 산업 전기 설치원'] = ('7_기능원', '설치원=기능원')
MANUAL['그 외 외선 전기원'] = ('7_기능원', '전기원=기능원')
MANUAL['그 외 귀금속 및 보석 세공원'] = ('7_기능원', '세공원=기능원')
MANUAL['그 외 의복 제조 관련 기능 종사원'] = ('7_기능원', '기능 종사원=기능원')
MANUAL['그 외 재봉사'] = ('7_기능원', '재봉사=기능원')
MANUAL['그 외 수선원'] = ('7_기능원', '수선원=기능원')
MANUAL['그 외 목제품 제조 관련 종사원'] = ('7_기능원', '목제품 제조=기능원')
MANUAL['점화·발파 및 화약 관리원'] = ('7_기능원', '화약 관리=숙련 기능원')
MANUAL['콘크리트 타설원'] = ('7_기능원', '타설원=기능원')
MANUAL['타일 부착원'] = ('7_기능원', '부착원=기능원')
MANUAL['건물 도장공'] = ('7_기능원', '도장공=기능원')
MANUAL['그 외 바닥재 시공원'] = ('7_기능원', '시공원=기능원')
MANUAL['그 외 산업 전기 설치원'] = ('7_기능원', '설치원=기능원')
MANUAL['그 외 조적공 및 석재 부설원'] = ('7_기능원', '조적공/부설원=기능원')
MANUAL['그 외 건축 관련 기술자'] = ('7_기능원', '건축 기술자=기능원 (LLM 합의)')
MANUAL['그 외 채굴 및 토목 관련 종사원'] = ('7_기능원', '기능 종사원=기능원')
MANUAL['그 외 조경 관련 기술자'] = ('7_기능원', '조경 기능원')
MANUAL['그 외 패턴사'] = ('7_기능원', '패턴사=숙련 기능원')
MANUAL['그 외 공예원'] = ('7_기능원', '공예원=기능원')
MANUAL['건설 단순 종사원'] = ('9_단순노무', '단순 종사원=단순노무')
MANUAL['섬유 및 펠트 관련 선별원'] = ('9_단순노무', '선별원=단순노무')
MANUAL['농업용 기계 설치 및 정비원'] = ('7_기능원', '정비원=기능원')

# 7_기능원 (Crafts) — installer/repairer kept as Crafts
MANUAL['컴퓨터 설치 및 수리원'] = ('7_기능원', '설치/수리원=기능원')
MANUAL['사무용 전자기기 설치 및 수리원'] = ('7_기능원', '설치/수리원=기능원')
MANUAL['그 외 정보 통신기기 설치 및 수리원'] = ('7_기능원', '설치/수리원=기능원')
MANUAL['통신장비 설치 및 수리원'] = ('7_기능원', '설치/수리원=기능원')
MANUAL['영상·전자음향기기 설치 및 수리원'] = ('7_기능원', '설치/수리원=기능원')
MANUAL['방송장비 설치 및 수리원'] = ('7_기능원', '설치/수리원=기능원')
MANUAL['감시카메라 설치 및 수리원'] = ('7_기능원', '설치/수리원=기능원')
MANUAL['기지국 설치 및 수리원'] = ('7_기능원', '설치/수리원=기능원')
MANUAL['인터넷케이블 설치 및 수리원'] = ('7_기능원', '설치/수리원=기능원')
MANUAL['위성방송 안테나 설치 및 수리원'] = ('7_기능원', '설치/수리원=기능원')

# Telecom/lighting technicians → Crafts
MANUAL['통신장비 기사'] = ('7_기능원', '기사=정비/설치 기능원')
MANUAL['조명기사'] = ('7_기능원', '조명 설치기사=기능원')

# Construction / design / supervision engineers → 2_전문가
MANUAL['토목구조 설계 기술자'] = ('2_전문가', '설계 기술자=전문가')
MANUAL['토목감리 기술자'] = ('2_전문가', '감리 기술자=전문가')
MANUAL['건축시공 기술자'] = ('2_전문가', '시공 기술자=전문가')
MANUAL['토목시공 기술자'] = ('2_전문가', '시공 기술자=전문가')
MANUAL['그 외 토목 관련 기술자'] = ('2_전문가', '토목 기술자=전문가')
MANUAL['소방시설 공사 기술자 및 연구원'] = ('2_전문가', '연구원=전문가')

# Drafters → 2_전문가 (KSCO 2351)
MANUAL['토목 제도사'] = ('2_전문가', 'KSCO 2351 제도사=전문가')
MANUAL['그 외 제도사'] = ('2_전문가', '제도사=전문가')

# Testers / researchers → 2_전문가
MANUAL['그 외 자산 운용가'] = ('2_전문가', '자산 운용가=전문가')
MANUAL['그 외 생명과학 시험원'] = ('2_전문가', '시험원=연구직')
MANUAL['그 외 자연과학 시험원'] = ('2_전문가', '시험원=연구직')
MANUAL['농업 시험원'] = ('2_전문가', '시험원=연구직')
MANUAL['임업 시험원'] = ('2_전문가', '시험원=연구직')
MANUAL['전자공학 시험원'] = ('2_전문가', '시험원=연구직')

# Industrial-safety / risk-management → 2_전문가 (requires certification)
MANUAL['산업 안전원'] = ('2_전문가', '산업안전기사 자격=전문가')
MANUAL['그 외 산업 안전 및 위험 관리원'] = ('2_전문가', '위험 관리=전문직')
MANUAL['위험 관리원'] = ('2_전문가', '리스크 관리=전문직')

# Information security / systems
MANUAL['정보 시스템 운영자'] = ('2_전문가', 'IT 운영=전문직')
MANUAL['컴퓨터 운영 관리자'] = ('1_관리자', 'IT 관리자=관리자')
MANUAL['상품 기획자'] = ('2_전문가', '기획자=전문가')
MANUAL['웹 운영자'] = ('2_전문가', '웹 전문직')

# Medical
MANUAL['일반 간호사'] = ('2_전문가', '간호사=전문가 (clova 오류)')
MANUAL['치과기공사'] = ('2_전문가', 'KSCO 28510 치과기공사=전문가')
MANUAL['수의사 보조원'] = ('4_서비스', '동물병원 보조원=서비스')

# Childcare teachers (KSCO-7 4_서비스)
MANUAL['보육교사'] = ('4_서비스', '보육교사=KSCO-7 4_서비스')

# Crafts vs Elementary (rule=9, LLMs=7)
MANUAL['그 외 정육가공 및 도축 관련 종사원'] = ('7_기능원', '정육가공=기능원')
MANUAL['그 외 수제 식품 제조 종사원'] = ('7_기능원', '수제 식품=기능원')
MANUAL['그 외 사육 관련 종사원'] = ('6_농림어업', '사육=축산업')

# Aquaculture workers
MANUAL['그 외 양식원'] = ('6_농림어업', '양식=수산업')

# Domestic helpers (KSCO-7 9521 Elementary takes precedence)
MANUAL['가사 도우미'] = ('9_단순노무', 'KSCO-7 9521 가구내 고용원')

# Forest / monitoring
MANUAL['산불 감시원'] = ('9_단순노무', '감시원=KSCO 9542 단순노무')
MANUAL['주차 관리원'] = ('9_단순노무', 'KSCO 9542 주차원')

# Elementary vs Service (rule=9, LLMs=4)
MANUAL['그 외 피부 및 체형 관리 종사원'] = ('4_서비스', '미용 서비스=서비스직')
MANUAL['그 외 오락시설 서비스원'] = ('4_서비스', '서비스원=서비스직')
MANUAL['치료사 보조원'] = ('4_서비스', '의료 보조=서비스')

# Fire / police
MANUAL['소방관'] = ('4_서비스', 'KSCO-7 4163 소방관=서비스')
MANUAL['일반 경찰관 및 수사관'] = ('4_서비스', 'KSCO-7 411 경찰=서비스')
MANUAL['해양 경찰관 및 수사관'] = ('4_서비스', '경찰=서비스직')

# Traffic controllers (aviation/maritime → 2_전문가, rail → 8_장치조작)
MANUAL['항공교통 관제사'] = ('2_전문가', 'KSCO 2861 항공관제사=전문가')
MANUAL['선박교통 관제사'] = ('2_전문가', '선박관제=전문가')

# Athletes / entertainment / religion
MANUAL['직업 운동선수'] = ('2_전문가', 'KSCO 28391 운동선수=전문가')
MANUAL['그 외 연극·영화 및 영상 관련 종사원'] = ('2_전문가', '영상 전문직')
MANUAL['그 외 종교 관련 종사원'] = ('4_서비스', '비성직자 보조=서비스 (성직자 신부는 2_전문가 별도)')
MANUAL['신부'] = ('2_전문가', '종교인=전문가')
MANUAL['방송 및 영화연출 보조원'] = ('2_전문가', '연출 보조=영상 전문직')
MANUAL['무대의상 관리원'] = ('9_단순노무', '관리원=의상 보관 단순')
MANUAL['스포츠 강사 및 트레이너'] = ('2_전문가', '강사/트레이너=전문가')
MANUAL['학습지 방문강사'] = ('2_전문가', '강사=교육 전문가')
MANUAL['실업 교사'] = ('2_전문가', '실업계 교사 (gemini가 실업=무직 오해)')
MANUAL['교사 교육 보조원'] = ('4_서비스', '교육 보조원=서비스')
MANUAL['그 외 제품 디자이너'] = ('2_전문가', '디자이너=전문가')
MANUAL['그 외 시각 디자이너'] = ('2_전문가', '디자이너=전문가')
MANUAL['레크리에이션 전문가'] = ('2_전문가', '전문가=2')
MANUAL['체육 및 그 외 분야 시간강사'] = ('2_전문가', '시간강사=전문가')

# Real-estate / sales
MANUAL['부동산 컨설턴트'] = ('5_판매', '부동산 중개=판매')
MANUAL['선물거래 중개인'] = ('5_판매', '중개인=판매')
MANUAL['농수산물 중개인 및 경매사'] = ('5_판매', '중개인=판매')
MANUAL['부동산 및 임대업 관리자'] = ('1_관리자', '관리자=관리')
MANUAL['그 외 상품 대여원'] = ('5_판매', '대여=판매업')
MANUAL['보안 관제원'] = ('4_서비스', '보안 관제=서비스')

# Elementary workers: "X 단순 종사원" → 9_단순노무
MANUAL['그 외 서비스 관련 단순 종사원'] = ('9_단순노무', '단순 종사원=단순노무')
MANUAL['그 외 판매 관련 단순 종사원'] = ('9_단순노무', '단순 종사원=단순노무')
MANUAL['농업 단순 종사원'] = ('9_단순노무', 'KSCO 9531 농업 단순=단순노무')
MANUAL['어업 단순 종사원'] = ('9_단순노무', 'KSCO 9532 어업 단순=단순노무')
MANUAL['임업 단순 종사원'] = ('9_단순노무', 'KSCO 9533 임업 단순=단순노무')

# 119 rescue workers, ticket inspectors
MANUAL['119 구조대원'] = ('4_서비스', '구조대=서비스 (clova=8 오류)')
MANUAL['검표원'] = ('4_서비스', '검표원=서비스직')
MANUAL['열차 객실 승무원'] = ('4_서비스', '승무원=서비스')
MANUAL['그 외 선박 관련 승무원'] = ('8_장치조작', '선박 운항 승무원=장치조작')
MANUAL['환경 감시원'] = ('4_서비스', '감시원=서비스 (gemini=7 오류)')

# Clerical vs Elementary
MANUAL['매장 정리원'] = ('9_단순노무', '정리원=단순노무')
MANUAL['소품 관리원'] = ('9_단순노무', '관리원=단순')
MANUAL['그 외 건물 관리원'] = ('9_단순노무', '관리원=단순')

# Managers (rule=9, LLMs=1) - consistent across all "그 외 ... 관리자" labels
MANUAL['그 외 마케팅 및 광고·홍보 관리자'] = ('1_관리자', '관리자=관리')
MANUAL['그 외 경영 지원 관리자'] = ('1_관리자', '관리자=관리')
MANUAL['그 외 판매 및 고객 서비스 관리자'] = ('1_관리자', '관리자=관리')
MANUAL['그 외 제품 생산 관련 관리자'] = ('1_관리자', '관리자=관리')
MANUAL['그 외 전문 서비스 관리자'] = ('1_관리자', '관리자=관리')
MANUAL['그 외 연구 관리자'] = ('1_관리자', '관리자=관리')
MANUAL['그 외 정보 통신 관련 관리자'] = ('1_관리자', '관리자=관리')
MANUAL['그 외 교육 관련 관리자'] = ('1_관리자', '관리자=관리')
MANUAL['그 외 건설·전기 및 생산 관련 관리자'] = ('1_관리자', '관리자=관리')
MANUAL['토목 관련 관리자'] = ('1_관리자', '관리자=관리')
MANUAL['그 외 숙박·여행·오락 및 스포츠 관련 관리자'] = ('1_관리자', '관리자=관리')
MANUAL['음식 서비스 관련 관리자'] = ('1_관리자', '관리자=관리')
MANUAL['숙박 관련 관리자'] = ('1_관리자', '관리자=관리')

# 4-way / 5-way splits
MANUAL['수산물가공 및 염장원'] = ('7_기능원', 'KSCO 7423 식품가공=기능원')
MANUAL['주방 보조원'] = ('4_서비스', 'KSCO 4422 주방 보조=서비스')

# Bakers (rule=7, LLMs=7)
MANUAL['제빵사 및 제과원'] = ('7_기능원', 'KSCO 7421 제빵=기능원')

# 2-vs-2 disputed cases — explicit classification
MANUAL['대여 제품 방문 점검원'] = ('4_서비스', '방문 점검=서비스')
MANUAL['철로 설치원'] = ('7_기능원', 'KSCO 7211 철도시설 설치=기능원')
MANUAL['가스 점검원'] = ('7_기능원', 'KSCO 7522 가스시설=기능원')

# ============================================================
# Helper: classify a "former X, currently job-seeking" label
# ============================================================
TRANSIT_RE = re.compile(r'^전직\s*(.+?),\s*현재\s*구직중$')

def base_occupation(occ: str):
    m = TRANSIT_RE.match(occ.strip())
    return m.group(1).strip() if m else None

# Mapping for "former-occupation" cases - we need to know what the BASE occupation classifies as.
# We'll build this by recursion: classify the base occupation using the same logic.

def main():
    df = pd.read_csv(INPUT)

    # Build a dict of occupation → final label by first processing non-transit cases
    final_labels = {}  # occupation → (USER_LABEL, USER_NOTE)

    # ── Pass 1: non-transit cases
    for _, row in df.iterrows():
        occ = row['occupation']
        if base_occupation(occ):
            continue  # former-occupation case, handle in pass 2

        if occ in MANUAL:
            final_labels[occ] = MANUAL[occ]
            continue

        # Default: trust 4-coder consensus or LLM majority
        votes = {}
        for col in ['rule', 'claude', 'gemini', 'clova']:
            v = row[col]
            votes[v] = votes.get(v, 0) + 1

        # Get top label by vote
        top = sorted(votes.items(), key=lambda x: -x[1])
        top_label = top[0][0]
        top_count = top[0][1]

        if top_count == 4:
            final_labels[occ] = (top_label, '4-way 동의')
        elif top_count == 3:
            # 3 vs 1 - go with 3 (LLM/rule majority)
            dissenter = [c for c in ['rule','claude','gemini','clova'] if row[c] != top_label][0]
            final_labels[occ] = (top_label, f'3-way 합의 ({dissenter} 이견)')
        elif top_count == 2:
            # 2 vs 2 - need careful judgment, fallback to claude (we override critical ones via MANUAL)
            final_labels[occ] = (row['claude'], '2-vs-2 분쟁, claude 채택')
        else:
            # 4-way split
            final_labels[occ] = (row['claude'], '4-way split, claude 채택')

    # --- Pass 2: transit cases (former-occupation: "전직 X, 현재 구직중")
    for _, row in df.iterrows():
        occ = row['occupation']
        base = base_occupation(occ)
        if not base:
            continue

        # Look up base occupation
        if base in final_labels:
            base_label, _ = final_labels[base]
            final_labels[occ] = (base_label, f'전직, KSCO 본래 분류 ({base})')
        elif base in MANUAL:
            base_label, _ = MANUAL[base]
            final_labels[occ] = (base_label, f'전직, KSCO 본래 분류 ({base})')
        else:
            # Base not in dataset (unusual). Use rule's classification IF we trust it.
            # In our data this doesn't happen.
            final_labels[occ] = (row['rule'], f'전직, rule 채택 (base={base})')

    # ── Apply manual overrides for transit cases (when base classification differs)
    transit_overrides = {
        '전직 양식 조리사, 현재 구직중': ('4_서비스', '전직, 조리사=서비스 (rule=6 오류)'),
        '전직 농업용 기계장비 기술 영업원, 현재 구직중': ('5_판매', '전직, 영업원=판매 (rule=6 오류)'),
        '전직 부동산 감정 전문가, 현재 구직중': ('2_전문가', '전직, 감정 전문가=2 (rule=5 오류)'),
        '전직 농업기계 조립원, 현재 구직중': ('8_장치조작', '전직, 기계 조립원=8'),
        '전직 낙농품가공 기계 조작원, 현재 구직중': ('8_장치조작', '전직, 기계 조작=8'),
        '전직 어업 시험원, 현재 구직중': ('2_전문가', '전직, 시험원=연구'),
        '전직 농업 시험원, 현재 구직중': ('2_전문가', '전직, 시험원=연구'),
        '전직 수산학 연구원, 현재 구직중': ('2_전문가', '전직, 연구원=전문가'),
        '전직 축산 및 수의학 연구원, 현재 구직중': ('2_전문가', '전직, 연구원=전문가'),
        '전직 체육 및 그 외 분야 교수, 현재 구직중': ('2_전문가', '전직, 교수=전문가'),
        '전직 농림·수산업 및 수의학 교수, 현재 구직중': ('2_전문가', '전직, 교수=전문가'),
        '전직 그 외 스포츠 및 레크리에이션 관련 전문가, 현재 구직중': ('2_전문가', '전직, 전문가=2'),
        '전직 그 외 선박 관련 승무원, 현재 구직중': ('8_장치조작', '전직, 선박 운항=8'),
        '전직 정보 보안 전문가, 현재 구직중': ('2_전문가', '전직, 전문가=2 (rule=4 오류)'),
        '전직 인쇄 필름 출력원, 현재 구직중': ('7_기능원', '전직, 제판=기능원'),
        '전직 부동산 및 임대업 관리자, 현재 구직중': ('1_관리자', '전직, 관리자=1'),
        '전직 그 외 물품 이동 장비 설치 및 정비원, 현재 구직중': ('7_기능원', '전직, 정비원=기능원'),
        '전직 농업용 기계 설치 및 정비원, 현재 구직중': ('7_기능원', '전직, 정비원=기능원'),
        '전직 그 외 용접원, 현재 구직중': ('7_기능원', '전직, 용접원=기능원'),
        '전직 내장 목공, 현재 구직중': ('7_기능원', '전직, 목공=기능원'),
        '전직 토목 관련 관리자, 현재 구직중': ('1_관리자', '전직, 관리자=1'),
        '전직 토목 제도사, 현재 구직중': ('2_전문가', '전직, 제도사=전문가'),
        '전직 직업 운동선수, 현재 구직중': ('2_전문가', '전직, 운동선수=전문가'),
        '전직 텔레마케터, 현재 구직중': ('5_판매', '전직, 텔레마케터=판매 (KSCO 5314)'),
        '전직 가사 도우미, 현재 구직중': ('9_단순노무', '전직, 가사=KSCO 9521'),
        '전직 산불 감시원, 현재 구직중': ('9_단순노무', '전직, 감시원=단순'),
        '전직 미술관·박물관 해설 및 안내원, 현재 구직중': ('4_서비스', '전직, 안내원=서비스'),
        '전직 데스크 안내원, 현재 구직중': ('4_서비스', '전직, 안내원=서비스'),
        '전직 전시 및 시설 견학 안내원, 현재 구직중': ('4_서비스', '전직, 안내원=서비스'),
        '전직 주차 안내원, 현재 구직중': ('4_서비스', '전직, 안내원=서비스'),
        '전직 환경 감시원, 현재 구직중': ('4_서비스', '전직, 감시원=서비스'),
        '전직 검표원, 현재 구직중': ('4_서비스', '전직, 검표원=서비스'),
        '전직 행사 및 홍보 도우미, 현재 구직중': ('4_서비스', '전직, 도우미=서비스'),
        '전직 주차 관리원, 현재 구직중': ('9_단순노무', '전직, 관리원=단순'),
        '전직 매장 정리원, 현재 구직중': ('9_단순노무', '전직, 정리원=단순'),
        '전직 산업 안전원, 현재 구직중': ('2_전문가', '전직, 산업안전=전문가'),
        '전직 그 외 산업 안전 및 위험 관리원, 현재 구직중': ('2_전문가', '전직, 위험관리=전문가'),
        '전직 위험 관리원, 현재 구직중': ('2_전문가', '전직, 위험관리=전문가'),
        '전직 그 외 음식 서비스 종사원, 현재 구직중': ('4_서비스', '전직, 서비스 종사원=4'),
        # Former military → A_군인
        '전직 육군 부사관, 현재 구직중': ('A_군인', '전직, 군인=A_군인'),
        '전직 해군 부사관, 현재 구직중': ('A_군인', '전직, 군인=A_군인'),
        '전직 해병대 부사관, 현재 구직중': ('A_군인', '전직, 군인=A_군인'),
        '전직 육군 병사, 현재 구직중': ('A_군인', '전직, 군인=A_군인 (의무복무)'),
        '전직 공군 병사, 현재 구직중': ('A_군인', '전직, 군인=A_군인 (의무복무)'),
        '전직 건물 경비원, 현재 구직중': ('9_단순노무', '전직, 경비원=KSCO-7 단순노무'),
        '전직 시설 경비원, 현재 구직중': ('9_단순노무', '전직, 경비원=KSCO-7 단순노무'),
        '전직 건물 청소원, 현재 구직중': ('9_단순노무', '전직, 청소원=단순'),
        '전직 전화 상담원, 현재 구직중': ('3_사무', '전직, 상담원=사무'),
    }
    for occ, val in transit_overrides.items():
        final_labels[occ] = val

    # ── Apply final labels to dataframe
    df['USER_LABEL'] = df['occupation'].map(lambda x: final_labels.get(x, ('UNMAPPED', '미처리'))[0])
    df['USER_NOTE'] = df['occupation'].map(lambda x: final_labels.get(x, ('UNMAPPED', '미처리'))[1])

    # Save
    df.to_csv(OUTPUT, index=False)
    print(f'Wrote {len(df)} rows to {OUTPUT}')

    # ── Summary
    print('\n=== USER_LABEL distribution ===')
    print(df['USER_LABEL'].value_counts())

    # Agreement analysis
    df['unanimous_label'] = df.apply(lambda r: r['rule'] if r['rule']==r['claude']==r['gemini']==r['clova'] else None, axis=1)
    n_unanimous = df['unanimous_label'].notna().sum()
    n_agree_unanimous = (df['USER_LABEL'] == df['unanimous_label']).sum()
    print(f'\n=== Agreement analysis ===')
    print(f'Unanimous cases (4-way): {n_unanimous}')
    print(f'  USER agreed with unanimous: {n_agree_unanimous}')
    print(f'  USER overrode unanimous: {n_unanimous - n_agree_unanimous}')

    # Show overrides of unanimous
    overrides = df[(df['unanimous_label'].notna()) & (df['USER_LABEL'] != df['unanimous_label'])]
    print('\nUnanimous overrides:')
    for _, r in overrides.iterrows():
        print(f"  {r['occupation']}: {r['unanimous_label']} → {r['USER_LABEL']} | {r['USER_NOTE']}")

    # Cases where USER_LABEL == rule but != all LLMs
    rule_correct = df[(df['USER_LABEL'] == df['rule']) &
                       (df['claude'] != df['rule']) &
                       (df['gemini'] != df['rule']) &
                       (df['clova'] != df['rule'])]
    print(f'\n=== rule retained where all LLMs diverged: {len(rule_correct)} ===')
    for _, r in rule_correct.head(10).iterrows():
        print(f"  {r['occupation']}: rule={r['rule']} vs LLM={r['claude']}/{r['gemini']}/{r['clova']} → {r['USER_LABEL']}")

    # UNMAPPED count
    unmapped = df[df['USER_LABEL'] == 'UNMAPPED']
    print(f'\n=== UNMAPPED: {len(unmapped)}개 ===')
    for _, r in unmapped.iterrows():
        print(f"  {r['occupation']}: {r['USER_NOTE']}")

if __name__ == '__main__':
    main()
