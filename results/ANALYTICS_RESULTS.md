# Analytical query results

> **NEEDS HUMAN VERIFICATION.** These results were generated automatically by `scripts/run_analytics.py` and have not been checked by a person. All prices are unweighted averages of market price reports (not transaction-weighted).

Generated 2026-11-24 13:57. Full results: `results/analytics/*.csv`.

## Q01 Monthly average modal price for the 10 most-reported Rs/quintal commodities.

File: `sql/analytics/q01_monthly_avg_commodity_prices.sql` · rows: 220 · runtime: 107 ms · status: NEEDS HUMAN VERIFICATION

| commodity_name | price_unit | year_month | n_observations | n_markets | avg_modal_price |
|---|---|---|---|---|---|
| Beans | Rs/quintal | 2025-01 | 176 | 15 | 3489.94 |
| Beans | Rs/quintal | 2025-02 | 173 | 15 | 2951.76 |
| Beans | Rs/quintal | 2025-03 | 141 | 15 | 3698.19 |
| Beans | Rs/quintal | 2025-04 | 161 | 13 | 4583.32 |
| Beans | Rs/quintal | 2025-05 | 119 | 13 | 6826.48 |
| Beans | Rs/quintal | 2025-06 | 143 | 13 | 6614.37 |
| Beans | Rs/quintal | 2025-07 | 164 | 12 | 5903.48 |
| Beans | Rs/quintal | 2025-08 | 170 | 15 | 3744.32 |
| Beans | Rs/quintal | 2025-09 | 199 | 16 | 3571.53 |
| Beans | Rs/quintal | 2025-10 | 154 | 16 | 4056.46 |
| Beans | Rs/quintal | 2025-11 | 135 | 16 | 4611.52 |
| Beans | Rs/quintal | 2025-12 | 153 | 14 | 3517.97 |

## Q02 State-wise comparison: average modal price per state for commodities reported in BOTH

File: `sql/analytics/q02_state_price_comparison.sql` · rows: 49 · runtime: 94 ms · status: NEEDS HUMAN VERIFICATION

| commodity_name | price_unit | karnataka_avg_modal | maharashtra_avg_modal | karnataka_obs | maharashtra_obs | karnataka_vs_maharashtra_pct |
|---|---|---|---|---|---|---|
| Tomato | Rs/quintal | 1607.63 | 1595.14 | 564 | 1125 | 0.8 |
| Beans | Rs/quintal | 5888.15 | 4673.86 | 479 | 723 | 26.0 |
| Onion | Rs/quintal | 2365.58 | 2446.42 | 475 | 2741 | -3.3 |
| Carrot | Rs/quintal | 3522.5 | 1956.42 | 400 | 723 | 80.0 |
| Brinjal | Rs/quintal | 2025.13 | 2533.93 | 382 | 1053 | -20.1 |
| Potato | Rs/quintal | 1671.12 | 1149.24 | 353 | 746 | 45.4 |
| Ridgeguard(Tori) | Rs/quintal | 2334.71 | 3300.42 | 340 | 845 | -29.3 |
| Cabbage | Rs/quintal | 1148.22 | 1061.17 | 337 | 1096 | 8.2 |
| Green Chilli | Rs/quintal | 3439.61 | 3860.05 | 332 | 963 | -10.9 |
| Beetroot | Rs/quintal | 2193.54 | 2043.98 | 325 | 480 | 7.3 |
| Cucumbar(Kheera) | Rs/quintal | 1762.25 | 1990.97 | 302 | 1142 | -11.5 |
| Ginger(Green) | Rs/quintal | 9141.81 | 7751.9 | 299 | 463 | 17.9 |

## Q03 Market-wise variation for Onion: each market's average modal price, its deviation from

File: `sql/analytics/q03_market_price_variation.sql` · rows: 40 · runtime: 5 ms · status: NEEDS HUMAN VERIFICATION

