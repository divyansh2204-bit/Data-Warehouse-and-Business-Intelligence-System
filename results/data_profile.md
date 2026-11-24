# Raw data profile

Generated 2026-11-24 13:57 by `scripts/profile_raw.py` from `data/raw/`.

## Files

| source_file | rows | first_date | last_date | states | districts | raw_markets | commodities |
|---|---|---|---|---|---|---|---|
| bengaluru.csv | 9220 | 2026-04-01 | 2026-10-31 | 1 | 1 | 3 | 83 |
| kolar.csv | 20699 | 2025-01-01 | 2026-10-31 | 1 | 1 | 18 | 102 |
| nashik.csv | 33685 | 2025-01-01 | 2026-10-31 | 1 | 1 | 83 | 75 |
| pune.csv | 84889 | 2025-01-01 | 2026-10-31 | 1 | 1 | 67 | 97 |

Total rows: **148,493**

## Columns

| column | blank_values | distinct_values | values_with_leading_trailing_or_double_space |
|---|---|---|---|
| Arrival_Date | 0 | 669 | 0 |
| Commodity | 0 | 168 | 0 |
| Commodity_Code | 0 | 148 | 0 |
| District | 0 | 4 | 0 |
| Grade | 0 | 8 | 0 |
| Market | 0 | 171 | 16260 |
| Max_Price | 0 | 4390 | 0 |
| Min_Price | 0 | 2856 | 0 |
| Modal_Price | 0 | 3675 | 0 |
| State | 0 | 2 | 0 |
| Variety | 0 | 160 | 0 |

## Dates

- Unparseable dates: 0
- Range: 2025-01-01 to 2026-10-31
- Distinct dates: 669

Rows per month:

| month | rows |
|---|---|
| 2025-01 | 6429 |
| 2025-02 | 5600 |
| 2025-03 | 6196 |
| 2025-04 | 6007 |
| 2025-05 | 6061 |
| 2025-06 | 6239 |
| 2025-07 | 6122 |
| 2025-08 | 5460 |
| 2025-09 | 6329 |
| 2025-10 | 5367 |
| 2025-11 | 5106 |
| 2025-12 | 5405 |
| 2026-01 | 5153 |
| 2026-02 | 5753 |
| 2026-03 | 6701 |
| 2026-04 | 8142 |
| 2026-05 | 8233 |
| 2026-06 | 7999 |
| 2026-07 | 8300 |
| 2026-08 | 12904 |
| 2026-09 | 7508 |
| 2026-10 | 7479 |

## Prices

- Non-numeric price values: 0
- Rows with any zero/negative price: 8
- Rows with Min > Max: 1
- Rows with Modal outside [Min, Max] (Min <= Max): 15
- Rows with non-integer prices: 111
- **No price-unit column exists.** Units are inferred per commodity in `data/reference/commodity_reference.csv` (NEEDS HUMAN VERIFICATION).

## Categorical attributes

Grade distribution:

| grade | rows |
|---|---|
| Local | 119928 |
| FAQ | 16289 |
| Non-FAQ | 8428 |
| Medium | 2420 |
| Small | 669 |
| Large | 479 |
| Ref grade-1 | 262 |
| Ref grade-2 | 18 |

Variety: 160 distinct values; 'Other' in 70.9% of rows.

## Commodity names per code

148 codes, 168 distinct names; 19 codes have more than one spelling:

| commodity_code | spellings |
|---|---|
| 14 | Sunflower / Sunflower/Sunflower Seed |
| 165 | Green Avare (W) / Green Avare(W) |
| 172 | Mango (Raw-Ripe) / Mango(Raw-Ripe) |
| 182 | Jack Fruit / Jack Fruit(Ripe) |
| 2 | Paddy(Common) / Paddy(Dhan)(Common) |
| 260 | Arhar Dal(Tur Dal) / Red gram split/Arhar dal/Tur dal |
| 263 | Bengal Gram Dal (Chana Dal) / Bengal Gram Dal(Chana Dal) |
| 264 | Black Gram Dal (Urd Dal) / Black Gram Dal(Urd Dal) |
| 265 | Green Gram Dal (Moong Dal) / Green Gram Dal(Moong Dal) |
| 296 | Elephant Yam (Suran) / Elephant Yam(Suran)/Amorphophallus |
| 298 | French Beans (Frasbean) / French Beans(Frasbean) |
| 30 | Ragi (Finger Millet) / Ragi(Finger Millet) |
| 302 | Little gourd (Kundru) / Little gourd(Kundru) |
| 303 | Pointed gourd (Parval) / Pointed gourd(Parval) |
| 49 | Arhar (Tur/Red Gram)(Whole) / Arhar(Tur/Red Gram)(Whole) / Red gram/Arhar/Tur(whole) |
| 63 | Lentil (Masur)(Whole) / Lentil(Masur)(Whole) |
| 8 | Black Gram (Urd Beans)(Whole) / Black Gram(Urd Beans)(Whole) |
| 9 | Green Gram (Moong)(Whole) / Green Gram(Moong)(Whole) |
| 92 | Cowpea (Lobia/Karamani) / Cowpea(Lobia/Karamani) |

