# Version 1.1 smoke test: expected values

Expected results of the seventeen v1.1 `EVALUATE`s at the end of `dax/measures.dax`, for data of 2026-12-22. They are recomputed from `data/processed` with pandas, independently of the DAX (`qa/check_headlines.py`), and checked on every run of that script. Regenerate this file after a data change with `python qa/check_headlines.py --print-v11` (keep this introduction).

**How to check in Desktop.** Paste `dax/measures.dax` into DAX query view and run it. For each v1.1 result, either compare it by eye with the table below, or copy the results with their header rows into `qa/dax_result.tsv`, one after another (a blank line between them is optional), and run `python qa/check_headlines.py --dax qa/dax_result.tsv`. Each result is detected and compared on its own at full precision (the `Data tier`, `Group`, `Join` or `Page` column says which table it is; Home texts are compared character by character); a result that can't be compared is named and makes the run exit 2.

**Reading the tables.**
- `-` = blank in DAX: no value, never a guess. Skopje, Athens, Pristina and Bucharest have no Official € level (index only; Bucharest's index is Official since 2026-12-22); Tirana has no Official price source. With All data, Skopje (NBRM average asking price, Q3 2024, carried by the NBRM index), Pristina (listings average, 2024-Q4, carried by the KAS index, from 2018), Athens (Spitogatos asking price, Athens centre, 2026-Q1, carried by the Bank of Greece index), Bucharest and Tirana (Deloitte points, 2022–2025 and 2024–2025) gain € values; their index measures stay blank or Official.
- Percentages: the change rounded to a whole percent (joins: one decimal). 12-month changes compare each city's latest index quarter with the same quarter a year earlier; for Bucharest with All data, the last two annual points (2024 to 2025); for Tirana with All data, the Bank of Albania survey index over its own latest 12 months (Q2 2025 to Q2 2026), an estimate that never sets the group's common window. With All data, Tirana's index (2013 = 100, used as published in euro terms) also enters sections 1 and 4 as an estimate.
- Group medians: each city on its own base year. Groups follow membership today (`city_groups.csv`). The gap is the group's median minus its opposite's (non-EU for EU, ...), in index points.
- Home (the story page, `home.md`): always Official data for all capitals. The strip: the median kg of gold for 70 m² (each capital's first year with a € level, then latest), the median years of average net pay (first year with a € level and a wage, then latest), and the median 12-month change in € and in gold; the small print names the count and the later base years.
- Section 1 (Gold or apartment): four views (tier · group · highlighted capital). Without a highlight the chart shows the group median: the apartment line is the median of the capitals' € indices, each on its own base year, up to the last quarter every one of them has reached; gold is on 2010. With a capital highlighted, both lines are on its base year and end at its latest quarter. The texts are compared character by character.
- Section 2 (Kilograms of gold): three views (tier · group). Counts, the median kg of gold for 70 m² (each capital's first year with a € level, then latest), and the header, conclusion and how-to-read texts, compared character by character. The conclusion (biggest drop, least and most gold today) uses Official levels only, in both tiers.
- Joins: average yearly growth of the apartment € index, from up to 3 years before the join year to the join year, and from the join year to up to 3 complete years after; non-joiners = capitals outside the group today with data in all three years. Bulgaria's euro entry (2026) is too recent: no complete year after it.
- Questions ("Start with a question"): four views (tier · group). Each answer is an opening, line 1 and line 2, compared character by character with their estimate markup (`<span style='color:#9A7B45;'>…(estimate)</span>`). Q1 and Q4 use Official data and follow the group; Q6 uses Official data for all capitals; Q2, Q3 (line 1) and Q5 follow both. Counts on price in salaries use the rounded value: below 100 "wages rose faster", above 100 slower, 100 (0%) "about even" (named). Q5 with All data lists the All-data annual changes as "Estimates: …". Q5 uses one common 12-month window per group (the latest quarter all its capitals with quarterly data have), named in line 1; gold's change is the same in every group with the same window. Q4 line 1 counts the side its opening names. "changed by All data" appears only when All data is on and the answer differs from the Official one.
- City profile (hidden page, `city-profile.md`): every capital in both tiers, one row per tier · capital. The group is always All capitals: the 12-month change uses the window all capitals share (the section 5 value), ranks count every capital with a value in the tier (1 = least gold, fewest years). Texts compared character by character.

## v1.1 cities, Official

| city | Level base year | Kg of gold per 70 m² (base year) | Kg of gold per 70 m² (latest) | Years of average net salary per 70 m² (base year) | Years of average net salary per 70 m² (latest) | Years of minimum net salary per 70 m² (base year) | Years of minimum net salary per 70 m² (latest) | 12-month change in € | 12-month change in gold | 12-month change in salaries | € level tier | Dumbbell second source | Dumbbell second source label |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Skopje | - | - | - | - | - | - | - | +10% | −12% | +5% | - | - | - |
| Belgrade | 2010 | 3.43 | 1.66 | 25.6 | 17.1 | 45.4 | 31.3 | +6% | −21% | −2% | Official | - | - |
| Sofia | 2010 | 1.89 | 1.40 | 17.5 | 11.1 | 48.1 | 31.3 | +13% | −16% | 0% | Official | - | - |
| Zagreb | 2010 | 3.97 | 1.97 | 13.4 | 13.4 | 32.8 | 25.7 | +19% | −11% | +13% | Official | - | - |
| Ljubljana | 2010 | 7.36 | 3.16 | 18.9 | 19.6 | 35.5 | 32.9 | +6% | −21% | +1% | Official | - | - |
| Bucharest | - | - | - | - | - | - | - | +9% | −18% | −2% | - | - | - |
| Athens | - | - | - | - | - | - | - | +5% | −22% | −1% | - | - | - |
| Tirana | - | - | - | - | - | - | - | - | - | - | - | - | - |
| Sarajevo | 2015 | 1.83 | 1.30 | 13.1 | 14.9 | - | - | +4% | −17% | −2% | Official | - | - |
| Podgorica | 2010 | 2.68 | 1.49 | 13.4 | 12.3 | - | - | +18% | −6% | −4% | Official | - | - |
| Pristina | - | - | - | - | - | - | - | +12% | −10% | −9% | - | - | - |

## v1.1 groups, Official

| group | Price in gold (latest), group median | Price in salaries (latest), group median | Kg of gold (latest), group median | Years of average salary (latest), group median | 12-month change in €, group median | Cities cheaper in gold | Cities where apartments beat wages | Group gap in gold | Group gap in salaries |
|---|---|---|---|---|---|---|---|---|---|
| All capitals | 49.0 | 91.7 | 1.57 | 14.1 | +11% | 10 | 3 | - | - |
| EU | 43.0 | 99.9 | 1.97 | 13.4 | +9% | 5 | 2 | -10.1 | 8.2 |
| non-EU | 53.1 | 91.7 | 1.49 | 14.9 | +13% | 5 | 1 | 10.1 | -8.2 |
| NATO | 49.7 | 91.8 | 1.73 | 12.9 | +13% | 7 | 2 | 1.3 | 8.6 |
| non-NATO | 48.3 | 83.2 | 1.48 | 16.0 | +6% | 3 | 1 | -1.3 | -8.6 |
| uses the euro | 46.3 | 95.9 | 1.73 | 12.9 | +10% | 6 | 2 | -4.4 | 16.7 |
| non-euro | 50.7 | 79.1 | 1.48 | 16.0 | +11% | 4 | 1 | 4.4 | -16.7 |

## v1.1 cities, All data

| city | Level base year | Kg of gold per 70 m² (base year) | Kg of gold per 70 m² (latest) | Years of average net salary per 70 m² (base year) | Years of average net salary per 70 m² (latest) | Years of minimum net salary per 70 m² (base year) | Years of minimum net salary per 70 m² (latest) | 12-month change in € | 12-month change in gold | 12-month change in salaries | € level tier | Dumbbell second source | Dumbbell second source label |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Skopje | 2010 | 2.56 | 1.36 | 19.0 | 17.4 | 41.6 | 33.0 | +10% | −12% | +5% | All data | - | - |
| Belgrade | 2010 | 3.43 | 1.66 | 25.6 | 17.1 | 45.4 | 31.3 | +6% | −21% | −2% | Official | 1.64 | Deloitte Property Index (15th edition), €2,923/m², 2025 |
| Sofia | 2010 | 1.89 | 1.40 | 17.5 | 11.1 | 48.1 | 31.3 | +13% | −16% | 0% | Official | - | - |
| Zagreb | 2010 | 3.97 | 1.97 | 13.4 | 13.4 | 32.8 | 25.7 | +19% | −11% | +13% | Official | - | - |
| Ljubljana | 2010 | 7.36 | 3.16 | 18.9 | 19.6 | 35.5 | 32.9 | +6% | −21% | +1% | Official | 3.09 | Deloitte Property Index (14th edition), €5,500/m², 2024 |
| Bucharest | 2022 | 2.16 | 1.24 | 13.0 | 10.2 | - | - | +9% | −18% | −2% | All data | - | - |
| Athens | 2010 | 4.68 | 1.42 | 7.5 | 8.0 | - | - | +5% | −22% | −1% | All data | - | - |
| Tirana | 2024 | 1.97 | 1.28 | 18.7 | 17.7 | 33.5 | 33.8 | +9% | −19% | −1% | All data | - | - |
| Sarajevo | 2015 | 1.83 | 1.30 | 13.1 | 14.9 | - | - | +4% | −17% | −2% | Official | 1.07 | Deloitte Property Index (14th edition), €1,823/m², 2024 |
| Podgorica | 2010 | 2.68 | 1.49 | 13.4 | 12.3 | - | - | +18% | −6% | −4% | Official | - | - |
| Pristina | 2018 | 2.25 | 0.90 | 15.9 | 13.2 | - | - | +12% | −10% | −9% | All data | - | - |

## v1.1 groups, All data

| group | Price in gold (latest), group median | Price in salaries (latest), group median | Kg of gold (latest), group median | Years of average salary (latest), group median | 12-month change in €, group median | Cities cheaper in gold | Cities where apartments beat wages | Group gap in gold | Group gap in salaries |
|---|---|---|---|---|---|---|---|---|---|
| All capitals | 49.7 | 91.8 | 1.40 | 13.4 | +9% | 11 | 4 | - | - |
| EU | 43.0 | 99.9 | 1.42 | 11.1 | +9% | 5 | 2 | -11.3 | 8.2 |
| non-EU | 54.3 | 91.7 | 1.33 | 16.0 | +11% | 6 | 2 | 11.3 | -8.2 |
| NATO | 51.4 | 95.9 | 1.41 | 12.9 | +11% | 8 | 3 | 3.0 | 12.7 |
| non-NATO | 48.3 | 83.2 | 1.30 | 14.9 | +6% | 3 | 1 | -3.0 | -12.7 |
| uses the euro | 46.3 | 95.9 | 1.45 | 12.8 | +10% | 6 | 2 | -6.8 | 4.2 |
| non-euro | 53.1 | 91.7 | 1.30 | 17.1 | +9% | 5 | 2 | 6.8 | -4.2 |

## v1.1 home

| page | Home: kg drop city | Home: kg drop base | Home: kg drop latest | Home: kg drop base year | Home: price rise city | Home: price rise apartments | Home: price rise wages | Home: price rise base year | Home: kg base median | Home: kg latest median | Home: kg cities | Home: kg later base | Home: years base median | Home: years latest median | Home: years cities | Home: years later base | Home: 12-month € median | Home: 12-month gold median | Home: 12-month gold price median | Home: 12-month cities | Home: strip number 1 | Home: strip line 1 | Home: strip note 1 | Home: strip number 2 | Home: strip line 2 | Home: strip note 2 | Home: strip number 3 | Home: strip line 3 | Home: strip note 3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Home | Ljubljana | 7.36 | 3.16 | 2010 | Sofia | 310.3 | 451.2 | 2010 | 3.05 | 1.57 | 6 | Sarajevo from 2015 | 15.5 | 14.1 | 6 | Sarajevo from 2016, Podgorica from 2012 | +11% | −17% | +34% | 10 | 3.1 → 1.6 kg | of gold buy 70 m²: about half as much as in 2010 | Median of 6 capitals with a € level · Sarajevo from 2015 | 15.5 → 14.1 years | of average net pay buy 70 m²: slightly more affordable, as wages rose faster | Median of 6 capitals with a € level · Sarajevo from 2016, Podgorica from 2012 | +11% € · −17% gold | last 12 months: apartments rose in euros, but got cheaper in gold | Median of 10 capitals · Q2 2025 → Q2 2026 |

## v1.1 page 1

| view | Cities with price in gold | Cities cheaper in gold | Price in gold (latest), group median | P1: last quarter label | P1: apartment latest | P1: gold latest | P1 chart: series | P1: later base cities | Answer: gold or apartment | P1: conclusion | How to read: gold or apartment | P1: not ranked |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Official · All capitals | 10 | 10 | 49.0 | Q2 2026 | 205.6 | 419.5 | Median of all capitals | Sarajevo and Pristina | In all 10 capitals, a 70 m² apartment now costs less gold than in its base year: about half as much (median −51%). | From 2010 to Q2 2026, the median apartment price of the 10 capitals rose 106% in euros and gold rose 319%, so the same apartment now costs about half as much gold. | Both lines = 100 in the 2010 average. The apartment line is the median of the capitals’ € indices (Sarajevo and Pristina from their own later base year). Gold above the apartment line: the apartment costs less gold than then. Pick a capital to see its own lines. | Tirana (no source) |
| All data · EU | 5 | 5 | 43.0 | Q2 2026 | 180.3 | 419.5 | Median of capitals in “EU” | - | In all 5 capitals in “EU”, a 70 m² apartment now costs less gold than in its base year (median −57%). | From 2010 to Q2 2026, the median apartment price of the 5 capitals in “EU” rose 80% in euros and gold rose 319%, so the same apartment now costs 57% less gold. | Both lines = 100 in the 2010 average. The apartment line is the median of the capitals’ € indices. Gold above the apartment line: the apartment costs less gold than then. Pick a capital to see its own lines. | - |
| Official · All capitals · Skopje | 10 | 10 | 49.0 | Q3 2026 | 212.7 | 400.5 | Skopje | Sarajevo and Pristina | In all 10 capitals, a 70 m² apartment now costs less gold than in its base year: about half as much (median −51%). | From 2010 to Q3 2026, apartment prices in Skopje rose 113% in euros and gold rose 301%, so the same apartment now costs about half as much gold. | Both lines = 100 in Skopje’s 2010 average. Gold above the apartment line: the apartment costs less gold than then. Clear the highlight to see the median. | Tirana (no source) |
| Official · All capitals · Tirana | 10 | 10 | 49.0 | - | - | - | Tirana | Sarajevo and Pristina | In all 10 capitals, a 70 m² apartment now costs less gold than in its base year: about half as much (median −51%). | Tirana has no apartment price history, so there is nothing to set against gold. Clear the highlight to see the median. | No lines for Tirana: it has no apartment price history. Clear the highlight to see the median. | Tirana (no source) |
| All data · All capitals | 11 | 11 | 49.7 | Q2 2026 | 208.4 | 419.5 | Median of all capitals | Tirana, Sarajevo and Pristina | In all 11 capitals, a 70 m² apartment now costs less gold than in its base year: about half as much (median −50%). | From 2010 to Q2 2026, the median apartment price of the 11 capitals rose 108% in euros and gold rose 319%, so the same apartment now costs about half as much gold. | Both lines = 100 in the 2010 average. The apartment line is the median of the capitals’ € indices (Tirana, Sarajevo and Pristina from their own later base year). Gold above the apartment line: the apartment costs less gold than then. Pick a capital to see its own lines. | - |
| All data · All capitals · Tirana | 11 | 11 | 49.7 | Q2 2026 | 341.1 | 364.7 | Tirana | Tirana, Sarajevo and Pristina | In all 11 capitals, a 70 m² apartment now costs less gold than in its base year: about half as much (median −50%). | From 2013 to Q2 2026, apartment prices in Tirana rose 241% in euros and gold rose 265%, so the same apartment now costs 6% less gold. | Both lines = 100 in Tirana’s 2013 average. Gold above the apartment line: the apartment costs less gold than then. Clear the highlight to see the median. | - |

## v1.1 questions

| view | Q: estimate cities | Section showing | Q: cities with price in salaries | Q: cities where wages rose faster | Q: cities where wages rose slower | Q: cities about even | Q1: opening | Q1: line 1 | Q1: line 2 | Q2: opening | Q2: line 1 | Q2: line 2 | Q2: changed by All data | Q3: opening | Q3: line 1 | Q3: line 2 | Q3: changed by All data | Q4: opening | Q4: line 1 | Q4: line 2 | Q4: changed by All data | Q5: opening | Q5: line 1 | Q5: line 2 | Q5: changed by All data | Q6: opening | Q6: line 1 | Q6: line 2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Official · All capitals | Athens, Bucharest, Pristina, Skopje and Tirana | Showing: Official data · All capitals | 10 | 6 | 3 | Zagreb | Gold. | Gold ×4.2, apartments ×2.1 since 2010. | Fell most in gold: Bucharest −77%; least: Sofia −26%. | From 1.3 to 3.2 kg. | Least in Sarajevo, most in Ljubljana. | Biggest drop since 2010: Ljubljana, 7.4 → 3.2 kg. | - | From 11 to 20 years. | 11.1 in Sofia, 19.6 in Ljubljana. | More affordable now in 6 capitals, less in 3; about the same in Zagreb. | - | Mostly not. | Wages rose faster in 6 of 10 capitals; about even in Zagreb. | Sofia: apartments +210%, wages +351%.<br>Bucharest: −4% vs +258%. | - | Up in euros, down in gold. | Apartments +11% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Sarajevo +21%; slowest: Pristina +4%. | - | Only slightly. | Since 2010, apartments got 57% cheaper in gold in EU capitals, 47% outside. | NATO made almost no difference (50% vs 52%). |
| All data · All capitals | Athens, Bucharest, Pristina, Skopje and Tirana | Showing: All data · All capitals | 11 | 6 | 4 | Zagreb | Gold. | Gold ×4.2, apartments ×2.1 since 2010. | Fell most in gold: Bucharest −77%; least: Sofia −26%. | From 0.9 to 3.2 kg. | <span style='color:#9A7B45;'>Least in Pristina (estimate)</span>, most in Ljubljana. | Biggest drop since 2010: Ljubljana, 7.4 → 3.2 kg. | changed by All data | From 8 to 20 years. | <span style='color:#9A7B45;'>8.0 in Athens (estimate)</span>, 19.6 in Ljubljana. | More affordable now in 6 capitals, less in 3; about the same in Zagreb. | changed by All data | Mostly not. | Wages rose faster in 6 of 11 capitals; about even in Zagreb. | Sofia: apartments +210%, wages +351%.<br>Bucharest: −4% vs +258%. | changed by All data | Up in euros, down in gold. | Apartments +9% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Sarajevo +21%; slowest: Pristina +4%. <span style='color:#9A7B45;'>Estimates: Tirana +9% (Q2 2025 → Q2 2026).</span> | changed by All data | Only slightly. | Since 2010, apartments got 57% cheaper in gold in EU capitals, 47% outside. | NATO made almost no difference (50% vs 52%). |
| Official · EU | Athens, Bucharest, Pristina, Skopje and Tirana | Showing: Official data · EU | 5 | 2 | 2 | Zagreb | Gold. | Gold ×4.2, apartments ×1.8 since 2010. | Fell most in gold: Bucharest −77%; least: Sofia −26%. | From 1.4 to 3.2 kg. | Least in Sofia, most in Ljubljana. | Biggest drop since 2010: Ljubljana, 7.4 → 3.2 kg. | - | From 11 to 20 years. | 11.1 in Sofia, 19.6 in Ljubljana. | More affordable now in 2 capitals, less in 2; about the same in Zagreb. | - | About evenly. | Wages rose faster in 2 of 5 capitals; about even in Zagreb. | Sofia: apartments +210%, wages +351%.<br>Bucharest: −4% vs +258%. | - | Up in euros, down in gold. | Apartments +9% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Zagreb +19%; slowest: Athens +5%. | - | Only slightly. | Since 2010, apartments got 57% cheaper in gold in EU capitals, 47% outside. | NATO made almost no difference (50% vs 52%). |
| All data · EU | Athens, Bucharest, Pristina, Skopje and Tirana | Showing: All data · EU | 5 | 2 | 2 | Zagreb | Gold. | Gold ×4.2, apartments ×1.8 since 2010. | Fell most in gold: Bucharest −77%; least: Sofia −26%. | From 1.2 to 3.2 kg. | <span style='color:#9A7B45;'>Least in Bucharest (estimate)</span>, most in Ljubljana. | Biggest drop since 2010: Ljubljana, 7.4 → 3.2 kg. | changed by All data | From 8 to 20 years. | <span style='color:#9A7B45;'>8.0 in Athens (estimate)</span>, 19.6 in Ljubljana. | More affordable now in 2 capitals, less in 2; about the same in Zagreb. | changed by All data | About evenly. | Wages rose faster in 2 of 5 capitals; about even in Zagreb. | Sofia: apartments +210%, wages +351%.<br>Bucharest: −4% vs +258%. | - | Up in euros, down in gold. | Apartments +9% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Zagreb +19%; slowest: Athens +5%. | - | Only slightly. | Since 2010, apartments got 57% cheaper in gold in EU capitals, 47% outside. | NATO made almost no difference (50% vs 52%). |

## v1.1 section 2

| view | Cities with kg of gold | S2: cities with fewer kg | Kg of gold (base year), group median | Kg of gold (latest), group median | Answer: kilograms of gold | S2: conclusion | How to read: kilograms of gold |
|---|---|---|---|---|---|---|---|
| Official · All capitals | 6 | 6 | 3.05 | 1.57 | In all 6 capitals with a € level, 70 m² now cost fewer kilograms of gold than in their first year (median 3.1 → 1.6 kg). | Biggest drop: Ljubljana, 7.4 → 3.2 kg (−57%). Least gold today: Sarajevo, 1.3 kg; most: Ljubljana, 3.2 kg. | Left dot: first year with a € level; right dot: latest quarter; pointing left: cheaper in gold. Capitals without an official € level are listed at the bottom. Bases differ: sold flats (Ljubljana, Sofia), new-builds (Belgrade, Podgorica, Sarajevo, Zagreb). |
| All data · All capitals | 11 | 11 | 2.56 | 1.40 | In all 11 capitals with a € level, 70 m² now cost fewer kilograms of gold than in their first year (median 2.6 → 1.4 kg). | Biggest drop: Ljubljana, 7.4 → 3.2 kg (−57%). Least gold today: Sarajevo, 1.3 kg; most: Ljubljana, 3.2 kg. | Left dot: first year with a € level; right dot: latest quarter; pointing left: cheaper in gold. Hollow dots: estimates, only where no official level exists. Diamonds: a second source, for comparison only. Bases differ: sold flats (Ljubljana, Sofia), new-builds (Belgrade, Podgorica, Sarajevo, Zagreb), asking prices (estimates). |
| Official · EU | 3 | 3 | 3.97 | 1.97 | In all 3 capitals in “EU” with a € level, 70 m² now cost fewer kilograms of gold than in their first year (median 4.0 → 2.0 kg). | Biggest drop: Ljubljana, 7.4 → 3.2 kg (−57%). Least gold today: Sofia, 1.4 kg; most: Ljubljana, 3.2 kg. | Left dot: first year with a € level; right dot: latest quarter; pointing left: cheaper in gold. Capitals without an official € level are listed at the bottom. Bases differ: sold flats (Ljubljana, Sofia), new-builds (Zagreb). |

## v1.1 section 3

| view | S3: cities with years | S3: cities with fewer years | S3: years base median | S3: median change | Years of average salary (latest), group median | S3: minimum base median | S3: minimum latest median | Answer: years of salary | S3: conclusion | How to read: years of salary |
|---|---|---|---|---|---|---|---|---|---|---|
| Official · All capitals | 6 | 3 | 15.5 | -0.6 | 14.1 | 40.5 | 31.3 | In 3 of 6 capitals with a € level and a wage, 70 m² now take fewer years of average net pay than then (median change: −0.6 years). | Fewest years today: Sofia, 11.1; most: Ljubljana, 19.6. Biggest fall: Belgrade, 25.6 → 17.1 years. | Left dot: first year with a € level and a wage; right dot: now (wages: the last 12 published months); pointing left: more affordable. Capitals without an official € level are listed at the bottom. |
| All data · All capitals | 11 | 7 | 15.9 | -1.1 | 13.4 | 38.5 | 32.1 | In 7 of 11 capitals with a € level and a wage, 70 m² now take fewer years of average net pay than then (median change: −1.1 years). | Fewest years today: <span style='color:#9A7B45;'>Athens, 8.0 (estimate)</span>; most: Ljubljana, 19.6. Biggest fall: Belgrade, 25.6 → 17.1 years. | Left dot: first year with a € level and a wage; right dot: now (wages: the last 12 published months); pointing left: more affordable. Hollow dots: estimates, only where no official level exists. Diamonds: a second source, for comparison only. |
| Official · EU | 3 | 1 | 17.5 | -0.0 | 13.4 | 35.5 | 31.3 | In 1 of 3 capitals in “EU” with a € level and a wage, 70 m² now take fewer years of average net pay than then (median change: about the same). | Fewest years today: Sofia, 11.1; most: Ljubljana, 19.6. Biggest fall: Sofia, 17.5 → 11.1 years. | Left dot: first year with a € level and a wage; right dot: now (wages: the last 12 published months); pointing left: more affordable. Capitals without an official € level are listed at the bottom. |
| All data · EU | 5 | 2 | 13.4 | -0.0 | 11.1 | 35.5 | 31.3 | In 2 of 5 capitals in “EU” with a € level and a wage, 70 m² now take fewer years of average net pay than then (median change: about the same). | Fewest years today: <span style='color:#9A7B45;'>Athens, 8.0 (estimate)</span>; most: Ljubljana, 19.6. Biggest fall: Sofia, 17.5 → 11.1 years. | Left dot: first year with a € level and a wage; right dot: now (wages: the last 12 published months); pointing left: more affordable. Hollow dots: estimates, only where no official level exists. Diamonds: a second source, for comparison only. |
| Official · non-EU | 3 | 2 | 13.4 | -1.1 | 14.9 | 45.4 | 31.3 | In 2 of 3 capitals in “non-EU” with a € level and a wage, 70 m² now take fewer years of average net pay than then (median change: −1.1 years). | Fewest years today: Podgorica, 12.3; most: Belgrade, 17.1. Biggest fall: Belgrade, 25.6 → 17.1 years. | Left dot: first year with a € level and a wage; right dot: now (wages: the last 12 published months); pointing left: more affordable. Capitals without an official € level are listed at the bottom. |
| All data · non-EU | 6 | 5 | 17.3 | -1.3 | 16.0 | 41.6 | 33.0 | In 5 of 6 capitals in “non-EU” with a € level and a wage, 70 m² now take fewer years of average net pay than then (median change: −1.3 years). | Fewest years today: Podgorica, 12.3; most: <span style='color:#9A7B45;'>Tirana, 17.7 (estimate)</span>. Biggest fall: Belgrade, 25.6 → 17.1 years. | Left dot: first year with a € level and a wage; right dot: now (wages: the last 12 published months); pointing left: more affordable. Hollow dots: estimates, only where no official level exists. Diamonds: a second source, for comparison only. |

## v1.1 section 4

| view | S4: apartments median | S4: wages median | S4: consumer prices median | Answer: prices since 2010 | S4: conclusion |
|---|---|---|---|---|---|
| Official · All capitals | 205.6 | 208.2 | 154.6 | Mostly not: wages rose faster in 6 of 10 capitals; about even in Zagreb. | Biggest rise: Sofia, apartments +210% vs wages +351%. Smallest: Bucharest, −4% vs +258%. |
| All data · All capitals | 205.6 | 208.2 | 154.6 | Mostly not: wages rose faster in 6 of 11 capitals; about even in Zagreb. | Biggest rise: Sofia, apartments +210% vs wages +351%. Smallest: Bucharest, −4% vs +258%. |
| Official · EU | 180.3 | 208.6 | 154.2 | About evenly: wages rose faster in 2 of 5 capitals; about even in Zagreb. | Biggest rise: Sofia, apartments +210% vs wages +351%. Smallest: Bucharest, −4% vs +258%. |
| All data · EU | 180.3 | 208.6 | 154.2 | About evenly: wages rose faster in 2 of 5 capitals; about even in Zagreb. | Biggest rise: Sofia, apartments +210% vs wages +351%. Smallest: Bucharest, −4% vs +258%. |
| Official · non-EU | 212.7 | 207.8 | 166.9 | Mostly not: wages rose faster in 4 of 5 capitals. | Biggest rise: Sarajevo (since 2016), apartments +136% vs wages +102%. Smallest: Pristina (since 2018), +37% vs +56%. |
| All data · non-EU | 212.7 | 207.8 | 166.9 | Mostly not: wages rose faster in 4 of 6 capitals. | Biggest rise: Sarajevo (since 2016), apartments +136% vs wages +102%. Smallest: Pristina (since 2018), +37% vs +56%. |

## v1.1 section 5

| view | 12-month change in €, group median | 12-month change in gold, group median | Cities with 12-month change | 12-month common window | Answer: last 12 months | Q5: line 2 | How to read: last 12 months |
|---|---|---|---|---|---|---|---|
| Official · All capitals | +11% | −17% | 10 | Q2 2025 → Q2 2026 | Up in euros, down in gold: apartments +11% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Sarajevo +21%; slowest: Pristina +4%. | One 12-month window for every capital: Q2 2025 → Q2 2026, the latest quarter all of them have. Green: the apartment price in euros; gold: the same price measured in gold (below zero: cheaper in gold). |
| All data · All capitals | +9% | −18% | 11 | Q2 2025 → Q2 2026 | Up in euros, down in gold: apartments +9% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Sarajevo +21%; slowest: Pristina +4%. <span style='color:#9A7B45;'>Estimates: Tirana +9% (Q2 2025 → Q2 2026).</span> | One 12-month window for every capital: Q2 2025 → Q2 2026, the latest quarter all of them have. Green: the apartment price in euros; gold: the same price measured in gold (below zero: cheaper in gold). Hollow bars: estimates (All data), each over its own period (see the tooltip). |
| Official · EU | +9% | −18% | 5 | Q2 2025 → Q2 2026 | Up in euros, down in gold: apartments +9% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Zagreb +19%; slowest: Athens +5%. | One 12-month window for every capital: Q2 2025 → Q2 2026, the latest quarter all of them have. Green: the apartment price in euros; gold: the same price measured in gold (below zero: cheaper in gold). |
| All data · EU | +9% | −18% | 5 | Q2 2025 → Q2 2026 | Up in euros, down in gold: apartments +9% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Zagreb +19%; slowest: Athens +5%. | One 12-month window for every capital: Q2 2025 → Q2 2026, the latest quarter all of them have. Green: the apartment price in euros; gold: the same price measured in gold (below zero: cheaper in gold). Hollow bars: estimates (All data), each over its own period (see the tooltip). |
| Official · non-EU | +13% | −15% | 5 | Q2 2025 → Q2 2026 | Up in euros, down in gold: apartments +13% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Sarajevo +21%; slowest: Pristina +4%. | One 12-month window for every capital: Q2 2025 → Q2 2026, the latest quarter all of them have. Green: the apartment price in euros; gold: the same price measured in gold (below zero: cheaper in gold). |
| All data · non-EU | +11% | −17% | 6 | Q2 2025 → Q2 2026 | Up in euros, down in gold: apartments +11% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Sarajevo +21%; slowest: Pristina +4%. <span style='color:#9A7B45;'>Estimates: Tirana +9% (Q2 2025 → Q2 2026).</span> | One 12-month window for every capital: Q2 2025 → Q2 2026, the latest quarter all of them have. Green: the apartment price in euros; gold: the same price measured in gold (below zero: cheaper in gold). Hollow bars: estimates (All data), each over its own period (see the tooltip). |

## v1.1 section 6

| view | Answer: groups | S6: conclusion | How to read: groups |
|---|---|---|---|
| Official · All capitals | Only slightly: since 2010, apartments got 57% cheaper in gold in EU capitals, 47% outside. | NATO made almost no difference (50% vs 52%). The euro made a small difference (54% vs 49%). | Medians of each group’s capitals, by membership today (Official data, whatever the filters say): the change in gold and in salaries since the base year. Uses the euro: members and unilateral users (Montenegro, Kosovo). A few cities each: a difference, not proof of cause. |
| All data · EU | Only slightly: since 2010, apartments got 57% cheaper in gold in EU capitals, 47% outside. | NATO made almost no difference (50% vs 52%). The euro made a small difference (54% vs 49%). | Medians of each group’s capitals, by membership today (Official data, whatever the filters say): the change in gold and in salaries since the base year. Uses the euro: members and unilateral users (Montenegro, Kosovo). A few cities each: a difference, not proof of cause. |

## v1.1 section 4 cities

| city | S4: city label | S4: apartments change | S4: wages change | S4: consumer prices change | S4: is estimate |
|---|---|---|---|---|---|
| Official · Skopje | Skopje | +113% | +132% | +67% | 0 |
| Official · Belgrade | Belgrade | +103% | +204% | +117% | 0 |
| Official · Sofia | Sofia | +210% | +351% | +54% | 0 |
| Official · Zagreb | Zagreb | +108% | +109% | +55% | 0 |
| Official · Ljubljana | Ljubljana | +80% | +74% | +44% | 0 |
| Official · Bucharest | Bucharest | −4% | +258% | +96% | 0 |
| Official · Athens | Athens | +27% | +16% | +29% | 0 |
| Official · Sarajevo | Sarajevo (since 2016) | +136% | +102% | - | 0 |
| Official · Podgorica | Podgorica (since 2012) | +125% | +108% | - | 0 |
| Official · Pristina | Pristina (since 2018) | +37% | +56% | +40% | 0 |
| All data · Skopje | Skopje | +113% | +132% | +67% | 0 |
| All data · Belgrade | Belgrade | +103% | +204% | +117% | 0 |
| All data · Sofia | Sofia | +210% | +351% | +54% | 0 |
| All data · Zagreb | Zagreb | +108% | +109% | +55% | 0 |
| All data · Ljubljana | Ljubljana | +80% | +74% | +44% | 0 |
| All data · Bucharest | Bucharest | −4% | +258% | +96% | 0 |
| All data · Athens | Athens | +27% | +16% | +29% | 0 |
| All data · Tirana | Tirana, since 2024 (estimate) | +28% | +22% | +5% | 1 |
| All data · Sarajevo | Sarajevo (since 2016) | +136% | +102% | - | 0 |
| All data · Podgorica | Podgorica (since 2012) | +125% | +108% | - | 0 |
| All data · Pristina | Pristina (since 2018) | +37% | +56% | +40% | 0 |

## v1.1 section 5 cities

| city | S5: € change | S5: gold change | S5: is estimate | S5 check: matches common window |
|---|---|---|---|---|
| Official · Skopje | +13% | −15% | 0 | 1 |
| Official · Belgrade | +6% | −21% | 0 | 1 |
| Official · Sofia | +13% | −16% | 0 | 1 |
| Official · Zagreb | +19% | −11% | 0 | 1 |
| Official · Ljubljana | +6% | −21% | 0 | 1 |
| Official · Bucharest | +9% | −18% | 0 | 1 |
| Official · Athens | +5% | −22% | 0 | 1 |
| Official · Sarajevo | +21% | −9% | 0 | 1 |
| Official · Podgorica | +19% | −11% | 0 | 1 |
| Official · Pristina | +4% | −22% | 0 | 1 |
| All data · Skopje | +13% | −15% | 0 | 1 |
| All data · Belgrade | +6% | −21% | 0 | 1 |
| All data · Sofia | +13% | −16% | 0 | 1 |
| All data · Zagreb | +19% | −11% | 0 | 1 |
| All data · Ljubljana | +6% | −21% | 0 | 1 |
| All data · Bucharest | +9% | −18% | 0 | 1 |
| All data · Athens | +5% | −22% | 0 | 1 |
| All data · Tirana | +9% | −19% | 1 | 1 |
| All data · Sarajevo | +21% | −9% | 0 | 1 |
| All data · Podgorica | +19% | −11% | 0 | 1 |
| All data · Pristina | +4% | −22% | 0 | 1 |

## v1.1 section 6 groups

| group | S6: row label | S6: gold change | S6: salaries change |
|---|---|---|---|
| EU | EU · 5 capitals | −57% | 0% |
| non-EU | non-EU · 5 capitals | −47% | −8% |
| NATO | NATO · 7 capitals | −50% | −8% |
| non-NATO | non-NATO · 3 capitals | −52% | −17% |
| uses the euro | uses the euro · 6 capitals | −54% | −4% |
| non-euro | non-euro · 4 capitals | −49% | −21% |

## v1.1 city profile

| city | Profile: sentence | Profile: kg value | Profile: kg note | Profile: years value | Profile: years note | Profile: 12-month value | Profile: 12-month note | Profile: rank value | Profile: rank note | Profile: chart note | Profile: wage source | Profile: confidence |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Official · Skopje | In gold, a 70 m² apartment costs 47% less than in 2010; in years of average net pay, 8% less than in 2010. No € level with a matching basis, so no kilograms. | — | no official € level (see All data) | — | no official € level (see All data) | +13% | in euros, −15% in gold · Q2 2025 → Q2 2026 | — | not ranked: no official € level (see All data) | From 2010 to Q3 2026, apartment prices in Skopje rose 113% in euros and gold rose 301%, so the same apartment now costs about half as much gold. | State Statistical Office of North Macedonia (MakStat), average paid net wage per employee, total | Price in gold: Low<br>Kg of gold: not rated<br>Years of pay: not rated |
| Official · Belgrade | A 70 m² apartment costs 1.7 kg of gold today, down from 3.4 kg in 2010, and 17.1 years of average net pay (25.6 in 2010). | 3.4 → 1.7 | kg of gold for 70 m², 2010 → Q2 2026 | 25.6 → 17.1 | years of average net pay for 70 m², 2010 → Q2 2026 · minimum wage 45.4 → 31.3 | +6% | in euros, −21% in gold · Q2 2025 → Q2 2026 | 4th | least gold today, of 6 capitals · 5th of 6 in years of pay | From 2010 to Q2 2026, apartment prices in Belgrade rose 103% in euros and gold rose 319%, so the same apartment now costs about half as much gold. | Statistical Office of Serbia, average net earnings, Republic of Serbia (open data 2403040101IND01) | Price in gold: Medium<br>Kg of gold: Medium<br>Years of pay: Medium |
| Official · Sofia | A 70 m² apartment costs 1.4 kg of gold today, down from 1.9 kg in 2010, and 11.1 years of average net pay (17.5 in 2010). | 1.9 → 1.4 | kg of gold for 70 m², 2010 → Q2 2026 | 17.5 → 11.1 | years of average net pay for 70 m², 2010 → Q4 2025 · minimum wage 48.1 → 31.3 | +13% | in euros, −16% in gold · Q2 2025 → Q2 2026 | 2nd | least gold today, of 6 capitals · 1st of 6 in years of pay | From 2010 to Q2 2026, apartment prices in Sofia rose 210% in euros and gold rose 319%, so the same apartment now costs about three quarters as much gold. | Eurostat, Annual net earnings, single person without children, 100% of average wage, EUR (earn_nt_net) | Price in gold: Medium<br>Kg of gold: Medium<br>Years of pay: Medium |
| Official · Zagreb | A 70 m² apartment costs 2.0 kg of gold today, down from 4.0 kg in 2010, and 13.4 years of average net pay (13.4 in 2010). | 4.0 → 2.0 | kg of gold for 70 m², 2010 → Q2 2026 | 13.4 → 13.4 | years of average net pay for 70 m², 2010 → Q2 2026 · minimum wage 32.8 → 25.7 | +19% | in euros, −11% in gold · Q2 2025 → Q2 2026 | 5th | least gold today, of 6 capitals · 3rd of 6 in years of pay | From 2010 to Q2 2026, apartment prices in Zagreb rose 108% in euros and gold rose 319%, so the same apartment now costs about half as much gold. | Croatian Bureau of Statistics (DZS), average monthly net earnings per person in paid employment in legal entities, total (T01, JOPPD forms, 2025 onward) | Price in gold: Medium<br>Kg of gold: Medium<br>Years of pay: Medium |
| Official · Ljubljana | A 70 m² apartment costs 3.2 kg of gold today, down from 7.4 kg in 2010, and 19.6 years of average net pay (18.9 in 2010). | 7.4 → 3.2 | kg of gold for 70 m², 2010 → Q2 2026 | 18.9 → 19.6 | years of average net pay for 70 m², 2010 → Q2 2026 · minimum wage 35.5 → 32.9 | +6% | in euros, −21% in gold · Q2 2025 → Q2 2026 | 6th | least gold today, of 6 capitals · 6th of 6 in years of pay | From 2010 to Q2 2026, apartment prices in Ljubljana rose 80% in euros and gold rose 319%, so the same apartment now costs 57% less gold. | SURS, average monthly net earnings, legal persons, public and private sector (0701015S, 2023 onward) | Price in gold: High<br>Kg of gold: Medium<br>Years of pay: Medium |
| Official · Bucharest | In gold, a 70 m² apartment costs 77% less than in 2010; in years of average net pay, 74% less than in 2010. No € level with a matching basis, so no kilograms. | — | no official € level (see All data) | — | no official € level (see All data) | +9% | in euros, −18% in gold · Q2 2025 → Q2 2026 | — | not ranked: no official € level (see All data) | From 2010 to Q2 2026, apartment prices in Bucharest fell 4% in euros and gold rose 319%, so the same apartment now costs about a quarter as much gold. | Eurostat, Annual net earnings, single person without children, 100% of average wage, EUR (earn_nt_net) | Price in gold: High<br>Kg of gold: not rated<br>Years of pay: not rated |
| Official · Athens | In gold, a 70 m² apartment costs 70% less than in 2010; in years of average net pay, 7% more than in 2010. No € level with a matching basis, so no kilograms. | — | no official € level (see All data) | — | no official € level (see All data) | +5% | in euros, −22% in gold · Q2 2025 → Q2 2026 | — | not ranked: no official € level (see All data) | From 2010 to Q2 2026, apartment prices in Athens rose 27% in euros and gold rose 319%, so the same apartment now costs about a third as much gold. | Eurostat, Annual net earnings, single person without children, 100% of average wage, EUR (earn_nt_net) | Price in gold: Medium<br>Kg of gold: not rated<br>Years of pay: not rated |
| Official · Tirana | No official price data for Tirana that may be reused: switch to All data for estimates. | — | no official € level (see All data) | — | no official € level (see All data) | — | no 12-month change in Official data (see All data) | — | not ranked: no official € level (see All data) | Tirana has no apartment price history in Official data, so there is no line. | INSTAT – Institute of Statistics, average monthly gross wage per employee (tax administration data); net calculated from gross | Price in gold: not rated<br>Kg of gold: not rated<br>Years of pay: not rated |
| Official · Sarajevo | A 70 m² apartment costs 1.3 kg of gold today, down from 1.8 kg in 2015, and 14.9 years of average net pay (13.1 in 2016). | 1.8 → 1.3 | kg of gold for 70 m², 2015 → Q3 2026 | 13.1 → 14.9 | years of average net pay for 70 m², 2016 → Q3 2026 | +21% | in euros, −9% in gold · Q2 2025 → Q2 2026 | 1st | least gold today, of 6 capitals · 4th of 6 in years of pay | From 2015 to Q3 2026, apartment prices in Sarajevo rose 159% in euros and gold rose 254%, so the same apartment now costs about three quarters as much gold. | Institute for Statistics of FBiH (FZS), average monthly paid net wage, Federation of BiH, total | Price in gold: Low<br>Kg of gold: Low<br>Years of pay: Low |
| Official · Podgorica | A 70 m² apartment costs 1.5 kg of gold today, down from 2.7 kg in 2010, and 12.3 years of average net pay (13.4 in 2012). | 2.7 → 1.5 | kg of gold for 70 m², 2010 → Q3 2026 | 13.4 → 12.3 | years of average net pay for 70 m², 2012 → Q4 2025 | +19% | in euros, −11% in gold · Q2 2025 → Q2 2026 | 3rd | least gold today, of 6 capitals · 2nd of 6 in years of pay | From 2010 to Q3 2026, apartment prices in Podgorica rose 122% in euros and gold rose 301%, so the same apartment now costs 44% less gold. | MONSTAT, average net earnings, Montenegro, annual average (earnings data page) | Price in gold: Medium<br>Kg of gold: Medium<br>Years of pay: Medium |
| Official · Pristina | In gold, a 70 m² apartment costs 60% less than in 2018; in years of average net pay, 17% less than in 2018. No € level with a matching basis, so no kilograms. | — | no official € level (see All data) | — | no official € level (see All data) | +4% | in euros, −22% in gold · Q2 2025 → Q2 2026 | — | not ranked: no official € level (see All data) | From 2018 to Q3 2026, apartment prices in Pristina rose 37% in euros and gold rose 245%, so the same apartment now costs 60% less gold. | Kosovo Agency of Statistics, average net salary, all sectors (tab01) | Price in gold: Medium<br>Kg of gold: not rated<br>Years of pay: not rated |
| All data · Skopje | A 70 m² apartment costs 1.4 kg of gold today, down from 2.6 kg in 2010, and 17.4 years of average net pay (19.0 in 2010). <span style='color:#9A7B45;'>(estimate)</span> | 2.6 → 1.4 | kg of gold for 70 m², 2010 → Q3 2026 (estimate) | 19.0 → 17.4 | years of average net pay for 70 m², 2010 → Q3 2026 · minimum wage 41.6 → 33.0 (estimate) | +13% | in euros, −15% in gold · Q2 2025 → Q2 2026 | 5th | least gold today, of 11 capitals · 9th of 11 in years of pay | From 2010 to Q3 2026, apartment prices in Skopje rose 113% in euros and gold rose 301%, so the same apartment now costs about half as much gold. | State Statistical Office of North Macedonia (MakStat), average paid net wage per employee, total | Price in gold: Low<br>Kg of gold: Low<br>Years of pay: Low |
| All data · Belgrade | A 70 m² apartment costs 1.7 kg of gold today, down from 3.4 kg in 2010, and 17.1 years of average net pay (25.6 in 2010). | 3.4 → 1.7 | kg of gold for 70 m², 2010 → Q2 2026 | 25.6 → 17.1 | years of average net pay for 70 m², 2010 → Q2 2026 · minimum wage 45.4 → 31.3 | +6% | in euros, −21% in gold · Q2 2025 → Q2 2026 | 9th | least gold today, of 11 capitals · 8th of 11 in years of pay | From 2010 to Q2 2026, apartment prices in Belgrade rose 103% in euros and gold rose 319%, so the same apartment now costs about half as much gold. | Statistical Office of Serbia, average net earnings, Republic of Serbia (open data 2403040101IND01) | Price in gold: Medium<br>Kg of gold: Medium<br>Years of pay: Medium |
| All data · Sofia | A 70 m² apartment costs 1.4 kg of gold today, down from 1.9 kg in 2010, and 11.1 years of average net pay (17.5 in 2010). | 1.9 → 1.4 | kg of gold for 70 m², 2010 → Q2 2026 | 17.5 → 11.1 | years of average net pay for 70 m², 2010 → Q4 2025 · minimum wage 48.1 → 31.3 | +13% | in euros, −16% in gold · Q2 2025 → Q2 2026 | 6th | least gold today, of 11 capitals · 3rd of 11 in years of pay | From 2010 to Q2 2026, apartment prices in Sofia rose 210% in euros and gold rose 319%, so the same apartment now costs about three quarters as much gold. | Eurostat, Annual net earnings, single person without children, 100% of average wage, EUR (earn_nt_net) | Price in gold: Medium<br>Kg of gold: Medium<br>Years of pay: Medium |
| All data · Zagreb | A 70 m² apartment costs 2.0 kg of gold today, down from 4.0 kg in 2010, and 13.4 years of average net pay (13.4 in 2010). | 4.0 → 2.0 | kg of gold for 70 m², 2010 → Q2 2026 | 13.4 → 13.4 | years of average net pay for 70 m², 2010 → Q2 2026 · minimum wage 32.8 → 25.7 | +19% | in euros, −11% in gold · Q2 2025 → Q2 2026 | 10th | least gold today, of 11 capitals · 6th of 11 in years of pay | From 2010 to Q2 2026, apartment prices in Zagreb rose 108% in euros and gold rose 319%, so the same apartment now costs about half as much gold. | Croatian Bureau of Statistics (DZS), average monthly net earnings per person in paid employment in legal entities, total (T01, JOPPD forms, 2025 onward) | Price in gold: Medium<br>Kg of gold: Medium<br>Years of pay: Medium |
| All data · Ljubljana | A 70 m² apartment costs 3.2 kg of gold today, down from 7.4 kg in 2010, and 19.6 years of average net pay (18.9 in 2010). | 7.4 → 3.2 | kg of gold for 70 m², 2010 → Q2 2026 | 18.9 → 19.6 | years of average net pay for 70 m², 2010 → Q2 2026 · minimum wage 35.5 → 32.9 | +6% | in euros, −21% in gold · Q2 2025 → Q2 2026 | 11th | least gold today, of 11 capitals · 11th of 11 in years of pay | From 2010 to Q2 2026, apartment prices in Ljubljana rose 80% in euros and gold rose 319%, so the same apartment now costs 57% less gold. | SURS, average monthly net earnings, legal persons, public and private sector (0701015S, 2023 onward) | Price in gold: High<br>Kg of gold: Medium<br>Years of pay: Medium |
| All data · Bucharest | A 70 m² apartment costs 1.2 kg of gold today, down from 2.2 kg in 2022, and 10.2 years of average net pay (13.0 in 2022). <span style='color:#9A7B45;'>(estimate)</span> | 2.2 → 1.2 | kg of gold for 70 m², 2022 → Q4 2025 (estimate) | 13.0 → 10.2 | years of average net pay for 70 m², 2022 → Q4 2025 (estimate) | +9% | in euros, −18% in gold · Q2 2025 → Q2 2026 | 2nd | least gold today, of 11 capitals · 2nd of 11 in years of pay | From 2010 to Q2 2026, apartment prices in Bucharest fell 4% in euros and gold rose 319%, so the same apartment now costs about a quarter as much gold. | Eurostat, Annual net earnings, single person without children, 100% of average wage, EUR (earn_nt_net) | Price in gold: High<br>Kg of gold: Low<br>Years of pay: Low |
| All data · Athens | A 70 m² apartment costs 1.4 kg of gold today, down from 4.7 kg in 2010, and 8.0 years of average net pay (7.5 in 2010). <span style='color:#9A7B45;'>(estimate)</span> | 4.7 → 1.4 | kg of gold for 70 m², 2010 → Q2 2026 (estimate) | 7.5 → 8.0 | years of average net pay for 70 m², 2010 → Q4 2025 (estimate) | +5% | in euros, −22% in gold · Q2 2025 → Q2 2026 | 7th | least gold today, of 11 capitals · 1st of 11 in years of pay | From 2010 to Q2 2026, apartment prices in Athens rose 27% in euros and gold rose 319%, so the same apartment now costs about a third as much gold. | Eurostat, Annual net earnings, single person without children, 100% of average wage, EUR (earn_nt_net) | Price in gold: Medium<br>Kg of gold: Low<br>Years of pay: Low |
| All data · Tirana | A 70 m² apartment costs 1.3 kg of gold today, down from 2.0 kg in 2024, and 17.7 years of average net pay (18.7 in 2024). <span style='color:#9A7B45;'>(estimate)</span> | 2.0 → 1.3 | kg of gold for 70 m², 2024 → Q4 2025 (estimate) | 18.7 → 17.7 | years of average net pay for 70 m², 2024 → Q4 2025 · minimum wage 33.5 → 33.8 (estimate) | +9% | in euros, −19% in gold · Q2 2025 → Q2 2026 · estimate (All data), half-yearly survey index | 3rd | least gold today, of 11 capitals · 10th of 11 in years of pay | From 2013 to Q2 2026, apartment prices in Tirana rose 241% in euros and gold rose 265%, so the same apartment now costs 6% less gold. | INSTAT – Institute of Statistics, average monthly gross wage per employee (tax administration data); net calculated from gross | Price in gold: Low<br>Kg of gold: Low<br>Years of pay: Low |
| All data · Sarajevo | A 70 m² apartment costs 1.3 kg of gold today, down from 1.8 kg in 2015, and 14.9 years of average net pay (13.1 in 2016). | 1.8 → 1.3 | kg of gold for 70 m², 2015 → Q3 2026 | 13.1 → 14.9 | years of average net pay for 70 m², 2016 → Q3 2026 | +21% | in euros, −9% in gold · Q2 2025 → Q2 2026 | 4th | least gold today, of 11 capitals · 7th of 11 in years of pay | From 2015 to Q3 2026, apartment prices in Sarajevo rose 159% in euros and gold rose 254%, so the same apartment now costs about three quarters as much gold. | Institute for Statistics of FBiH (FZS), average monthly paid net wage, Federation of BiH, total | Price in gold: Low<br>Kg of gold: Low<br>Years of pay: Low |
| All data · Podgorica | A 70 m² apartment costs 1.5 kg of gold today, down from 2.7 kg in 2010, and 12.3 years of average net pay (13.4 in 2012). | 2.7 → 1.5 | kg of gold for 70 m², 2010 → Q3 2026 | 13.4 → 12.3 | years of average net pay for 70 m², 2012 → Q4 2025 | +19% | in euros, −11% in gold · Q2 2025 → Q2 2026 | 8th | least gold today, of 11 capitals · 4th of 11 in years of pay | From 2010 to Q3 2026, apartment prices in Podgorica rose 122% in euros and gold rose 301%, so the same apartment now costs 44% less gold. | MONSTAT, average net earnings, Montenegro, annual average (earnings data page) | Price in gold: Medium<br>Kg of gold: Medium<br>Years of pay: Medium |
| All data · Pristina | A 70 m² apartment costs 0.9 kg of gold today, down from 2.3 kg in 2018, and 13.2 years of average net pay (15.9 in 2018). <span style='color:#9A7B45;'>(estimate)</span> | 2.3 → 0.9 | kg of gold for 70 m², 2018 → Q3 2026 (estimate) | 15.9 → 13.2 | years of average net pay for 70 m², 2018 → Q4 2025 (estimate) | +4% | in euros, −22% in gold · Q2 2025 → Q2 2026 | 1st | least gold today, of 11 capitals · 5th of 11 in years of pay | From 2018 to Q3 2026, apartment prices in Pristina rose 37% in euros and gold rose 245%, so the same apartment now costs 60% less gold. | Kosovo Agency of Statistics, average net salary, all sectors (tab01) | Price in gold: Medium<br>Kg of gold: Low<br>Years of pay: Low |

## v1.1 compare

| tier | Compare: answer | Compare: showing | Compare chart: base | Compare: table note | Compare chart: legend |
|---|---|---|---|---|---|
| Official | All 10 capitals got cheaper in gold since their base year; Bucharest most (−77%), Sofia least (−26%). | Showing: Official data · not shown: Tirana (no source) | 2010 average = 100 (later for Sarajevo and Pristina) | Then: the first year with a € level, 2010 unless noted (Sarajevo 2015); for years of salary, the first year with a wage as well (Sarajevo 2016, Podgorica 2012). Last 12 months: Q2 2025 → Q2 2026, the window all capitals share. Click a column header to sort. | Gold line: Skopje. Grey lines: the other capitals. |
| All data | All 11 capitals got cheaper in gold since their base year; Bucharest most (−77%), Tirana <span style='color:#9A7B45;'>(estimate)</span> least (−6%). | Showing: All data (estimates marked) · all 11 capitals | 2010 average = 100 (later for Tirana, Sarajevo and Pristina) | Then: the first year with a € level, 2010 unless noted (Bucharest 2022, Tirana 2024, Sarajevo 2015, Pristina 2018); for years of salary, the first year with a wage as well (Sarajevo 2016, Podgorica 2012). Last 12 months: Q2 2025 → Q2 2026, the window all capitals share, estimates over their own period. Click a column header to sort. | Gold line: Skopje. Grey lines: the other capitals. Dashed: estimate (All data). |

## v1.1 compare cities

| city | Compare table: kg then | Compare table: kg now | Compare table: years then | Compare table: years now | Compare table: 12 months in € | Compare table: 12 months in gold | Compare table: in gold since base year | Compare table: confidence | Compare chart: label | Compare table: level is estimate | Compare table: index is estimate | Compare table: 12 months is estimate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Official · Skopje | - | - | - | - | +13% | −15% | −47% | Low | Skopje −47% | 0 | 0 | 0 |
| Official · Belgrade | 3.4 | 1.7 | 25.6 | 17.1 | +6% | −21% | −52% | Medium | Belgrade −52% | 0 | 0 | 0 |
| Official · Sofia | 1.9 | 1.4 | 17.5 | 11.1 | +13% | −16% | −26% | Medium | Sofia −26% | 0 | 0 | 0 |
| Official · Zagreb | 4.0 | 2.0 | 13.4 | 13.4 | +19% | −11% | −50% | Medium | Zagreb −50% | 0 | 0 | 0 |
| Official · Ljubljana | 7.4 | 3.2 | 18.9 | 19.6 | +6% | −21% | −57% | High | Ljubljana −57% | 0 | 0 | 0 |
| Official · Bucharest | - | - | - | - | +9% | −18% | −77% | High | Bucharest −77% | 0 | 0 | 0 |
| Official · Athens | - | - | - | - | +5% | −22% | −70% | Medium | Athens −70% | 0 | 0 | 0 |
| Official · Tirana | - | - | - | - | - | - | - | - | - | 0 | 0 | 0 |
| Official · Sarajevo | 1.8 | 1.3 | 13.1 | 14.9 | +21% | −9% | −27% | Low | Sarajevo −27% | 0 | 0 | 0 |
| Official · Podgorica | 2.7 | 1.5 | 13.4 | 12.3 | +19% | −11% | −44% | Medium | Podgorica −44% | 0 | 0 | 0 |
| Official · Pristina | - | - | - | - | +4% | −22% | −60% | Medium | Pristina −60% | 0 | 0 | 0 |
| All data · Skopje | 2.6 | 1.4 | 19.0 | 17.4 | +13% | −15% | −47% | Low | Skopje −47% | 1 | 0 | 0 |
| All data · Belgrade | 3.4 | 1.7 | 25.6 | 17.1 | +6% | −21% | −52% | Medium | Belgrade −52% | 0 | 0 | 0 |
| All data · Sofia | 1.9 | 1.4 | 17.5 | 11.1 | +13% | −16% | −26% | Medium | Sofia −26% | 0 | 0 | 0 |
| All data · Zagreb | 4.0 | 2.0 | 13.4 | 13.4 | +19% | −11% | −50% | Medium | Zagreb −50% | 0 | 0 | 0 |
| All data · Ljubljana | 7.4 | 3.2 | 18.9 | 19.6 | +6% | −21% | −57% | High | Ljubljana −57% | 0 | 0 | 0 |
| All data · Bucharest | 2.2 | 1.2 | 13.0 | 10.2 | +9% | −18% | −77% | High | Bucharest −77% | 1 | 0 | 0 |
| All data · Athens | 4.7 | 1.4 | 7.5 | 8.0 | +5% | −22% | −70% | Medium | Athens −70% | 1 | 0 | 0 |
| All data · Tirana | 2.0 | 1.3 | 18.7 | 17.7 | +9% | −19% | −6% | Low | Tirana −6% | 1 | 1 | 1 |
| All data · Sarajevo | 1.8 | 1.3 | 13.1 | 14.9 | +21% | −9% | −27% | Low | Sarajevo −27% | 0 | 0 | 0 |
| All data · Podgorica | 2.7 | 1.5 | 13.4 | 12.3 | +19% | −11% | −44% | Medium | Podgorica −44% | 0 | 0 | 0 |
| All data · Pristina | 2.3 | 0.9 | 15.9 | 13.2 | +4% | −22% | −60% | Medium | Pristina −60% | 1 | 0 | 0 |

## v1.1 faq

| page | FAQ: gold 2010 | FAQ: gold latest week | FAQ: gold as of | FAQ: gold multiple | FAQ: median in gold | FAQ: cheaper in gold | FAQ: median apartment rise | FAQ: gold rise | FAQ: median period | FAQ: 12-month window | FAQ: Bucharest question | FAQ: Bucharest in euros | FAQ: Bucharest in gold | FAQ: Bucharest quarter | FAQ: Ljubljana € per m² | FAQ: Ljubljana quarter | FAQ: Ljubljana rank | FAQ: Ljubljana kg | FAQ: Ljubljana years | FAQ: later base cities | FAQ: estimate cities | FAQ: confidence counts | FAQ: rated capitals | FAQ: official publishers | FAQ: all-data publishers | FAQ: latest price quarter |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FAQ | €29,700 | €109,400 | 18 Dec 2026 | 3.7 | −51% | all 10 | +106% | +319% | Q2 2026 | Q2 2025 → Q2 2026 | Why is Bucharest down in euros? | −4% | −77% | Q2 2026 | €5,633 | Q2 2026 | the highest | 3.2 | 19.6 | Sarajevo 2015 and Pristina 2018 | Athens, Bucharest, Pristina, Skopje and Tirana | 2 High, 6 Medium and 2 Low | 10 | 14 | 5 | Q3 2026 |

## v1.1 joins

| join | Join growth before | Join growth after | Non-joiners growth before | Non-joiners growth after | Non-joiners compared |
|---|---|---|---|---|---|
| Croatia joins the EU (2013) | −4.6% | −1.5% | −2.3% | +0.3% | 3 |
| Montenegro joins NATO (2017) | +1.3% | −4.5% | +5.5% | +11.0% | 1 |
| North Macedonia joins NATO (2020) | +2.7% | +12.0% | +7.1% | +14.6% | 2 |
| Croatia joins the euro area (2023) | +13.0% | +8.9% | +11.2% | +4.8% | 4 |
| Bulgaria joins the euro area (2026) | - | - | - | - | - |