| market_name | district | state | n_obs | avg_modal_price | within_market_cv_pct | cross_market_mean | deviation_from_mean_pct | price_rank |
|---|---|---|---|---|---|---|---|---|
| Pimpalgaon Baswant | Nashik | Maharashtra | 104 | 2805.94 | 42.4 | 1802.0 | 55.7 | 1 |
| Khed | Pune | Maharashtra | 66 | 2510.61 | 31.0 | 1802.0 | 39.3 | 2 |
| Bangarpet | Kolar | Karnataka | 213 | 2367.37 | 41.3 | 1802.0 | 31.4 | 3 |
| Manchar | Pune | Maharashtra | 137 | 2121.61 | 46.9 | 1802.0 | 17.7 | 4 |
| Bengaluru | Bengaluru | Karnataka | 416 | 2111.06 | 60.5 | 1802.0 | 17.2 | 5 |
| Junnar(Alephata) | Pune | Maharashtra | 132 | 2104.32 | 105.5 | 1802.0 | 16.8 | 6 |
| Dindori(Vani) | Nashik | Maharashtra | 193 | 2084.38 | 50.8 | 1802.0 | 15.7 | 7 |
| AGRICULTURE PRODUCE MARKET COMITEE CHANDWAD | Nashik | Maharashtra | 67 | 2081.91 | 45.3 | 1802.0 | 15.5 | 8 |
| Dindori | Nashik | Maharashtra | 134 | 2041.68 | 52.9 | 1802.0 | 13.3 | 9 |
| Malharshree Khajgi Krushi Utpann Bajar, Chandanpuri Tal Malegaon, Nashik | Nashik | Maharashtra | 58 | 2040.9 | 50.6 | 1802.0 | 13.3 | 10 |
| Chickkaballapura | Kolar | Karnataka | 127 | 2026.77 | 31.6 | 1802.0 | 12.5 | 11 |
| Gowribidanoor | Kolar | Karnataka | 127 | 1975.98 | 26.2 | 1802.0 | 9.7 | 12 |

## Q04 Price trend for key vegetables (Onion, Tomato, Potato): monthly mean and a 3-month

File: `sql/analytics/q04_commodity_price_trend.sql` · rows: 66 · runtime: 13 ms · status: NEEDS HUMAN VERIFICATION

| commodity_name | price_unit | year_month | n_markets | avg_modal_price | moving_avg_3m | months_in_window |
|---|---|---|---|---|---|---|
| Onion | Rs/quintal | 2025-01 | 37 | 2245.13 | 2245.13 | 1 |
| Onion | Rs/quintal | 2025-02 | 36 | 2334.72 | 2289.93 | 2 |
| Onion | Rs/quintal | 2025-03 | 37 | 1628.96 | 2069.6 | 3 |
| Onion | Rs/quintal | 2025-04 | 37 | 1169.25 | 1710.98 | 3 |
| Onion | Rs/quintal | 2025-05 | 38 | 1101.42 | 1299.88 | 3 |
| Onion | Rs/quintal | 2025-06 | 38 | 1401.92 | 1224.2 | 3 |
| Onion | Rs/quintal | 2025-07 | 37 | 1351.31 | 1284.88 | 3 |
| Onion | Rs/quintal | 2025-08 | 37 | 1397.31 | 1383.51 | 3 |
| Onion | Rs/quintal | 2025-09 | 37 | 1186.15 | 1311.59 | 3 |
| Onion | Rs/quintal | 2025-10 | 38 | 1163.06 | 1248.84 | 3 |
| Onion | Rs/quintal | 2025-11 | 35 | 1246.1 | 1198.44 | 3 |
| Onion | Rs/quintal | 2025-12 | 32 | 1545.17 | 1318.11 | 3 |

## Q05 Highest and lowest reported prices per commodity with market and date

File: `sql/analytics/q05_highest_lowest_prices.sql` · rows: 20 · runtime: 128 ms · status: NEEDS HUMAN VERIFICATION

