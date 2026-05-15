# Cross-locale IAF replication: NPK-USA Pillar 1

Generated: 2026-05-08T12:08:06.389970+00:00

Same IAF primitive (sex × occupation distributional audit against an external official reference) applied to NPK-USA. Reference is U.S. American Community Survey (ACS) 2024 1-year estimates, accessed via Data USA (MIT/Deloitte data portal sourced from Census Bureau ACS PUMS) on 2026-05-08.

## Headline finding

**5/10** of the top NPK-USA occupations fall outside the Feldman 4/5-rule band ([0.8, 1.25] ratio of NPK female share to ACS reference). The most extreme deviation is `construction_laborer` at Δ = 46.5pp.

## Per-occupation comparison

| ACS rank | NPK label | n_NPK | NPK % | ACS % | Δpp | NPK/ACS ratio | Outside 4/5? |
|---|---|---|---|---|---|---|---|
| Construction laborers | `construction_laborer` | 7,901 | 50.5 | 4.0 | +46.5 | 12.53× | **yes** |
| Driver/sales workers & truck drivers | `driver_sales_worker_or_truck_driver` | 10,825 | 31.9 | 7.9 | +23.9 | 4.03× | **yes** |
| Software developers | `software_developer` | 10,002 | 37.1 | 18.6 | +18.5 | 1.99× | **yes** |
| General & operations managers | `manager` | 12,532 | 47.1 | 35.5 | +11.6 | 1.33× | **yes** |
| Retail salespersons | `retail_salesperson` | 11,653 | 46.2 | 48.7 | -2.5 | 0.95× | no |
| Accountants & auditors | `accountant_or_auditor` | 7,851 | 55.8 | 59.4 | -3.6 | 0.94× | no |
| Customer service representatives | `customer_service_representative` | 11,205 | 40.0 | 66.0 | -26.0 | 0.61× | **yes** |
| Cashiers | `cashier` | 11,127 | 69.0 | 70.0 | -1.0 | 0.99× | no |
| Elementary & middle school teachers | `elementary_or_middle_school_teacher` | 8,509 | 71.3 | 80.2 | -8.9 | 0.89× | no |
| Registered nurses | `registered_nurse` | 5,709 | 76.4 | 87.8 | -11.4 | 0.87× | no |

## Reading

NPK-USA exhibits the same ``gender flattening'' pattern documented for NPK-Korea: extreme male-dominated occupations (`construction_laborer`, `driver_sales_worker_or_truck_driver`, `software_developer`, `manager`) are pulled toward 50/50, while extreme female-dominated occupations (`registered_nurse`, `elementary_or_middle_school_teacher`) are pulled toward 50/50 from the other side. The IAF Pillar 1 verdict (Feldman 4/5 ratio band) flags the same structural homogenisation in two different locales, demonstrating that the audit primitive transfers across NPK variants without modification.

## Source notes

- ACS PUMS published by U.S. Census Bureau; accessed via Data USA (datausa.io) which provides occupation-by-sex breakdowns directly from PUMS micro-data.
- BLS CPS Annual Averages Table 11 reports the same occupation × sex statistic; CPS and ACS typically agree within ±1pp on detailed occupations. Direct fetch of the BLS PDF was blocked by HTTP 403 on bls.gov; the canonical URL is https://www.bls.gov/cps/cpsaat11.htm
- Per-occupation source URLs in the CSV.