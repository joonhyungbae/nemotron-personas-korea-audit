# Schema — Nemotron-Personas-Korea

Generated from the local parquet snapshot in `data/raw/`.

Length stats for text fields are character-based and reported as `min / mean / p50 / p95 / max`.

## Identifier

| field   | field_ko    | field_en   | type                     |   n_unique | missing_rate   | length_stats_chars           | example                          |
|:--------|:------------|:-----------|:-------------------------|-----------:|:---------------|:-----------------------------|:---------------------------------|
| uuid    | 고유 식별자 | UUID       | string (fixed-length id) |    1000000 | 0.0000%        | 32 / 32.0 / 32.0 / 32.0 / 32 | 03b4f36a18e6469386d0286dddd513c8 |

## Persona narratives

| field                | field_ko        | field_en             | type                    |   n_unique | missing_rate   | length_stats_chars               | example                                                                                                                                                                        |
|:---------------------|:----------------|:---------------------|:------------------------|-----------:|:---------------|:---------------------------------|:-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| professional_persona | 직업 페르소나   | professional persona | string (narrative text) |    1000000 | 0.0000%        | 60 / 159.5 / 163.0 / 206.0 / 306 | 전기태 씨는 광주 서구의 하역 현장에서 수십 년간 짐을 쌓아 올리며, 지렛대 원리를 이용해 무거운 자재를 효율적으로 옮기는 베테랑의 면모를 보입니다. 동료들 사이에서 가장 빠르고…  |
| sports_persona       | 스포츠 페르소나 | sports persona       | string (narrative text) |    1000000 | 0.0000%        | 51 / 133.7 / 137.0 / 173.0 / 293 | 전기태 씨는 주말마다 무등산 자락을 느릿느릿 걸으며 땀을 흘리고, 내려오는 길에 단골 목욕탕에서 친구들과 엉켜 앉아 정치 이야기를 나누는 것으로 일주일을 마무리합니다. 무릎 관절… |
| arts_persona         | 예술 페르소나   | arts persona         | string (narrative text) |    1000000 | 0.0000%        | 54 / 138.2 / 142.0 / 177.0 / 260 | 전기태 씨는 거실 소파에 깊숙이 파묻혀 텔레비전에서 나오는 옛날 가요 프로그램을 보며 젊은 시절의 추억에 젖어드는 시간을 가장 좋아합니다. 가사가 마음에 들면 흥얼거리며 박자를 … |
| travel_persona       | 여행 페르소나   | travel persona       | string (narrative text) |    1000000 | 0.0000%        | 51 / 135.1 / 139.0 / 174.0 / 248 | 전기태 씨는 아내와 함께 전국의 역사 유적지를 찾아다니며 옛 조상들의 발취를 느끼는 여행을 즐깁니다. 화려한 관광지보다는 경주나 부여처럼 조용하고 고즈넉한 곳을 걸으며, 아내의 … |
| culinary_persona     | 음식 페르소나   | culinary persona     | string (narrative text) |    1000000 | 0.0000%        | 59 / 142.0 / 146.0 / 183.0 / 277 | 전기태 씨는 일주일에 한 번 배달 짜장면과 탕수육을 시켜 먹는 날을 손꼽아 기다리며, 2주에 한 번은 아내와 함께 동네 고깃집에서 지글지글 구운 삼겹살에 소주 한 잔을 곁들입니다…    |
| family_persona       | 가족 페르소나   | family persona       | string (narrative text) |    1000000 | 0.0000%        | 58 / 144.0 / 149.0 / 183.0 / 252 | 전기태 씨는 전·월세 아파트에서 평생의 동반자인 아내와 단출하게 살아가며, 투박한 전라도 사투리로 서로를 챙기는 소박한 애정을 나눕니다. 무뚝뚝한 성격 탓에 다정한 말 한마디는 …  |
| persona              | 요약 페르소나   | concise persona      | string (narrative text) |    1000000 | 0.0000%        | 42 / 81.5 / 81.0 / 100.0 / 174   | 전기태 씨는 광주 서구에서 평생 하역 일을 하며 살아온 70대 가장으로, 투박한 손마디에 삶의 흔적이 배어 있는 성실하고 사교적인 인물입니다.                                        |

## Persona attributes