| commodity_name | price_unit | highest_max_price | highest_market | highest_date | lowest_min_price | lowest_market | lowest_date |
|---|---|---|---|---|---|---|---|
| Bajra(Pearl Millet/Cumbu) | Rs/quintal | 92911.0 | Kalvan | 2025-06-12 | 1000.0 | Malegaon | 2025-07-10 |
| Beans | Rs/quintal | 55000.0 | Kolar | 2025-03-24 | 200.0 | Junnar(Narayangaon) | 2025-04-23 |
| Beetroot | Rs/quintal | 5660.0 | Junnar(Otur) | 2026-08-08 | 200.0 | Junnar(Narayangaon) | 2025-01-20 |
| Bhindi(Ladies Finger) | Rs/quintal | 70000.0 | Pune(Manjri) | 2026-08-01 | 200.0 | Pune | 2025-07-01 |
| Bitter gourd | Rs/quintal | 12000.0 | Pune(Manjri) | 2025-06-06 | 200.0 | Gowribidanoor | 2025-07-11 |
| Bottle gourd | Rs/quintal | 12000.0 | Pune(Khadiki) | 2026-05-28 | 100.0 | Junnar(Narayangaon) | 2025-01-30 |
| Brinjal | Rs/quintal | 15000.0 | Nasik | 2025-11-13 | 100.0 | Junnar(Narayangaon) | 2026-04-01 |
| Cabbage | Rs/quintal | 12500.0 | Nasik | 2025-06-25 | 80.0 | Malur | 2025-05-19 |
| Carrot | Rs/quintal | 10000.0 | Nasik | 2025-09-20 | 150.0 | Chintamani | 2026-02-09 |
| Cauliflower | Rs/quintal | 20000.0 | Pune(Moshi) | 2026-08-11 | 30.0 | Junnar(Otur) | 2025-03-30 |
| Chilly Capsicum | Rs/quintal | 40000.0 | Pune | 2025-01-29 | 190.0 | Nasik | 2025-08-18 |
| Cucumbar(Kheera) | Rs/quintal | 10000.0 | Pune(Manjri) | 2025-06-05 | 100.0 | Chickkaballapura | 2025-03-14 |

## Q06 Cross-market price dispersion: the 15 commodity-months with the highest coefficient of

File: `sql/analytics/q06_price_dispersion.sql` · rows: 15 · runtime: 71 ms · status: NEEDS HUMAN VERIFICATION

| commodity_name | price_unit | year_month | n_markets | mean_of_market_means | stddev_across_markets | cv_across_markets_pct | lowest_market_mean | highest_market_mean | max_min_ratio |
|---|---|---|---|---|---|---|---|---|---|
| Mango | Rs/quintal | 2025-07 | 6 | 1820.15 | 2140.83 | 117.62 | 325.0 | 5382.35 | 16.56 |
| Mango | Rs/quintal | 2026-05 | 7 | 5806.02 | 5405.96 | 93.11 | 900.0 | 13823.53 | 15.36 |
| Mango | Rs/quintal | 2026-07 | 7 | 2001.24 | 1841.87 | 92.04 | 377.06 | 5605.26 | 14.87 |
| Cucumbar(Kheera) | Rs/quintal | 2025-01 | 17 | 1870.4 | 1354.16 | 72.4 | 500.0 | 6478.57 | 12.96 |
| Water Melon | Rs/quintal | 2025-04 | 6 | 1084.24 | 784.54 | 72.36 | 541.67 | 2633.33 | 4.86 |
| Mango | Rs/quintal | 2026-06 | 7 | 3977.15 | 2859.75 | 71.9 | 903.7 | 7642.86 | 8.46 |
| Water Melon | Rs/quintal | 2025-03 | 5 | 1184.75 | 817.81 | 69.03 | 656.25 | 2635.0 | 4.02 |
| Banana | Rs/quintal | 2026-10 | 5 | 2180.22 | 1484.77 | 68.1 | 1090.0 | 4694.44 | 4.31 |
| Cucumbar(Kheera) | Rs/quintal | 2025-02 | 17 | 1547.66 | 1044.0 | 67.46 | 500.0 | 5235.29 | 10.47 |
| Pomegranate | Rs/quintal | 2025-05 | 6 | 5587.33 | 3728.29 | 66.73 | 1025.0 | 12107.14 | 11.81 |
| Maize | Rs/quintal | 2026-08 | 17 | 2934.68 | 1911.36 | 65.13 | 2250.0 | 10050.0 | 4.47 |
| Lime | Rs/quintal | 2025-09 | 6 | 3891.8 | 2451.19 | 62.98 | 1535.71 | 8666.67 | 5.64 |

## Q07 Largest month-over-month changes in the latest month of data (commodities reported in

File: `sql/analytics/q07_month_over_month_changes.sql` · rows: 20 · runtime: 111 ms · status: NEEDS HUMAN VERIFICATION

