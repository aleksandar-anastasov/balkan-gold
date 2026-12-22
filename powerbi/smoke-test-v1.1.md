# Version 1.1 smoke test: expected values

Expected results of the nine v1.1 `EVALUATE`s at the end of `dax/measures.dax`, for data of 2026-12-20. They are recomputed from `data/processed` with pandas, independently of the DAX (`qa/check_headlines.py`), and checked on every run of that script. Regenerate this file after a data change with `python qa/check_headlines.py --print-v11` (keep this introduction).

**How to check in Desktop.** Paste `dax/measures.dax` into DAX query view and run it. For each v1.1 result, either compare it by eye with the table below, or copy the results with their header rows into `qa/dax_result.tsv`, one after another (a blank line between them is optional), and run `python qa/check_headlines.py --dax qa/dax_result.tsv`. Each result is detected and compared on its own at full precision (the `Data tier`, `Group`, `Join` or `Page` column says which table it is; Home texts are compared character by character); a result that can't be compared is named and makes the run exit 2.

**Reading the tables.**
- `-` = blank in DAX: no value, never a guess. Skopje, Athens and Pristina have no Official € level (index only); Bucharest is under review and Tirana has no Official price source. With All data, Skopje (NBRM average asking price, Q3 2024, carried by the NBRM index), Pristina (listings average, 2024-Q4, carried by the KAS index, from 2018), Athens (Spitogatos asking price, Athens centre, 2026-Q1, carried by the Bank of Greece index), Bucharest and Tirana (Deloitte points, 2022–2025 and 2024–2025) gain € values; their index measures stay blank or Official.
- Percentages: the change rounded to a whole percent (joins: one decimal). 12-month changes compare each city's latest index quarter with the same quarter a year earlier; for Bucharest with All data, the last two annual points (2024 to 2025); for Tirana with All data, the Bank of Albania survey index over its own latest 12 months (Q2 2025 to Q2 2026), an estimate that never sets the group's common window. With All data, Tirana's index (2013 = 100, treated as lek and converted to EUR) also enters sections 1 and 4 as an estimate.
- Group medians: each city on its own base year. Groups follow membership today (`city_groups.csv`). The gap is the group's median minus its opposite's (non-EU for EU, ...), in index points.
- Home (the story page, `home.md`): always Official data for all capitals. The strip: the median kg of gold for 70 m² (each capital's first year with a € level, then latest), the median years of average net pay (first year with a € level and a wage, then latest), and the median 12-month change in € and in gold; the small print names the count and the later base years.
- Section 1 (Gold or apartment): four views (tier · group · highlighted capital). Without a highlight the chart shows the group median: the apartment line is the median of the capitals' € indices, each on its own base year, up to the last quarter every one of them has reached; gold is on 2010. With a capital highlighted, both lines are on its base year and end at its latest quarter. The texts are compared character by character.
- Section 2 (Kilograms of gold): three views (tier · group). Counts, the median kg of gold for 70 m² (each capital's first year with a € level, then latest), and the header, conclusion and how-to-read texts, compared character by character. The conclusion (biggest drop, least and most gold today) uses Official levels only, in both tiers.
- Joins: average yearly growth of the apartment € index, from up to 3 years before the join year to the join year, and from the join year to up to 3 complete years after; non-joiners = capitals outside the group today with data in all three years. Bulgaria's euro entry (2026) is too recent: no complete year after it.
- Questions ("Start with a question"): four views (tier · group). Each answer is an opening, line 1 and line 2, compared character by character with their estimate markup (`<span style='color:#9A7B45;'>…(estimate)</span>`). Q1 and Q4 use Official data and follow the group; Q6 uses Official data for all capitals; Q2, Q3 (line 1) and Q5 follow both. Counts on price in salaries use the rounded value: below 100 "wages rose faster", above 100 slower, 100 (0%) "about even" (named). Q5 with All data lists the All-data annual changes as "Estimates: …". Q5 uses one common 12-month window per group (the latest quarter all its capitals with quarterly data have), named in line 1; gold's change is the same in every group with the same window. Q4 line 1 counts the side its opening names. "changed by All data" appears only when All data is on and the answer differs from the Official one.

## v1.1 cities, Official

| city | Level base year | Kg of gold per 70 m² (base year) | Kg of gold per 70 m² (latest) | Years of average net salary per 70 m² (base year) | Years of average net salary per 70 m² (latest) | Years of minimum net salary per 70 m² (base year) | Years of minimum net salary per 70 m² (latest) | 12-month change in € | 12-month change in gold | 12-month change in salaries | € level tier | Dumbbell second source | Dumbbell second source label |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Skopje | - | - | - | - | - | - | - | +10% | −12% | +5% | - | - | - |
| Belgrade | 2010 | 3.43 | 1.66 | 25.6 | 17.1 | 45.4 | 31.3 | +6% | −21% | −2% | Official | - | - |
| Sofia | 2010 | 1.89 | 1.40 | 17.5 | 11.1 | 48.1 | 31.3 | +13% | −16% | 0% | Official | - | - |
| Zagreb | 2010 | 3.97 | 1.97 | 13.4 | 13.4 | 32.8 | 25.7 | +19% | −11% | +13% | Official | - | - |
| Ljubljana | 2010 | 7.36 | 3.16 | 18.9 | 19.6 | 35.5 | 32.9 | +6% | −21% | +1% | Official | - | - |
| Bucharest | - | - | - | - | - | - | - | - | - | - | - | - | - |
| Athens | - | - | - | - | - | - | - | +5% | −22% | −1% | - | - | - |
| Tirana | - | - | - | - | - | - | - | - | - | - | - | - | - |
| Sarajevo | 2015 | 1.83 | 1.30 | 13.1 | 14.9 | - | - | +4% | −17% | −2% | Official | - | - |
| Podgorica | 2010 | 2.68 | 1.49 | 13.4 | 12.3 | - | - | +18% | −6% | −4% | Official | - | - |
| Pristina | - | - | - | - | - | - | - | +12% | −10% | −9% | - | - | - |

## v1.1 groups, Official

| group | Price in gold (latest), group median | Price in salaries (latest), group median | Kg of gold (latest), group median | Years of average salary (latest), group median | 12-month change in €, group median | Cities cheaper in gold | Cities where apartments beat wages | Group gap in gold | Group gap in salaries |
|---|---|---|---|---|---|---|---|---|---|
| All capitals | 49.7 | 91.8 | 1.57 | 14.1 | +13% | 9 | 3 | - | - |
| EU | 46.3 | 101.8 | 1.97 | 13.4 | +10% | 4 | 2 | -6.8 | 10.2 |
| non-EU | 53.1 | 91.7 | 1.49 | 14.9 | +13% | 5 | 1 | 6.8 | -10.2 |
| NATO | 51.4 | 95.9 | 1.73 | 12.9 | +13% | 6 | 2 | 3.0 | 12.7 |
| non-NATO | 48.3 | 83.2 | 1.48 | 16.0 | +6% | 3 | 1 | -3.0 | -12.7 |
| uses the euro | 46.3 | 95.9 | 1.73 | 12.9 | +10% | 6 | 2 | -6.8 | 4.2 |
| non-euro | 53.1 | 91.7 | 1.48 | 16.0 | +13% | 3 | 1 | 6.8 | -4.2 |

## v1.1 cities, All data

| city | Level base year | Kg of gold per 70 m² (base year) | Kg of gold per 70 m² (latest) | Years of average net salary per 70 m² (base year) | Years of average net salary per 70 m² (latest) | Years of minimum net salary per 70 m² (base year) | Years of minimum net salary per 70 m² (latest) | 12-month change in € | 12-month change in gold | 12-month change in salaries | € level tier | Dumbbell second source | Dumbbell second source label |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Skopje | 2010 | 2.56 | 1.36 | 19.0 | 17.4 | 41.6 | 33.0 | +10% | −12% | +5% | All data | - | - |
| Belgrade | 2010 | 3.43 | 1.66 | 25.6 | 17.1 | 45.4 | 31.3 | +6% | −21% | −2% | Official | 1.64 | Deloitte Property Index (15th edition), €2,923/m², 2025 |
| Sofia | 2010 | 1.89 | 1.40 | 17.5 | 11.1 | 48.1 | 31.3 | +13% | −16% | 0% | Official | - | - |
| Zagreb | 2010 | 3.97 | 1.97 | 13.4 | 13.4 | 32.8 | 25.7 | +19% | −11% | +13% | Official | - | - |
| Ljubljana | 2010 | 7.36 | 3.16 | 18.9 | 19.6 | 35.5 | 32.9 | +6% | −21% | +1% | Official | 3.09 | Deloitte Property Index (14th edition), €5,500/m², 2024 |
| Bucharest | 2022 | 2.16 | 1.24 | 13.0 | 10.2 | - | - | +15% | −16% | +6% | All data | - | - |
| Athens | 2010 | 4.68 | 1.42 | 7.5 | 8.0 | - | - | +5% | −22% | −1% | All data | - | - |
| Tirana | 2024 | 1.97 | 1.28 | 18.7 | 17.7 | 33.5 | 33.8 | +13% | −16% | +2% | All data | - | - |
| Sarajevo | 2015 | 1.83 | 1.30 | 13.1 | 14.9 | - | - | +4% | −17% | −2% | Official | 1.07 | Deloitte Property Index (14th edition), €1,823/m², 2024 |
| Podgorica | 2010 | 2.68 | 1.49 | 13.4 | 12.3 | - | - | +18% | −6% | −4% | Official | - | - |
| Pristina | 2018 | 2.25 | 0.90 | 15.9 | 13.2 | - | - | +12% | −10% | −9% | All data | - | - |

## v1.1 groups, All data

| group | Price in gold (latest), group median | Price in salaries (latest), group median | Kg of gold (latest), group median | Years of average salary (latest), group median | 12-month change in €, group median | Cities cheaper in gold | Cities where apartments beat wages | Group gap in gold | Group gap in salaries |
|---|---|---|---|---|---|---|---|---|---|
| All capitals | 51.4 | 95.9 | 1.40 | 13.4 | +13% | 9 | 4 | - | - |
| EU | 46.3 | 101.8 | 1.42 | 11.1 | +13% | 4 | 2 | -8.0 | 10.1 |
| non-EU | 54.3 | 91.7 | 1.33 | 16.0 | +13% | 5 | 2 | 8.0 | -10.1 |
| NATO | 53.1 | 99.9 | 1.41 | 12.9 | +13% | 6 | 3 | 4.8 | 16.7 |
| non-NATO | 48.3 | 83.2 | 1.30 | 14.9 | +6% | 3 | 1 | -4.8 | -16.7 |
| uses the euro | 46.3 | 95.9 | 1.45 | 12.8 | +10% | 6 | 2 | -16.8 | -5.1 |
| non-euro | 63.1 | 101.0 | 1.30 | 17.1 | +13% | 3 | 2 | 16.8 | 5.1 |

## v1.1 home

| page | Home: kg drop city | Home: kg drop base | Home: kg drop latest | Home: kg drop base year | Home: price rise city | Home: price rise apartments | Home: price rise wages | Home: price rise base year | Home: kg base median | Home: kg latest median | Home: kg cities | Home: kg later base | Home: years base median | Home: years latest median | Home: years cities | Home: years later base | Home: 12-month € median | Home: 12-month gold median | Home: 12-month gold price median | Home: 12-month cities | Home: strip number 1 | Home: strip line 1 | Home: strip note 1 | Home: strip number 2 | Home: strip line 2 | Home: strip note 2 | Home: strip number 3 | Home: strip line 3 | Home: strip note 3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Home | Ljubljana | 7.36 | 3.16 | 2010 | Sofia | 310.3 | 451.2 | 2010 | 3.05 | 1.57 | 6 | Sarajevo from 2015 | 15.5 | 14.1 | 6 | Sarajevo from 2016, Podgorica from 2012 | +13% | −16% | +34% | 9 | 3.1 → 1.6 kg | of gold buy 70 m²: about half as much as in 2010 | Median of 6 capitals with a € level · Sarajevo from 2015 | 15.5 → 14.1 years | of average net pay buy 70 m²: slightly more affordable, as wages rose faster | Median of 6 capitals with a € level · Sarajevo from 2016, Podgorica from 2012 | +13% € · −16% gold | last 12 months: apartments rose in euros, but got cheaper in gold | Median of 9 capitals · Q2 2025 → Q2 2026 |

## v1.1 page 1

| view | Cities with price in gold | Cities cheaper in gold | Price in gold (latest), group median | P1: last quarter label | P1: apartment latest | P1: gold latest | P1 chart: series | P1: later base cities | Answer: gold or apartment | P1: conclusion | How to read: gold or apartment | P1: not ranked |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Official · All capitals | 9 | 9 | 49.7 | Q2 2026 | 208.4 | 419.5 | Median of all capitals | Sarajevo and Pristina | In all 9 capitals, a 70 m² apartment now costs less gold than in its base year: about half as much (median −50%). | From 2010 to Q2 2026, the median apartment price of the 9 capitals rose 108% in euros and gold rose 319%, so the same apartment now costs about half as much gold. | Both lines = 100 in the 2010 average. The apartment line is the median of the capitals’ € indices (Sarajevo and Pristina from their own later base year). Gold above the apartment line: the apartment costs less gold than then. Pick a capital to see its own lines. | Bucharest (under review), Tirana (no source) |
| All data · EU | 4 | 4 | 46.3 | Q2 2026 | 194.3 | 419.5 | Median of capitals in “EU” | - | In all 4 capitals in “EU”, a 70 m² apartment now costs less gold than in its base year: about half as much (median −54%). | From 2010 to Q2 2026, the median apartment price of the 4 capitals in “EU” rose 94% in euros and gold rose 319%, so the same apartment now costs about half as much gold. | Both lines = 100 in the 2010 average. The apartment line is the median of the capitals’ € indices. Gold above the apartment line: the apartment costs less gold than then. Pick a capital to see its own lines. | Bucharest (under review) |
| Official · All capitals · Skopje | 9 | 9 | 49.7 | Q3 2026 | 212.7 | 400.5 | Skopje | Sarajevo and Pristina | In all 9 capitals, a 70 m² apartment now costs less gold than in its base year: about half as much (median −50%). | From 2010 to Q3 2026, apartment prices in Skopje rose 113% in euros and gold rose 301%, so the same apartment now costs about half as much gold. | Both lines = 100 in Skopje’s 2010 average. Gold above the apartment line: the apartment costs less gold than then. Clear the highlight to see the median. | Bucharest (under review), Tirana (no source) |
| Official · All capitals · Tirana | 9 | 9 | 49.7 | - | - | - | Tirana | Sarajevo and Pristina | In all 9 capitals, a 70 m² apartment now costs less gold than in its base year: about half as much (median −50%). | Tirana has no apartment price index, so there is nothing to set against gold. Clear the highlight to see the median. | No lines for Tirana: it has no apartment price index. Clear the highlight to see the median. | Bucharest (under review), Tirana (no source) |
| All data · All capitals | 10 | 9 | 51.4 | Q2 2026 | 208.9 | 419.5 | Median of all capitals | Tirana, Sarajevo and Pristina | In 9 of 10 capitals, a 70 m² apartment now costs less gold than in its base year: about half as much (median −49%). | From 2010 to Q2 2026, the median apartment price of the 10 capitals rose 109% in euros and gold rose 319%, so the same apartment now costs about half as much gold. | Both lines = 100 in the 2010 average. The apartment line is the median of the capitals’ € indices (Tirana, Sarajevo and Pristina from their own later base year). Gold above the apartment line: the apartment costs less gold than then. Pick a capital to see its own lines. | Bucharest (under review) |
| All data · All capitals · Tirana | 10 | 9 | 51.4 | Q2 2026 | 501.9 | 364.7 | Tirana | Tirana, Sarajevo and Pristina | In 9 of 10 capitals, a 70 m² apartment now costs less gold than in its base year: about half as much (median −49%). | From 2013 to Q2 2026, apartment prices in Tirana rose 402% in euros and gold rose 265%, so the same apartment now costs 38% more gold. | Both lines = 100 in Tirana’s 2013 average. Gold above the apartment line: the apartment costs less gold than then. Clear the highlight to see the median. | Bucharest (under review) |

## v1.1 questions

| view | Q: estimate cities | Section showing | Q: cities with price in salaries | Q: cities where wages rose faster | Q: cities where wages rose slower | Q: cities about even | Q1: opening | Q1: line 1 | Q1: line 2 | Q2: opening | Q2: line 1 | Q2: line 2 | Q2: changed by All data | Q3: opening | Q3: line 1 | Q3: line 2 | Q3: changed by All data | Q4: opening | Q4: line 1 | Q4: line 2 | Q4: changed by All data | Q5: opening | Q5: line 1 | Q5: line 2 | Q5: changed by All data | Q6: opening | Q6: line 1 | Q6: line 2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Official · All capitals | Athens, Bucharest, Pristina, Skopje and Tirana | Showing: Official data · All capitals | 9 | 5 | 3 | Zagreb | Gold. | Gold ×4.2, apartments ×2.1 since 2010. | Fell most in gold: Athens −70%; least: Sofia −26%. | From 1.3 to 3.2 kg. | Least in Sarajevo, most in Ljubljana. | Biggest drop since 2010: Ljubljana, 7.4 → 3.2 kg. | - | From 11 to 20 years. | 11.1 in Sofia, 19.6 in Ljubljana. | More affordable now in 5 capitals, less in 3; about the same in Zagreb. | - | Mostly not. | Wages rose faster in 5 of 9 capitals; about even in Zagreb. | Sofia: apartments +210%, wages +351%.<br>Athens: +27% vs +16%. | - | Up in euros, down in gold. | Apartments +13% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Sarajevo +21%; slowest: Pristina +4%. | - | Only slightly. | Since 2010, apartments got 54% cheaper in gold in EU capitals, 47% outside. | NATO made almost no difference (49% vs 52%). |
| All data · All capitals | Athens, Bucharest, Pristina, Skopje and Tirana | Showing: All data · All capitals | 10 | 5 | 4 | Zagreb | Gold. | Gold ×4.2, apartments ×2.1 since 2010. | Fell most in gold: Athens −70%; least: Sofia −26%. | From 0.9 to 3.2 kg. | <span style='color:#9A7B45;'>Least in Pristina (estimate)</span>, most in Ljubljana. | Biggest drop since 2010: Ljubljana, 7.4 → 3.2 kg. | changed by All data | From 8 to 20 years. | <span style='color:#9A7B45;'>8.0 in Athens (estimate)</span>, 19.6 in Ljubljana. | More affordable now in 5 capitals, less in 3; about the same in Zagreb. | changed by All data | About evenly. | Wages rose faster in 5 of 10 capitals; about even in Zagreb. | Sofia: apartments +210%, wages +351%.<br>Athens: +27% vs +16%. | changed by All data | Up in euros, down in gold. | Apartments +13% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Sarajevo +21%; slowest: Pristina +4%. <span style='color:#9A7B45;'>Estimates: Bucharest +15%, Tirana +13% (latest available periods).</span> | changed by All data | Only slightly. | Since 2010, apartments got 54% cheaper in gold in EU capitals, 47% outside. | NATO made almost no difference (49% vs 52%). |
| Official · EU | Athens, Bucharest, Pristina, Skopje and Tirana | Showing: Official data · EU | 4 | 1 | 2 | Zagreb | Gold. | Gold ×4.2, apartments ×1.9 since 2010. | Fell most in gold: Athens −70%; least: Sofia −26%. | From 1.4 to 3.2 kg. | Least in Sofia, most in Ljubljana. | Biggest drop since 2010: Ljubljana, 7.4 → 3.2 kg. | - | From 11 to 20 years. | 11.1 in Sofia, 19.6 in Ljubljana. | More affordable now in 1 capital, less in 2; about the same in Zagreb. | - | Mostly yes. | Prices rose faster in 2 of 4 capitals; wages in 1; about even in Zagreb. | Sofia: apartments +210%, wages +351%.<br>Athens: +27% vs +16%. | - | Up in euros, down in gold. | Apartments +10% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Zagreb +19%; slowest: Athens +5%. | - | Only slightly. | Since 2010, apartments got 54% cheaper in gold in EU capitals, 47% outside. | NATO made almost no difference (49% vs 52%). |
| All data · EU | Athens, Bucharest, Pristina, Skopje and Tirana | Showing: All data · EU | 4 | 1 | 2 | Zagreb | Gold. | Gold ×4.2, apartments ×1.9 since 2010. | Fell most in gold: Athens −70%; least: Sofia −26%. | From 1.2 to 3.2 kg. | <span style='color:#9A7B45;'>Least in Bucharest (estimate)</span>, most in Ljubljana. | Biggest drop since 2010: Ljubljana, 7.4 → 3.2 kg. | changed by All data | From 8 to 20 years. | <span style='color:#9A7B45;'>8.0 in Athens (estimate)</span>, 19.6 in Ljubljana. | More affordable now in 1 capital, less in 2; about the same in Zagreb. | changed by All data | Mostly yes. | Prices rose faster in 2 of 4 capitals; wages in 1; about even in Zagreb. | Sofia: apartments +210%, wages +351%.<br>Athens: +27% vs +16%. | - | Up in euros, down in gold. | Apartments +13% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Zagreb +19%; slowest: Athens +5%. <span style='color:#9A7B45;'>Estimates: Bucharest +15% (2024 → 2025).</span> | changed by All data | Only slightly. | Since 2010, apartments got 54% cheaper in gold in EU capitals, 47% outside. | NATO made almost no difference (49% vs 52%). |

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
| Official · EU | 3 | 1 | 17.5 | -0.0 | 13.4 | 35.5 | 31.3 | In 1 of 3 capitals in “EU” with a € level and a wage, 70 m² now take fewer years of average net pay than then (median change: none). | Fewest years today: Sofia, 11.1; most: Ljubljana, 19.6. Biggest fall: Sofia, 17.5 → 11.1 years. | Left dot: first year with a € level and a wage; right dot: now (wages: the last 12 published months); pointing left: more affordable. Capitals without an official € level are listed at the bottom. |
| All data · EU | 5 | 2 | 13.4 | -0.0 | 11.1 | 35.5 | 31.3 | In 2 of 5 capitals in “EU” with a € level and a wage, 70 m² now take fewer years of average net pay than then (median change: none). | Fewest years today: <span style='color:#9A7B45;'>Athens, 8.0 (estimate)</span>; most: Ljubljana, 19.6. Biggest fall: Sofia, 17.5 → 11.1 years. | Left dot: first year with a € level and a wage; right dot: now (wages: the last 12 published months); pointing left: more affordable. Hollow dots: estimates, only where no official level exists. Diamonds: a second source, for comparison only. |
| Official · non-EU | 3 | 2 | 13.4 | -1.1 | 14.9 | 45.4 | 31.3 | In 2 of 3 capitals in “non-EU” with a € level and a wage, 70 m² now take fewer years of average net pay than then (median change: −1.1 years). | Fewest years today: Podgorica, 12.3; most: Belgrade, 17.1. Biggest fall: Belgrade, 25.6 → 17.1 years. | Left dot: first year with a € level and a wage; right dot: now (wages: the last 12 published months); pointing left: more affordable. Capitals without an official € level are listed at the bottom. |
| All data · non-EU | 6 | 5 | 17.3 | -1.3 | 16.0 | 41.6 | 33.0 | In 5 of 6 capitals in “non-EU” with a € level and a wage, 70 m² now take fewer years of average net pay than then (median change: −1.3 years). | Fewest years today: Podgorica, 12.3; most: <span style='color:#9A7B45;'>Tirana, 17.7 (estimate)</span>. Biggest fall: Belgrade, 25.6 → 17.1 years. | Left dot: first year with a € level and a wage; right dot: now (wages: the last 12 published months); pointing left: more affordable. Hollow dots: estimates, only where no official level exists. Diamonds: a second source, for comparison only. |

## v1.1 section 4

| view | S4: apartments median | S4: wages median | S4: consumer prices median | Answer: prices since 2010 | S4: conclusion |
|---|---|---|---|---|---|
| Official · All capitals | 208.4 | 207.8 | 154.2 | Mostly not: wages rose faster in 5 of 9 capitals; about even in Zagreb. | Biggest rise: Sofia, apartments +210% vs wages +351%. Smallest: Athens, +27% vs +16%. |
| All data · All capitals | 208.4 | 207.8 | 154.2 | About evenly: wages rose faster in 5 of 10 capitals; about even in Zagreb. | Biggest rise: Sofia, apartments +210% vs wages +351%. Smallest: Athens, +27% vs +16%. |
| Official · EU | 194.3 | 191.2 | 149.2 | Mostly yes: prices rose faster in 2 of 4 capitals; wages in 1; about even in Zagreb. | Biggest rise: Sofia, apartments +210% vs wages +351%. Smallest: Athens, +27% vs +16%. |
| All data · EU | 194.3 | 191.2 | 149.2 | Mostly yes: prices rose faster in 2 of 4 capitals; wages in 1; about even in Zagreb. | Biggest rise: Sofia, apartments +210% vs wages +351%. Smallest: Athens, +27% vs +16%. |
| Official · non-EU | 212.7 | 207.8 | 166.9 | Mostly not: wages rose faster in 4 of 5 capitals. | Biggest rise: Sarajevo (since 2016), apartments +136% vs wages +102%. Smallest: Pristina (since 2018), +37% vs +56%. |
| All data · non-EU | 212.7 | 207.8 | 166.9 | Mostly not: wages rose faster in 4 of 6 capitals. | Biggest rise: Sarajevo (since 2016), apartments +136% vs wages +102%. Smallest: Pristina (since 2018), +37% vs +56%. |

## v1.1 section 5

| view | 12-month change in €, group median | 12-month change in gold, group median | Cities with 12-month change | 12-month common window | Answer: last 12 months | Q5: line 2 | How to read: last 12 months |
|---|---|---|---|---|---|---|---|
| Official · All capitals | +13% | −16% | 9 | Q2 2025 → Q2 2026 | Up in euros, down in gold: apartments +13% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Sarajevo +21%; slowest: Pristina +4%. | One 12-month window for every capital: Q2 2025 → Q2 2026, the latest quarter all of them have. Green: the apartment price in euros; gold: the same price measured in gold (below zero: cheaper in gold). |
| All data · All capitals | +13% | −16% | 11 | Q2 2025 → Q2 2026 | Up in euros, down in gold: apartments +13% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Sarajevo +21%; slowest: Pristina +4%. <span style='color:#9A7B45;'>Estimates: Bucharest +15%, Tirana +13% (latest available periods).</span> | One 12-month window for every capital: Q2 2025 → Q2 2026, the latest quarter all of them have. Green: the apartment price in euros; gold: the same price measured in gold (below zero: cheaper in gold). Hollow bars: estimates from All data, each over its own period (see the tooltip). |
| Official · EU | +10% | −18% | 4 | Q2 2025 → Q2 2026 | Up in euros, down in gold: apartments +10% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Zagreb +19%; slowest: Athens +5%. | One 12-month window for every capital: Q2 2025 → Q2 2026, the latest quarter all of them have. Green: the apartment price in euros; gold: the same price measured in gold (below zero: cheaper in gold). |
| All data · EU | +13% | −16% | 5 | Q2 2025 → Q2 2026 | Up in euros, down in gold: apartments +13% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Zagreb +19%; slowest: Athens +5%. <span style='color:#9A7B45;'>Estimates: Bucharest +15% (2024 → 2025).</span> | One 12-month window for every capital: Q2 2025 → Q2 2026, the latest quarter all of them have. Green: the apartment price in euros; gold: the same price measured in gold (below zero: cheaper in gold). Hollow bars: estimates from All data, each over its own period (see the tooltip). |
| Official · non-EU | +13% | −15% | 5 | Q2 2025 → Q2 2026 | Up in euros, down in gold: apartments +13% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Sarajevo +21%; slowest: Pristina +4%. | One 12-month window for every capital: Q2 2025 → Q2 2026, the latest quarter all of them have. Green: the apartment price in euros; gold: the same price measured in gold (below zero: cheaper in gold). |
| All data · non-EU | +13% | −16% | 6 | Q2 2025 → Q2 2026 | Up in euros, down in gold: apartments +13% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Sarajevo +21%; slowest: Pristina +4%. <span style='color:#9A7B45;'>Estimates: Tirana +13% (Q2 2025 → Q2 2026).</span> | One 12-month window for every capital: Q2 2025 → Q2 2026, the latest quarter all of them have. Green: the apartment price in euros; gold: the same price measured in gold (below zero: cheaper in gold). Hollow bars: estimates from All data, each over its own period (see the tooltip). |

## v1.1 section 6

| view | Answer: groups | S6: conclusion | How to read: groups |
|---|---|---|---|
| Official · All capitals | Only slightly: since 2010, apartments got 54% cheaper in gold in EU capitals, 47% outside. | NATO made almost no difference (49% vs 52%). The euro made a small difference (54% vs 47%). | Medians of each group’s capitals, by membership today (Official data, whatever the filters say): the change in gold and in salaries since the base year. Uses the euro: members and unilateral users (Montenegro, Kosovo). A few cities each: a difference, not proof of cause. |
| All data · EU | Only slightly: since 2010, apartments got 54% cheaper in gold in EU capitals, 47% outside. | NATO made almost no difference (49% vs 52%). The euro made a small difference (54% vs 47%). | Medians of each group’s capitals, by membership today (Official data, whatever the filters say): the change in gold and in salaries since the base year. Uses the euro: members and unilateral users (Montenegro, Kosovo). A few cities each: a difference, not proof of cause. |

## v1.1 section 4 cities

| city | S4: city label | S4: apartments change | S4: wages change | S4: consumer prices change | S4: is estimate |
|---|---|---|---|---|---|
| Official · Skopje | Skopje | +113% | +132% | +67% | 0 |
| Official · Belgrade | Belgrade | +103% | +204% | +117% | 0 |
| Official · Sofia | Sofia | +210% | +351% | +54% | 0 |
| Official · Zagreb | Zagreb | +108% | +109% | +55% | 0 |
| Official · Ljubljana | Ljubljana | +80% | +74% | +44% | 0 |
| Official · Athens | Athens | +27% | +16% | +29% | 0 |
| Official · Sarajevo | Sarajevo (since 2016) | +136% | +102% | - | 0 |
| Official · Podgorica | Podgorica (since 2012) | +125% | +108% | - | 0 |
| Official · Pristina | Pristina (since 2018) | +37% | +56% | +40% | 0 |
| All data · Skopje | Skopje | +113% | +132% | +67% | 0 |
| All data · Belgrade | Belgrade | +103% | +204% | +117% | 0 |
| All data · Sofia | Sofia | +210% | +351% | +54% | 0 |
| All data · Zagreb | Zagreb | +108% | +109% | +55% | 0 |
| All data · Ljubljana | Ljubljana | +80% | +74% | +44% | 0 |
| All data · Athens | Athens | +27% | +16% | +29% | 0 |
| All data · Tirana | Tirana (since 2024, estimate) | +35% | +22% | +5% | 1 |
| All data · Sarajevo | Sarajevo (since 2016) | +136% | +102% | - | 0 |
| All data · Podgorica | Podgorica (since 2012) | +125% | +108% | - | 0 |
| All data · Pristina | Pristina (since 2018) | +37% | +56% | +40% | 0 |

## v1.1 section 5 cities

| city | S5: € change | S5: gold change | S5: is estimate |
|---|---|---|---|
| Official · Skopje | +13% | −15% | 0 |
| Official · Belgrade | +6% | −21% | 0 |
| Official · Sofia | +13% | −16% | 0 |
| Official · Zagreb | +19% | −11% | 0 |
| Official · Ljubljana | +6% | −21% | 0 |
| Official · Athens | +5% | −22% | 0 |
| Official · Sarajevo | +21% | −9% | 0 |
| Official · Podgorica | +19% | −11% | 0 |
| Official · Pristina | +4% | −22% | 0 |
| All data · Skopje | +13% | −15% | 0 |
| All data · Belgrade | +6% | −21% | 0 |
| All data · Sofia | +13% | −16% | 0 |
| All data · Zagreb | +19% | −11% | 0 |
| All data · Ljubljana | +6% | −21% | 0 |
| All data · Bucharest | +15% | −16% | 1 |
| All data · Athens | +5% | −22% | 0 |
| All data · Tirana | +13% | −16% | 1 |
| All data · Sarajevo | +21% | −9% | 0 |
| All data · Podgorica | +19% | −11% | 0 |
| All data · Pristina | +4% | −22% | 0 |

## v1.1 section 6 groups

| group | S6: row label | S6: gold change | S6: salaries change |
|---|---|---|---|
| EU | EU · 4 capitals | −54% | +2% |
| non-EU | non-EU · 5 capitals | −47% | −8% |
| NATO | NATO · 6 capitals | −49% | −4% |
| non-NATO | non-NATO · 3 capitals | −52% | −17% |
| uses the euro | uses the euro · 6 capitals | −54% | −4% |
| non-euro | non-euro · 3 capitals | −47% | −8% |

## v1.1 joins

| join | Join growth before | Join growth after | Non-joiners growth before | Non-joiners growth after | Non-joiners compared |
|---|---|---|---|---|---|
| Croatia joins the EU (2013) | −4.6% | −1.5% | −2.3% | +0.3% | 3 |
| Montenegro joins NATO (2017) | +1.3% | −4.5% | +5.5% | +11.0% | 1 |
| North Macedonia joins NATO (2020) | +2.7% | +12.0% | +7.1% | +14.6% | 2 |
| Croatia joins the euro area (2023) | +13.0% | +8.9% | +12.0% | +6.1% | 3 |
| Bulgaria joins the euro area (2026) | - | - | - | - | - |

