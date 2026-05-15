# Agriculture Employment-Status Decomposition

Headline: NOT-FEASIBLE from the requested public KOSIS aggregate inputs; the +6.98 pp 6_Agriculture women-share gap cannot be split into wage, self-employed, and unpaid-family-worker contributions without a sex x occupation x employment-status table.

Observed target remains NPK 6_농림어업 women-share = 0.448449, KOSIS 2025 H2 women-share = 0.378664, gap = +6.98 pp. The output CSV therefore preserves the requested employment-status rows but leaves the numeric decomposition fields blank rather than imposing an independence assumption from incompatible margins.

Attempt log:
- `DT_1ES4B05`: search failed: RuntimeError: Unexpected search response for query='DT_1ES4B05': {'err': '30', 'errMsg': '데이터가 존재하지 않습니다.'}; metadata fetch failed: RuntimeError: Could not find g_jsonStatInfo for org_id=101, tbl_id=DT_1ES4B05.
- `DT_1DA7102`: cached metadata title is "성/연령별 실업률(시계열 보정 前 자료)"; it has sex/age unemployment-rate dimensions, not occupation/status employment counts.
- `DT_1ES3B28J`: cached metadata title is "전국 직업/연령/교육정도/종사상지위별 취업자"; it includes occupation and status items, but no sex dimension.
- `DT_1DA7028S`: cached metadata title is "성/종사상지위별 취업자"; it includes sex and employment status, but no occupation dimension.
- `DT_1DE6076_8`: cached metadata title is "직업별 비임금 근로자(8차)"; it includes occupation and non-wage status, but no sex dimension and no wage-worker cell.

Conclusion: no quantitative share of the +6.98 pp gap is identified as status-mix explained versus residual generative attenuation from these public aggregate tables. The status-collapse explanation should be retained only as a mechanism hypothesis unless KOSIS supplies `DT_1ES4B05` or equivalent microdata/three-way aggregates.