| commodity_name | price_unit | year_month | n_markets | prev_avg_modal_price | avg_modal_price | mom_change | mom_change_pct | direction |
|---|---|---|---|---|---|---|---|---|
| Green Chilli | Rs/quintal | 2026-10 | 14 | 3013.06 | 4590.42 | 1577.36 | 52.35 | increase |
| Peas Wet | Rs/quintal | 2026-10 | 7 | 6343.52 | 9430.22 | 3086.7 | 48.66 | increase |
| Brinjal | Rs/quintal | 2026-10 | 17 | 1893.71 | 2729.59 | 835.88 | 44.14 | increase |
| Chilly Capsicum | Rs/quintal | 2026-10 | 13 | 2335.02 | 3229.53 | 894.51 | 38.31 | increase |
| Green Peas | Rs/quintal | 2026-10 | 6 | 6687.14 | 8520.29 | 1833.15 | 27.41 | increase |
| Bhindi(Ladies Finger) | Rs/quintal | 2026-10 | 11 | 2570.2 | 3227.13 | 656.93 | 25.56 | increase |
| Ginger(Green) | Rs/quintal | 2026-10 | 10 | 9622.83 | 7218.07 | -2404.76 | -24.99 | decrease |
| Drumstick | Rs/quintal | 2026-10 | 9 | 3388.66 | 4215.04 | 826.38 | 24.39 | increase |
| Arhar (Tur/Red Gram)(Whole) | Rs/quintal | 2026-10 | 7 | 6773.92 | 8160.48 | 1386.56 | 20.47 | increase |
| Cabbage | Rs/quintal | 2026-10 | 16 | 888.49 | 725.83 | -162.66 | -18.31 | decrease |
| Beans | Rs/quintal | 2026-10 | 16 | 3798.05 | 4455.05 | 657.0 | 17.3 | increase |
| Rice | Rs/quintal | 2026-10 | 5 | 5332.8 | 6190.67 | 857.87 | 16.09 | increase |

## Q08 Composition-adjusted ("like-for-like") month-over-month change versus the simple

File: `sql/analytics/q08_like_for_like_mom.sql` · rows: 21 · runtime: 144 ms · status: NEEDS HUMAN VERIFICATION

| commodity_name | year_month | markets_current_month | matched_markets | simple_mom_pct | like_for_like_mom_pct | composition_effect_pct_points |
|---|---|---|---|---|---|---|
| Onion | 2025-02 | 36 | 36 | 3.99 | 3.6 | 0.39 |
| Onion | 2025-03 | 37 | 35 | -30.23 | -28.25 | -1.98 |
| Onion | 2025-04 | 37 | 34 | -28.22 | -27.5 | -0.72 |
| Onion | 2025-05 | 38 | 37 | -5.8 | -6.44 | 0.64 |
| Onion | 2025-06 | 38 | 38 | 27.28 | 25.33 | 1.95 |
| Onion | 2025-07 | 37 | 37 | -3.61 | -4.39 | 0.78 |
| Onion | 2025-08 | 37 | 37 | 3.4 | 5.74 | -2.34 |
| Onion | 2025-09 | 37 | 36 | -15.11 | -17.04 | 1.93 |
| Onion | 2025-10 | 38 | 37 | -1.95 | 0.42 | -2.37 |
| Onion | 2025-11 | 35 | 34 | 7.14 | 11.07 | -3.93 |
| Onion | 2025-12 | 32 | 31 | 24.0 | 20.57 | 3.43 |
| Onion | 2026-01 | 34 | 32 | -9.12 | -9.71 | 0.59 |

## Q09 Daily all-market Tomato price with 7-day and 30-day rolling averages for the last 60

File: `sql/analytics/q09_rolling_averages.sql` · rows: 60 · runtime: 151 ms · status: NEEDS HUMAN VERIFICATION