| field                      | field_ko          | field_en                   | type                      |   n_unique | missing_rate   | length_stats_chars               | example                                                                                                                                                                       |
|:---------------------------|:------------------|:---------------------------|:--------------------------|-----------:|:---------------|:---------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| cultural_background        | 문화적 배경       | cultural background        | string (attribute text)   |    1000000 | 0.0000%        | 55 / 135.3 / 139.0 / 179.0 / 299 | 광주 서구에서 평생을 보내며 투박하지만 정겨운 전라도 사투리가 몸에 배어 있고, 시장통 사람들과 어울려 왁자지껄하게 이야기 나누는 것을 즐깁니다. 초등학교 졸업 후 곧바로 현장 … |
| skills_and_expertise       | 기술 및 전문성    | skills and expertise       | string (attribute text)   |     999999 | 0.0000%        | 50 / 121.0 / 124.0 / 160.0 / 247 | 수십 년간 하역 현장에서 다져진 감각으로 짐의 무게 중심을 한눈에 파악해 가장 효율적으로 쌓아 올리는 요령이 탁월합니다. 무거운 자재를 옮길 때 허리에 무리가 가지 않게 지렛대 …  |
| skills_and_expertise_list  | 기술·전문성 목록  | skills and expertise list  | string (stringified list) |     999798 | 0.0000%        | 35 / 78.4 / 78.0 / 102.0 / 201   | ['적재물 무게 중심 파악 및 효율적 배치', '현장 자재 결속 및 고정 기술', '하역 작업 동선 최적화', '현장 인력 간의 갈등 중재 및 분위기 주도']                                   |
| hobbies_and_interests      | 취미 및 관심사    | hobbies and interests      | string (attribute text)   |    1000000 | 0.0000%        | 6 / 128.9 / 133.0 / 172.0 / 305  | 주말이면 무등산 자락을 천천히 걸으며 땀을 빼고, 내려오는 길에 단골 목욕탕에서 뜨거운 물에 몸을 담그며 동네 친구들과 정치 이야기를 나누는 시간을 가장 아낍니다. 일주일에 한 …  |
| hobbies_and_interests_list | 취미·관심사 목록  | hobbies and interests list | string (stringified list) |     999999 | 0.0000%        | 32 / 79.2 / 78.0 / 106.0 / 184   | ['무등산 둘레길 산책', '동네 대중사우나 이용', '전통시장 맛집 탐방', '트로트 프로그램 시청', '가족과 함께하는 경주나 부여 역사 유적지 여행']                                  |
| career_goals_and_ambitions | 경력 목표 및 포부 | career goals and ambitions | string (attribute text)   |     999996 | 0.0000%        | 47 / 118.3 / 121.0 / 158.0 / 243 | 큰 욕심 없이 지금처럼 매일 아침 정해진 시간에 출근해 땀 흘려 일하며 건강을 유지하는 것에 만족합니다. 무리하지 않는 선에서 하역 일을 계속하며 아내와 함께 소박하게 생활할 수…  |

## Demographic context

| field           | field_ko       | field_en         | type                                   | n_unique   | missing_rate   | length_stats_chars        | example                       |
|:----------------|:---------------|:-----------------|:---------------------------------------|:-----------|:---------------|:--------------------------|:------------------------------|
| sex             | 성별           | sex              | string (categorical; 2 classes)        | 2          | 0.0000%        | —                         | 남자                          |
| age             | 나이           | age              | int64                                  | —          | 0.0000%        | —                         | 74                            |
| marital_status  | 혼인 상태      | marital status   | string (categorical; 4 classes)        | 4          | 0.0000%        | —                         | 배우자있음                    |
| military_status | 병역 상태      | military status  | string (categorical; 2 classes)        | 2          | 0.0000%        | —                         | 비현역                        |
| family_type     | 가족 유형      | family type      | string (categorical; 39 classes)       | 39         | 0.0000%        | —                         | 배우자와 거주                 |
| housing_type    | 주거 유형      | housing type     | string (categorical; 6 classes)        | 6          | 0.0000%        | —                         | 아파트                        |
| education_level | 교육 수준      | education level  | string (categorical; 7 classes)        | 7          | 0.0000%        | —                         | 초등학교                      |
| bachelors_field | 학사 전공 계열 | bachelor's field | string (categorical; 11 classes)       | 11         | 0.0000%        | —                         | 해당없음                      |
| occupation      | 직업           | occupation       | string (free-text label; 2,120 unique) | 2120       | 0.0000%        | 2 / 6.7 / 6.0 / 17.0 / 40 | 하역 및 적재 관련 단순 종사원 |

## Geographic context

| field    | field_ko   | field_en   | type                              |   n_unique | missing_rate   | length_stats_chars   | example   |
|:---------|:-----------|:-----------|:----------------------------------|-----------:|:---------------|:---------------------|:----------|
| district | 시군구     | district   | string (categorical; 252 classes) |        252 | 0.0000%        | —                    | 광주-서구 |
| province | 시도       | province   | string (categorical; 17 classes)  |         17 | 0.0000%        | —                    | 광주      |
| country  | 국가       | country    | string (categorical; 1 classes)   |          1 | 0.0000%        | —                    | 대한민국  |

## Notes

- The dataset card claims 26 fields, which matches the parquet schema. However, another card section mentions 25 columns excluding UUID / 28 columns total; that internal inconsistency is worth flagging for the paper.
- There is no explicit `name`, `surname`, or `given_name` column in the parquet snapshot. Names are embedded in the narrative text instead.