## Market names

- Raw market names: 171
- After whitespace/APMC-affix normalisation: 73
- Raw names with leading/trailing whitespace: 42

Naming eras for the largest market (example):

| Market | first | last | rows |
|---|---|---|---|
| 'APMC Pune ' | 2026-08-01 00:00:00 | 2026-10-31 00:00:00 | 2562 |
| 'Pune' | 2025-01-01 00:00:00 | 2025-11-04 00:00:00 | 9885 |
| 'Pune APMC' | 2025-11-01 00:00:00 | 2026-09-02 00:00:00 | 9311 |

## Duplicates and grain

Candidate grain: (date, market, commodity code, variety, grade).

| check | raw market names | after market-name normalisation |
|---|---|---|
| exact duplicate rows (grain + prices) | 58 | 4,076 |
| conflicting groups (same grain, different prices) | 412 | 420 |
| rows in conflicting groups | 824 | 840 |

Exact duplicates appear only once market names are normalised: the same report is published under two name variants during the renaming windows (around Nov 2025 and Aug 2026).

## Price units (inferred)

| price_unit | codes | rows |
|---|---|---|
| Rs/head | 7 | 368 |
| Rs/quintal | 125 | 131646 |
| Unverified | 16 | 16479 |

Non-quintal / unverified commodities:

| commodity_code | canonical_name | price_unit | median_modal_price | unit_notes |
|---|---|---|---|---|
| 43 | Coriander(Leaves) | Unverified | 20.0 | Leafy herb; median ~Rs 20 with values up to ~21,000 suggests mixed per-bunch and per-quintal reporting |
| 46 | Methi(Leaves) | Unverified | 800.0 | Leafy vegetable; very wide spread (Rs 2 to 7,000) suggests mixed units |
| 125 | Hippe Seed | Unverified | 7.0 | Single observation at Rs 7; unit unclear |
| 138 | Coconut | Unverified | 25000.0 | Coconut is commonly quoted per 1000 nuts |
| 161 | Raddish | Unverified | 700.0 | Mixed units by market: Pune-district markets report ~Rs 4-40 (likely per bunch/piece), others ~Rs 300-4,200 (per quintal) |
| 200 | Tender Coconut | Unverified | 4000.0 | Tender coconut is commonly quoted per 100 or 1000 nuts |
| 212 | Cow | Rs/head | 35000.0 | Livestock: price per animal |
| 213 | Ox | Rs/head | 30000.0 | Livestock: price per animal |
| 214 | Bull | Rs/head | 31000.0 | Livestock: price per animal |
| 215 | Calf | Rs/head | 32500.0 | Livestock: price per animal |
| 217 | She Buffalo | Rs/head | 35000.0 | Livestock: price per animal |
| 218 | Sheep | Rs/head | 9000.0 | Livestock: price per animal |
| 219 | Goat | Rs/head | 11000.0 | Livestock: price per animal |
| 228 | Rose(Loose)) | Unverified | 5500.0 | Loose flower; very wide spread (Rs 15 to 16,000) suggests mixed units |
| 229 | Jasmine | Unverified | 400.0 | Loose flower; unit frequently per kg |
| 230 | Kakada | Unverified | 15000.0 | Loose flower; very wide spread (Rs 125 to 50,000) suggests mixed units |
| 231 | Chrysanthemum(Loose) | Unverified | 4500.0 | Loose flower; very wide spread (Rs 25 to 20,000) suggests mixed units |
| 232 | Astera | Unverified | 15.0 | Loose flower; median ~Rs 15 suggests per-kg or per-bunch reporting |
| 235 | Marigold(Calcutta) | Unverified | 1500.0 | Loose flower; very wide spread (Rs 8 to 9,000) suggests mixed units |
| 248 | Rajgir | Unverified | 6.0 | Leafy vegetable; median price ~Rs 6 suggests per-bunch reporting |
| 342 | Spinach | Unverified | 8.0 | Leafy vegetable; median price ~Rs 8 suggests per-bunch reporting |
| 358 | Onion Green | Unverified | 15.0 | Leafy vegetable; median price ~Rs 15 suggests per-bunch reporting |
| 360 | Mint(Pudina) | Unverified | 5.0 | Leafy herb; median price ~Rs 5 suggests per-bunch reporting |