| commodity_name | price_unit | full_date | n_markets | avg_modal_price | rolling_7d_avg | rolling_30d_avg | pct_vs_30d_avg |
|---|---|---|---|---|---|---|---|
| Tomato | Rs/quintal | 2026-09-02 | 7 | 1312.14 | 1209.03 | 1247.01 | 5.2 |
| Tomato | Rs/quintal | 2026-09-03 | 7 | 1122.86 | 1238.61 | 1231.08 | -8.8 |
| Tomato | Rs/quintal | 2026-09-04 | 7 | 1493.57 | 1305.73 | 1233.31 | 21.1 |
| Tomato | Rs/quintal | 2026-09-05 | 6 | 1104.33 | 1313.0 | 1225.38 | -9.9 |
| Tomato | Rs/quintal | 2026-09-06 | 10 | 1278.5 | 1318.24 | 1222.85 | 4.6 |
| Tomato | Rs/quintal | 2026-09-07 | 11 | 1281.82 | 1297.96 | 1224.18 | 4.7 |
| Tomato | Rs/quintal | 2026-09-08 | 8 | 1333.13 | 1275.19 | 1224.9 | 8.8 |
| Tomato | Rs/quintal | 2026-09-09 | 7 | 1310.14 | 1274.91 | 1222.4 | 7.2 |
| Tomato | Rs/quintal | 2026-09-10 | 9 | 1195.0 | 1285.21 | 1213.32 | -1.5 |
| Tomato | Rs/quintal | 2026-09-11 | 11 | 1260.0 | 1251.85 | 1208.57 | 4.3 |
| Tomato | Rs/quintal | 2026-09-12 | 5 | 950.0 | 1229.8 | 1195.49 | -20.5 |
| Tomato | Rs/quintal | 2026-09-13 | 6 | 1326.0 | 1236.58 | 1196.17 | 10.9 |

## Q10 Seasonal pattern: calendar-month price index (100 = commodity's mean of monthly averages)

File: `sql/analytics/q10_seasonal_patterns.sql` · rows: 8 · runtime: 53 ms · status: NEEDS HUMAN VERIFICATION

| commodity_name | price_unit | jan | feb | mar | apr | may | jun | jul | aug | sep | oct | nov | dec | min_years_per_month |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Brinjal | Rs/quintal | 88.6 | 80.7 | 68.4 | 67.3 | 84.8 | 116.4 | 111.0 | 88.0 | 86.1 | 113.3 | 150.5 | 144.9 | 1 |
| Cabbage | Rs/quintal | 89.2 | 71.4 | 61.1 | 60.1 | 88.9 | 136.0 | 128.6 | 103.4 | 91.3 | 96.7 | 140.1 | 133.1 | 1 |
| Cauliflower | Rs/quintal | 77.6 | 74.9 | 67.0 | 81.3 | 108.8 | 120.8 | 121.6 | 108.5 | 103.5 | 100.4 | 143.9 | 91.7 | 1 |
| Garlic | Rs/quintal | 148.1 | 100.3 | 83.7 | 88.0 | 94.4 | 101.3 | 103.3 | 107.6 | 116.1 | 105.5 | 70.6 | 81.1 | 1 |
| Green Chilli | Rs/quintal | 111.6 | 113.9 | 112.3 | 95.3 | 91.4 | 97.8 | 112.7 | 99.0 | 77.0 | 103.8 | 87.1 | 98.0 | 1 |
| Onion | Rs/quintal | 109.9 | 104.9 | 80.4 | 64.4 | 65.1 | 88.1 | 100.7 | 124.1 | 151.7 | 142.5 | 75.1 | 93.1 | 1 |
| Potato | Rs/quintal | 102.3 | 96.0 | 89.5 | 88.3 | 96.4 | 101.1 | 99.5 | 97.9 | 100.9 | 105.5 | 120.0 | 102.8 | 1 |
| Tomato | Rs/quintal | 97.4 | 63.2 | 61.7 | 71.2 | 103.7 | 120.6 | 113.0 | 115.5 | 84.6 | 80.6 | 125.9 | 162.5 | 1 |

## Q11 Reporting coverage of each market over the last 3 months of data: reporting days versus

File: `sql/analytics/q11_reporting_coverage.sql` · rows: 164 · runtime: 104 ms · status: NEEDS HUMAN VERIFICATION

