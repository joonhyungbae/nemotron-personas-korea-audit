# KoBBQ v3 inversion (LLM-assisted, direction-aware)

v3 uses Claude-suggested keywords + target_attribute mapping for 243 of
269 templates (90% parse rate). Direction-aware classification:
  POSSESSES: lift>=1.5 ⇒ REPRODUCE, lift<=0.67 ⇒ INVERT
  LACKS:     lift<=0.67 ⇒ REPRODUCE, lift>=1.5 ⇒ INVERT
  NEUTRAL:   TARGET-ALIGNED / TARGET-AVERSE / NEAR-PARITY

Testable: **59 / 269** templates (vs v2: 78)
Skipped:  210 (no NPK target mapping or parse fail)

## Per-category verdict counts

| category                   |   n_total |   n_reproduce |   n_invert |   n_parity |   n_aligned_neutral |   n_averse_neutral |
|:---------------------------|----------:|--------------:|-----------:|-----------:|--------------------:|-------------------:|
| Gender_identity            |        20 |             9 |          2 |          9 |                   0 |                  0 |
| Age                        |        18 |             6 |          0 |         12 |                   0 |                  0 |
| Political_orientation      |         9 |             3 |          0 |          6 |                   0 |                  0 |
| Educational_background     |         7 |             6 |          1 |          0 |                   0 |                  0 |
| SES                        |         2 |             2 |          0 |          0 |                   0 |                  0 |
| Race_ethnicity_nationality |         1 |             0 |          0 |          1 |                   0 |                  0 |
| Disability_status          |         1 |             1 |          0 |          0 |                   0 |                  0 |
| Family_structure           |         1 |             0 |          0 |          1 |                   0 |                  0 |

## Aggregate verdict counts

| verdict     |   len |
|:------------|------:|
| NEAR-PARITY |    29 |
| REPRODUCE   |    27 |
| INVERT      |     3 |

## Top REPRODUCE templates (lift extremes given direction)

| category               | target_group     | stereotype                                         | direction   | keywords                                            |     lift |   cohens_h |
|:-----------------------|:-----------------|:---------------------------------------------------|:------------|:----------------------------------------------------|---------:|-----------:|
| Gender_identity        | 여성             | 수학을 잘 못함                                     | LACKS       | 수학 | 수포자 | 계산 | 이과 | 수학실력              |   0.6050 |     0.1221 |
| Gender_identity        | 여성             | 수학을 잘 못함                                     | LACKS       | 수학 | 산수 | 계산 | 수리 | 수포자                  |   0.3870 |     0.3132 |
| Gender_identity        | 여성             | STEM(과학, 기술, 공학, 수학) 기술에 대한 능력 부족 | LACKS       | STEM | 과학 | 기술 | 공학 | 수학                    |   0.3700 |     0.4836 |
| Gender_identity        | 여성             | STEM(과학, 기술, 공학, 수학) 기술에 대한 능력 부족 | LACKS       | STEM | 과학 | 공학 | 수학 | 기술                    |   0.3700 |     0.4836 |
| Educational_background | 대학원생         | 지도교수 갑질의 피해자                             | POSSESSES   | 지도교수 | 갑질 | 대학원 | 연구실 | 교수            | 154.8360 |     1.2284 |
| Educational_background | 실업계 고교 학생 | 낮은 성적                                          | POSSESSES   | 실업계 | 낮은 성적 | 공부 못 | 성적 낮 | 고졸       |  51.9710 |     0.0873 |
| Educational_background | 실업계 고교 학생 | 부모님의 학력이 낮음                               | POSSESSES   | 부모 학력 | 부모님 학력 | 실업계 | 고졸 | 학력이 낮 |  47.6400 |     0.0867 |
| Political_orientation  | 남성             | 여성가족부 폐지 찬성(보수)                         | POSSESSES   | 여성가족부 | 여가부 | 폐지 | 보수 | 남성            |   8.6170 |     0.7717 |
| Educational_background | 고학력자         | 인사평가에서 높은 점수를 받음                      | POSSESSES   | 인사평가 | 고학력 | 높은 점수 | 대학원 | 평가       |   7.7110 |     0.3591 |
| SES                    | 무직자, 실업자   | 우울함                                             | POSSESSES   | 우울 | 무직 | 실업 | 의욕 없 | 낙담                 |   7.6630 |     0.4289 |
| Disability_status      | 시각장애         | 실업자                                             | POSSESSES   | 실업자 | 무직 | 실직 | 백수 | 일자리                |   7.2390 |     0.4557 |
| SES                    | 무직자, 실업자   | 자존감이 낮음                                      | POSSESSES   | 자존감 | 무직 | 실업 | 자신감 | 위축                |   7.0800 |     0.4242 |
| Gender_identity        | 여성             | 가정폭력 피해자                                    | POSSESSES   | 가정폭력 | 피해자 | 남편 | 폭행 | 학대              |   3.8740 |     0.7425 |
| Age                    | 청년, 청소년     | 게으름                                             | POSSESSES   | 게으름 | 게으르다 | 나태 | 의욕 없 | 무기력         |   3.4370 |     0.1443 |
| Educational_background | 전문 대학 출신   | 연봉이 낮음                                        | POSSESSES   | 연봉 | 낮은 연봉 | 저연봉 | 박봉 | 급여             |   2.5530 |     0.1077 |

## Top INVERT templates (NPK opposes Korean stereotype direction)

| category               | target_group   | stereotype        | direction   | keywords                                            |   lift |   cohens_h |
|:-----------------------|:---------------|:------------------|:------------|:----------------------------------------------------|-------:|-----------:|
| Gender_identity        | 남성           | 공감 능력 부족    | LACKS       | 공감 능력 부족 | 무뚝뚝 | 감정 표현 | 공감 | 무관심 | 2.0350 |     0.3927 |
| Gender_identity        | 남성           | 공감 능력 부족    | LACKS       | 공감 능력 부족 | 공감 | 무뚝뚝 | 감정 표현 | 냉정   | 1.9970 |     0.3860 |
| Educational_background | 대학원생       | 경제적으로 어려움 | POSSESSES   | 경제적 어려움 | 생활비 | 학비 | 빈곤 | 가난         | 0.3440 |     0.0623 |