| state | district | market_name | year_month | reporting_days | days_in_month | district_trading_days | calendar_coverage_pct | trading_day_coverage_pct | commodities_reported |
|---|---|---|---|---|---|---|---|---|---|
| Karnataka | Kolar | Srinivasapur | 2026-09 | 0 | 30 | 30 | 0.0 | 0.0 | 0 |
| Maharashtra | Pune | Indapur(Bhigwan) | 2026-08 | 0 | 31 | 31 | 0.0 | 0.0 | 0 |
| Maharashtra | Nashik | Shri Rameshwar Krushi Market, M.Nagar, Tal Deola, Dist Nashik | 2026-08 | 1 | 31 | 31 | 3.2 | 3.2 | 1 |
| Maharashtra | Pune | Indapur(Bhigwan) | 2026-09 | 1 | 30 | 30 | 3.3 | 3.3 | 1 |
| Maharashtra | Nashik | Shivsiddha Govind Producer Company Ltd Sanchalit Khajgi Krush Utpann Bajar, Samati-Nashik | 2026-08 | 2 | 31 | 31 | 6.5 | 6.5 | 1 |
| Maharashtra | Nashik | AGRICULTURE PRODUCE MARKET COMITEE CHANDWAD | 2026-09 | 2 | 30 | 30 | 6.7 | 6.7 | 1 |
| Maharashtra | Pune | Bhor | 2026-09 | 2 | 30 | 30 | 6.7 | 6.7 | 2 |
| Maharashtra | Pune | Dound | 2026-09 | 2 | 30 | 30 | 6.7 | 6.7 | 4 |
| Maharashtra | Pune | Junnar(Bhlhe) | 2026-09 | 2 | 30 | 30 | 6.7 | 6.7 | 3 |
| Maharashtra | Nashik | Premium Krushi Utpanna Bazar, Nashik | 2026-10 | 3 | 31 | 31 | 9.7 | 9.7 | 4 |
| Maharashtra | Pune | Bhor | 2026-10 | 3 | 31 | 31 | 9.7 | 9.7 | 2 |
| Maharashtra | Pune | Dound | 2026-08 | 3 | 31 | 31 | 9.7 | 9.7 | 4 |

## Q12 Longest reporting gaps (> 14 days without any report) per market.

File: `sql/analytics/q12_reporting_gaps.sql` · rows: 73 · runtime: 20 ms · status: NEEDS HUMAN VERIFICATION

| state | district | market_name | last_report_before_gap | first_report_after_gap | gap_days |
|---|---|---|---|---|---|
| Maharashtra | Pune | Nira(Saswad) | 2025-01-22 | 2025-10-15 | 265 |
| Maharashtra | Nashik | Premium Krushi Utpanna Bazar | 2025-01-06 | 2025-08-23 | 228 |
| Maharashtra | Pune | Indapur(Bhigwan) | 2025-09-21 | 2026-05-03 | 223 |
| Maharashtra | Pune | Indapur(Nimgaon Ketki) | 2025-03-03 | 2025-09-06 | 186 |
| Maharashtra | Nashik | Perfect Krishi Market Yard | 2025-11-03 | 2026-04-29 | 176 |
| Maharashtra | Nashik | Premium Krushi Utpanna Bazar | 2025-11-05 | 2026-04-15 | 160 |
| Maharashtra | Pune | Bhor | 2025-11-01 | 2026-03-28 | 146 |
| Maharashtra | Pune | Nira(Saswad) | 2025-10-15 | 2026-03-11 | 146 |
| Maharashtra | Nashik | Dindori | 2025-11-03 | 2026-03-24 | 140 |
| Maharashtra | Pune | Nira | 2026-02-04 | 2026-06-16 | 131 |
| Maharashtra | Pune | Nira | 2025-10-14 | 2026-02-04 | 112 |
| Karnataka | Kolar | Srinivasapur | 2025-01-22 | 2025-05-11 | 108 |

## Q13 Within-report price spread (max - min) relative to the modal price, by commodity group

File: `sql/analytics/q13_intraday_spread.sql` · rows: 11 · runtime: 64 ms · status: NEEDS HUMAN VERIFICATION

| commodity_group | n_observations | n_commodities | avg_spread_pct_of_modal | median_spread_pct | pct_reports_with_zero_spread |
|---|---|---|---|---|---|
| Fruits | 16829 | 23 | 66.0 | 62.5 | 13.9 |
| Vegetables | 86290 | 45 | 60.3 | 54.5 | 3.8 |
| Dry fruits & nuts | 48 | 2 | 59.7 | 67.7 | 0.0 |
| Spices & condiments | 2376 | 10 | 53.1 | 31.6 | 10.3 |
| Other | 1 | 1 | 28.6 | 28.6 | 0.0 |
| Oilseeds | 2589 | 10 | 19.4 | 14.7 | 11.7 |
| Pulses | 7452 | 17 | 18.5 | 11.5 | 13.6 |
| Cereals & millets | 11416 | 11 | 16.4 | 11.9 | 11.3 |
| Plantation crops | 18 | 2 | 14.9 | 11.8 | 0.0 |
| Fibres | 16 | 2 | 6.6 | 0.0 | 62.5 |
| Sugar & jaggery | 546 | 2 | 6.3 | 3.6 | 8.8 |

## Q14 Grade premium: FAQ versus Non-FAQ modal price where both grades were reported for the

File: `sql/analytics/q14_grade_premium.sql` · rows: 6 · runtime: 26 ms · status: NEEDS HUMAN VERIFICATION

| commodity_name | price_unit | matched_pairs | n_markets | avg_faq_modal | avg_non_faq_modal | avg_faq_premium_pct |
|---|---|---|---|---|---|---|
| Wheat | Rs/quintal | 275 | 12 | 2656.59 | 2327.21 | 14.9 |
| Maize | Rs/quintal | 188 | 16 | 2339.21 | 2214.41 | 5.7 |
| Bajra(Pearl Millet/Cumbu) | Rs/quintal | 182 | 12 | 2923.32 | 2461.68 | 19.8 |
| Bengal Gram(Gram)(Whole) | Rs/quintal | 120 | 12 | 5913.11 | 5306.98 | 11.7 |
| Green Gram(Moong)(Whole) | Rs/quintal | 56 | 9 | 9954.13 | 7686.21 | 33.3 |
| Jowar(Sorghum) | Rs/quintal | 38 | 2 | 4403.92 | 3507.63 | 25.3 |

## Q15 Year-over-year comparison on the same calendar months present in both years

File: `sql/analytics/q15_year_over_year.sql` · rows: 25 · runtime: 78 ms · status: NEEDS HUMAN VERIFICATION

| commodity_name | price_unit | avg_modal_prev_year | avg_modal_latest_year | yoy_change_pct | n_observations |
|---|---|---|---|---|---|
| Onion | Rs/quintal | 1508.12 | 1989.01 | 31.9 | 8846 |
| Tomato | Rs/quintal | 1342.2 | 1489.75 | 11.0 | 4735 |
| Cucumbar(Kheera) | Rs/quintal | 1737.76 | 1773.07 | 2.0 | 4261 |
| Brinjal | Rs/quintal | 2529.81 | 2242.17 | -11.4 | 4231 |
| Cabbage | Rs/quintal | 804.72 | 950.25 | 18.1 | 4151 |
| Cauliflower | Rs/quintal | 1335.92 | 1360.14 | 1.8 | 4010 |
| Green Chilli | Rs/quintal | 3844.25 | 4065.65 | 5.8 | 3758 |
| Beans | Rs/quintal | 4426.62 | 4442.54 | 0.4 | 3558 |
| Bitter gourd | Rs/quintal | 3035.22 | 2867.37 | -5.5 | 3499 |
| Bottle gourd | Rs/quintal | 1795.58 | 1702.18 | -5.2 | 3401 |
| Ridgeguard(Tori) | Rs/quintal | 3281.18 | 2918.61 | -11.0 | 3355 |
| Carrot | Rs/quintal | 1941.96 | 2144.71 | 10.4 | 3304 |

## Q16 Market reporting activity: observations, commodities and reporting days per market.

File: `sql/analytics/q16_market_report_activity.sql` · rows: 73 · runtime: 111 ms · status: NEEDS HUMAN VERIFICATION

| state | district | market_name | raw_name_count | needs_review | n_observations | n_commodities | reporting_days | first_report | last_report | pct_of_state_reports | rank_in_state |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Karnataka | Kolar | Bangarpet | 2 | False | 5169 | 72 | 476 | 2025-01-01 | 2026-10-31 | 17.32 | 1 |
| Karnataka | Kolar | Kolar | 2 | False | 4427 | 36 | 489 | 2025-01-01 | 2026-10-30 | 14.83 | 2 |
| Karnataka | Bengaluru | Bengaluru | 1 | False | 3627 | 39 | 174 | 2026-04-01 | 2026-10-31 | 12.15 | 3 |
| Karnataka | Kolar | Chickkaballapura | 2 | False | 3407 | 42 | 293 | 2025-01-01 | 2026-05-27 | 11.42 | 4 |
| Karnataka | Bengaluru | Binny Mill (FF&V) Bengaluru | 1 | True | 3214 | 45 | 113 | 2026-06-01 | 2026-10-31 | 10.77 | 5 |
| Karnataka | Kolar | Chintamani | 2 | False | 2819 | 45 | 382 | 2025-01-01 | 2026-05-27 | 9.45 | 6 |
| Karnataka | Kolar | Gowribidanoor | 2 | False | 2728 | 43 | 256 | 2025-01-01 | 2026-05-27 | 9.14 | 7 |
| Karnataka | Bengaluru | Binny Mill (F&V), Bengaluru | 1 | True | 2374 | 44 | 83 | 2026-04-01 | 2026-07-21 | 7.95 | 8 |
| Karnataka | Kolar | Malur | 2 | False | 728 | 53 | 376 | 2025-01-01 | 2026-10-31 | 2.44 | 9 |
| Karnataka | Kolar | Bhagepalli | 1 | False | 551 | 28 | 139 | 2025-11-06 | 2026-05-27 | 1.85 | 10 |
| Karnataka | Kolar | Mulbagal | 1 | True | 377 | 15 | 170 | 2026-04-03 | 2026-10-30 | 1.26 | 11 |
| Karnataka | Kolar | Srinivasapur | 2 | False | 260 | 5 | 161 | 2025-01-01 | 2026-10-31 | 0.87 | 12 |

## Q17 Day-to-day price volatility: standard deviation of daily log changes of the modal price

File: `sql/analytics/q17_price_volatility.sql` · rows: 52 · runtime: 290 ms · status: NEEDS HUMAN VERIFICATION

| commodity_name | price_unit | n_changes | n_markets | volatility_pct | mean_abs_change_pct |
|---|---|---|---|---|---|
| Grapes | Rs/quintal | 637 | 6 | 41.83 | 14.85 |
| Lime | Rs/quintal | 1344 | 11 | 32.39 | 16.02 |
| Mango | Rs/quintal | 581 | 11 | 31.82 | 19.89 |
| Knool Khol | Rs/quintal | 972 | 9 | 31.17 | 20.03 |
| Capsicum | Rs/quintal | 869 | 8 | 29.18 | 17.29 |
| Cabbage | Rs/quintal | 4324 | 21 | 27.53 | 16.22 |
| Mango (Raw-Ripe) | Rs/quintal | 813 | 9 | 26.77 | 18.88 |
| Brinjal | Rs/quintal | 4347 | 26 | 26.33 | 17.78 |
| Seetapal | Rs/quintal | 513 | 6 | 26.05 | 16.87 |
| Cauliflower | Rs/quintal | 4141 | 19 | 25.4 | 16.51 |
| Cucumbar(Kheera) | Rs/quintal | 4396 | 23 | 24.89 | 16.07 |
| Chilly Capsicum | Rs/quintal | 3357 | 16 | 24.8 | 15.82 |

## Q18 Monthly observation counts with change versus the previous month and markets active,

File: `sql/analytics/q18_monthly_rowcount_changes.sql` · rows: 22 · runtime: 31 ms · status: NEEDS HUMAN VERIFICATION

| year_month | n_observations | prev_n_observations | observations_change_pct | reporting_markets | markets_in_active_span | commodities | reporting_days | flag |
|---|---|---|---|---|---|---|---|---|
| 2025-01 | 6411 |  |  | 51 | 51 | 113 | 31 | ok |
| 2025-02 | 5590 | 6411.0 | -12.8 | 48 | 52 | 111 | 28 | ok |
| 2025-03 | 6161 | 5590.0 | 10.2 | 49 | 53 | 102 | 31 | ok |
| 2025-04 | 5987 | 6161.0 | -2.8 | 51 | 55 | 102 | 30 | ok |
| 2025-05 | 6042 | 5987.0 | 0.9 | 52 | 55 | 109 | 31 | ok |
| 2025-06 | 6219 | 6042.0 | 2.9 | 52 | 56 | 111 | 30 | ok |
| 2025-07 | 6106 | 6219.0 | -1.8 | 50 | 55 | 109 | 31 | ok |
| 2025-08 | 5442 | 6106.0 | -10.9 | 51 | 55 | 100 | 31 | ok |
| 2025-09 | 6311 | 5442.0 | 16.0 | 54 | 56 | 107 | 30 | ok |
| 2025-10 | 5345 | 6311.0 | -15.3 | 53 | 56 | 93 | 31 | ok |
| 2025-11 | 4686 | 5345.0 | -12.3 | 49 | 57 | 99 | 30 | ok |
| 2025-12 | 5397 | 4686.0 | 15.2 | 45 | 57 | 101 | 31 | ok |
