# Version 1.1 smoke test: expected values

Expected results of the nine v1.1 `EVALUATE`s at the end of `dax/measures.dax`, for data of 2026-12-20. They are recomputed from `data/processed` with pandas, independently of the DAX (`qa/check_headlines.py`), and checked on every run of that script. Regenerate this file after a data change with `python qa/check_headlines.py --print-v11` (keep this introduction).

**How to check in Desktop.** Paste `dax/measures.dax` into DAX query view and run it. For each v1.1 result, either compare it by eye with the table below, or copy the results with their header rows into `qa/dax_result.tsv`, one after another (a blank line between them is optional), and run `python qa/check_headlines.py --dax qa/dax_result.tsv`. Each result is detected and compared on its own at full precision (the `Data tier`, `Group`, `Join` or `Page` column says which table it is; Home texts are compared character by character); a result that can't be compared is named and makes the run exit 2.

**Reading the tables.**
- `-` = blank in DAX: no value, never a guess. Skopje, Athens and Pristina have no Official € level (index only); Bucharest is under review and Tirana has no Official price source. With All data, Skopje (NBRM average asking price, Q3 2024, carried by the NBRM index), Pristina (listings average, 2024-Q4, carried by the KAS index, from 2018), Athens (Spitogatos asking price, Athens centre, 2026-Q1, carried by the Bank of Greece index), Bucharest and Tirana (Deloitte points, 2022–2025 and 2024–2025) gain € values; their index measures stay blank or Official.
- Percentages: the change rounded to a whole percent (joins: one decimal). 12-month changes compare each city's latest index quarter with the same quarter a year earlier; for Bucharest and Tirana with All data, the last two annual points (2024 to 2025).
- Group medians: each city on its own base year. Groups follow membership today (`city_groups.csv`). The gap is the group's median minus its opposite's (non-EU for EU, ...), in index points.
- Home (the story page, `home.md`): always Official data for all capitals. The strip: the median kg of gold for 70 m² (each capital's first year with a € level, then latest), the median years of average net pay (first year with a € level and a wage, then latest), and the median 12-month change in € and in gold; the small print names the count and the later base years.
- Section 1 (Gold or apartment): four views (tier · group · highlighted capital). Without a highlight the chart shows the group median: the apartment line is the median of the capitals' € indices, each on its own base year, up to the last quarter every one of them has reached; gold is on 2010. With a capital highlighted, both lines are on its base year and end at its latest quarter. The texts are compared character by character.
- Section 2 (Kilograms of gold): three views (tier · group). Counts, the median kg of gold for 70 m² (each capital's first year with a € level, then latest), and the header, conclusion and how-to-read texts, compared character by character. The conclusion (biggest drop, least and most gold today) uses Official levels only, in both tiers.
- Joins: average yearly growth of the apartment € index, from up to 3 years before the join year to the join year, and from the join year to up to 3 complete years after; non-joiners = capitals outside the group today with data in all three years. Bulgaria's euro entry (2026) is too recent: no complete year after it.
- Questions ("Start with a question"): four views (tier · group). Each answer is an opening, line 1 and line 2, compared character by character with their estimate markup (`<span style='color:#9A7B45;'>…(estimate)</span>`). Q1 and Q4 use Official data and follow the group; Q6 uses Official data for all capitals; Q2, Q3 (line 1) and Q5 follow both. Counts on price in salaries use the rounded value: below 100 "wages rose faster", above 100 slower, 100 (0%) "about even" (named). Q5 with All data lists the All-data annual changes as "Estimates: …". Q5 uses one common 12-month window per group (the latest quarter all its capitals with quarterly data have), named in line 1; gold's change is the same in every group with the same window. Q4 line 1 counts the side its opening names. "changed by All data" appears only when All data is on and the answer differs from the Official one.

## v1.1 cities, Official

| city | Level base year | Kg of gold per 70 m² (base year) | Kg of gold per 70 m² (latest) | Years of average net salary per 70 m² (base year) | Years of average net salary per 70 m² (latest) | Years of minimum net salary per 70 m² (base year) | Years of minimum net salary per 70 m² (latest) | 12-month change in € | 12-month change in gold | 12-month change in salaries | € level tier |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Skopje | - | - | - | - | - | - | - | +10% | −12% | +5% | - |
| Belgrade | 2010 | 3.43 | 1.66 | 25.6 | 17.1 | 45.4 | 31.3 | +6% | −21% | −2% | Official |
| Sofia | 2010 | 1.89 | 1.40 | 17.5 | 11.1 | 48.1 | 31.3 | +13% | −16% | 0% | Official |
| Zagreb | 2010 | 3.97 | 1.97 | 13.4 | 13.4 | 32.8 | 25.7 | +19% | −11% | +13% | Official |
| Ljubljana | 2010 | 7.36 | 3.16 | 18.9 | 19.6 | 35.5 | 32.9 | +6% | −21% | +1% | Official |
| Bucharest | - | - | - | - | - | - | - | - | - | - | - |
| Athens | - | - | - | - | - | - | - | +5% | −22% | −1% | - |
| Tirana | - | - | - | - | - | - | - | - | - | - | - |
| Sarajevo | 2015 | 1.83 | 1.30 | 13.1 | 14.9 | - | - | +4% | −17% | −2% | Official |
| Podgorica | 2010 | 2.68 | 1.49 | 13.4 | 12.3 | - | - | +18% | −6% | −4% | Official |
| Pristina | - | - | - | - | - | - | - | +12% | −10% | −9% | - |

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

| city | Level base year | Kg of gold per 70 m² (base year) | Kg of gold per 70 m² (latest) | Years of average net salary per 70 m² (base year) | Years of average net salary per 70 m² (latest) | Years of minimum net salary per 70 m² (base year) | Years of minimum net salary per 70 m² (latest) | 12-month change in € | 12-month change in gold | 12-month change in salaries | € level tier |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Skopje | 2010 | 2.56 | 1.36 | 19.0 | 17.4 | 41.6 | 33.0 | +10% | −12% | +5% | All data |
| Belgrade | 2010 | 3.43 | 1.66 | 25.6 | 17.1 | 45.4 | 31.3 | +6% | −21% | −2% | Official |
| Sofia | 2010 | 1.89 | 1.40 | 17.5 | 11.1 | 48.1 | 31.3 | +13% | −16% | 0% | Official |
| Zagreb | 2010 | 3.97 | 1.97 | 13.4 | 13.4 | 32.8 | 25.7 | +19% | −11% | +13% | Official |
| Ljubljana | 2010 | 7.36 | 3.16 | 18.9 | 19.6 | 35.5 | 32.9 | +6% | −21% | +1% | Official |
| Bucharest | 2022 | 2.16 | 1.24 | 13.0 | 10.2 | - | - | +15% | −16% | +6% | All data |
| Athens | 2010 | 4.68 | 1.42 | 7.5 | 8.0 | - | - | +5% | −22% | −1% | All data |
| Tirana | 2024 | 1.97 | 1.28 | 18.7 | 17.7 | 33.5 | 33.8 | +5% | −24% | −6% | All data |
| Sarajevo | 2015 | 1.83 | 1.30 | 13.1 | 14.9 | - | - | +4% | −17% | −2% | Official |
| Podgorica | 2010 | 2.68 | 1.49 | 13.4 | 12.3 | - | - | +18% | −6% | −4% | Official |
| Pristina | 2018 | 2.25 | 0.90 | 15.9 | 13.2 | - | - | +12% | −10% | −9% | All data |

## v1.1 groups, All data

| group | Price in gold (latest), group median | Price in salaries (latest), group median | Kg of gold (latest), group median | Years of average salary (latest), group median | 12-month change in €, group median | Cities cheaper in gold | Cities where apartments beat wages | Group gap in gold | Group gap in salaries |
|---|---|---|---|---|---|---|---|---|---|
| All capitals | 49.7 | 91.8 | 1.40 | 13.4 | +13% | 9 | 3 | - | - |
| EU | 46.3 | 101.8 | 1.42 | 11.1 | +13% | 4 | 2 | -6.8 | 10.2 |
| non-EU | 53.1 | 91.7 | 1.33 | 16.0 | +9% | 5 | 1 | 6.8 | -10.2 |
| NATO | 51.4 | 95.9 | 1.41 | 12.9 | +13% | 6 | 2 | 3.0 | 12.7 |
| non-NATO | 48.3 | 83.2 | 1.30 | 14.9 | +6% | 3 | 1 | -3.0 | -12.7 |
| uses the euro | 46.3 | 95.9 | 1.45 | 12.8 | +10% | 6 | 2 | -6.8 | 4.2 |
| non-euro | 53.1 | 91.7 | 1.30 | 17.1 | +13% | 3 | 1 | 6.8 | -4.2 |

## v1.1 home

| page | Home: kg drop city | Home: kg drop base | Home: kg drop latest | Home: kg drop base year | Home: price rise city | Home: price rise apartments | Home: price rise wages | Home: price rise base year | Home: kg base median | Home: kg latest median | Home: kg cities | Home: kg later base | Home: years base median | Home: years latest median | Home: years cities | Home: years later base | Home: 12-month € median | Home: 12-month gold median | Home: 12-month gold price median | Home: 12-month cities | Home: strip number 1 | Home: strip line 1 | Home: strip note 1 | Home: strip number 2 | Home: strip line 2 | Home: strip note 2 | Home: strip number 3 | Home: strip line 3 | Home: strip note 3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Home | Ljubljana | 7.36 | 3.16 | 2010 | Sofia | 310.3 | 451.2 | 2010 | 3.05 | 1.57 | 6 | Sarajevo from 2015 | 15.5 | 14.1 | 6 | Sarajevo from 2016, Podgorica from 2012 | +13% | −16% | +34% | 9 | 3.1 → 1.6 kg | of gold buy 70 m²: about half as much as in 2010 | Median of 6 capitals with a € level · Sarajevo from 2015 | 15.5 → 14.1 years | of average net pay buy 70 m²: slightly more affordable, as wages rose faster | Median of 6 capitals with a € level · Sarajevo from 2016, Podgorica from 2012 | +13% € · −16% gold | last 12 months: apartments rose in euros, but got cheaper in gold | Median of 9 capitals · Q2 2025 → Q2 2026 |

## v1.1 page 1

| view | Cities with price in gold | Cities cheaper in gold | Price in gold (latest), group median | P1: last quarter label | P1: apartment latest | P1: gold latest | P1 chart: series | P1: later base cities | Answer: gold or apartment | P1: conclusion | How to read: gold or apartment | P1: not ranked |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Official · All capitals | 9 | 9 | 49.7 | Q2 2026 | 208.4 | 419.5 | Median of all capitals | Sarajevo and Pristina | In all 9 capitals, a 70 m² apartment now costs less gold than in its base year (median 50, base year = 100). | From 2010 to Q2 2026, the median apartment price of the 9 capitals rose 108% in euros and gold rose 319%, so the same apartment now costs about half as much gold. | Both lines = 100 in the 2010 average. The apartment line is the median of the capitals’ € indices (Sarajevo and Pristina from their own later base year). Gold above the apartment line: the apartment costs less gold than then. Pick a capital to see its own lines. | Bucharest (under review), Tirana (no source) |
| All data · EU | 4 | 4 | 46.3 | Q2 2026 | 194.3 | 419.5 | Median of capitals in “EU” | - | In all 4 capitals in “EU”, a 70 m² apartment now costs less gold than in its base year (median 46, base year = 100). | From 2010 to Q2 2026, the median apartment price of the 4 capitals in “EU” rose 94% in euros and gold rose 319%, so the same apartment now costs about half as much gold. | Both lines = 100 in the 2010 average. The apartment line is the median of the capitals’ € indices. Gold above the apartment line: the apartment costs less gold than then. Pick a capital to see its own lines. | Bucharest (under review) |
| Official · All capitals · Skopje | 9 | 9 | 49.7 | Q3 2026 | 212.7 | 400.5 | Skopje | Sarajevo and Pristina | In all 9 capitals, a 70 m² apartment now costs less gold than in its base year (median 50, base year = 100). | From 2010 to Q3 2026, apartment prices in Skopje rose 113% in euros and gold rose 301%, so the same apartment now costs about half as much gold. | Both lines = 100 in Skopje’s 2010 average. Gold above the apartment line: the apartment costs less gold than then. Clear the highlight to see the median. | Bucharest (under review), Tirana (no source) |
| Official · All capitals · Tirana | 9 | 9 | 49.7 | - | - | - | Tirana | Sarajevo and Pristina | In all 9 capitals, a 70 m² apartment now costs less gold than in its base year (median 50, base year = 100). | Tirana has no apartment price index, so there is nothing to set against gold. Clear the highlight to see the median. | No lines for Tirana: it has no apartment price index. Clear the highlight to see the median. | Bucharest (under review), Tirana (no source) |

## v1.1 questions

| view | Q: estimate cities | Section showing | Q: cities with price in salaries | Q: cities where wages rose faster | Q: cities where wages rose slower | Q: cities about even | Q1: opening | Q1: line 1 | Q1: line 2 | Q2: opening | Q2: line 1 | Q2: line 2 | Q2: changed by All data | Q3: opening | Q3: line 1 | Q3: line 2 | Q3: changed by All data | Q4: opening | Q4: line 1 | Q4: line 2 | Q5: opening | Q5: line 1 | Q5: line 2 | Q5: changed by All data | Q6: opening | Q6: line 1 | Q6: line 2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Official · All capitals | Athens, Bucharest, Pristina, Skopje and Tirana | Showing: Official data · All capitals | 9 | 5 | 3 | Zagreb | Gold. | Gold ×4.2, apartments ×2.1 since 2010. | Fell most in gold: Athens −70%; least: Sofia −26%. | From 1.3 to 3.2 kg. | Least in Sarajevo, most in Ljubljana. | Biggest drop since 2010: Ljubljana, 7.4 → 3.2 kg. | - | From 11 to 20 years. | 11.1 in Sofia, 19.6 in Ljubljana. | More affordable now in 5 capitals, less in 3; about the same in Zagreb. | - | Mostly not. | Wages rose faster in 5 of 9 capitals; about even in Zagreb. | Sofia: apartments +210%, wages +351%.<br>Athens: +27% vs +16%. | Up in euros, down in gold. | Apartments +13% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Sarajevo +21%; slowest: Pristina +4%. | - | Only slightly. | Since 2010, apartments got 54% cheaper in gold in EU capitals, 47% outside. | NATO made almost no difference (49% vs 52%). |
| All data · All capitals | Athens, Bucharest, Pristina, Skopje and Tirana | Showing: All data · All capitals | 9 | 5 | 3 | Zagreb | Gold. | Gold ×4.2, apartments ×2.1 since 2010. | Fell most in gold: Athens −70%; least: Sofia −26%. | From 0.9 to 3.2 kg. | <span style='color:#9A7B45;'>Least in Pristina (estimate)</span>, most in Ljubljana. | Biggest drop since 2010: Ljubljana, 7.4 → 3.2 kg. | changed by All data | From 8 to 20 years. | <span style='color:#9A7B45;'>8.0 in Athens (estimate)</span>, 19.6 in Ljubljana. | More affordable now in 5 capitals, less in 3; about the same in Zagreb. | changed by All data | Mostly not. | Wages rose faster in 5 of 9 capitals; about even in Zagreb. | Sofia: apartments +210%, wages +351%.<br>Athens: +27% vs +16%. | Up in euros, down in gold. | Apartments +13% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Sarajevo +21%; slowest: Pristina +4%. <span style='color:#9A7B45;'>Estimates: Bucharest +15%, Tirana +5% (2024 → 2025).</span> | changed by All data | Only slightly. | Since 2010, apartments got 54% cheaper in gold in EU capitals, 47% outside. | NATO made almost no difference (49% vs 52%). |
| Official · EU | Athens, Bucharest, Pristina, Skopje and Tirana | Showing: Official data · EU | 4 | 1 | 2 | Zagreb | Gold. | Gold ×4.2, apartments ×1.9 since 2010. | Fell most in gold: Athens −70%; least: Sofia −26%. | From 1.4 to 3.2 kg. | Least in Sofia, most in Ljubljana. | Biggest drop since 2010: Ljubljana, 7.4 → 3.2 kg. | - | From 11 to 20 years. | 11.1 in Sofia, 19.6 in Ljubljana. | More affordable now in 1 capital, less in 2; about the same in Zagreb. | - | Mostly yes. | Prices rose faster in 2 of 4 capitals; wages in 1; about even in Zagreb. | Sofia: apartments +210%, wages +351%.<br>Athens: +27% vs +16%. | Up in euros, down in gold. | Apartments +10% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Zagreb +19%; slowest: Athens +5%. | - | Only slightly. | Since 2010, apartments got 54% cheaper in gold in EU capitals, 47% outside. | NATO made almost no difference (49% vs 52%). |
| All data · EU | Athens, Bucharest, Pristina, Skopje and Tirana | Showing: All data · EU | 4 | 1 | 2 | Zagreb | Gold. | Gold ×4.2, apartments ×1.9 since 2010. | Fell most in gold: Athens −70%; least: Sofia −26%. | From 1.2 to 3.2 kg. | <span style='color:#9A7B45;'>Least in Bucharest (estimate)</span>, most in Ljubljana. | Biggest drop since 2010: Ljubljana, 7.4 → 3.2 kg. | changed by All data | From 8 to 20 years. | <span style='color:#9A7B45;'>8.0 in Athens (estimate)</span>, 19.6 in Ljubljana. | More affordable now in 1 capital, less in 2; about the same in Zagreb. | changed by All data | Mostly yes. | Prices rose faster in 2 of 4 capitals; wages in 1; about even in Zagreb. | Sofia: apartments +210%, wages +351%.<br>Athens: +27% vs +16%. | Up in euros, down in gold. | Apartments +13% in euros; gold about +35% (Q2 2025 → Q2 2026). | Fastest: Zagreb +19%; slowest: Athens +5%. <span style='color:#9A7B45;'>Estimates: Bucharest +15% (2024 → 2025).</span> | changed by All data | Only slightly. | Since 2010, apartments got 54% cheaper in gold in EU capitals, 47% outside. | NATO made almost no difference (49% vs 52%). |

## v1.1 section 2

| view | Cities with kg of gold | S2: cities with fewer kg | Kg of gold (base year), group median | Kg of gold (latest), group median | Answer: kilograms of gold | S2: conclusion | How to read: kilograms of gold |
|---|---|---|---|---|---|---|---|
| Official · All capitals | 6 | 6 | 3.05 | 1.57 | In all 6 capitals with a € level, 70 m² now cost fewer kilograms of gold than in their first year (median 3.1 → 1.6 kg). | Biggest drop: Ljubljana, 7.4 → 3.2 kg (−57%). Today 70 m² cost the least gold in Sarajevo (1.3 kg) and the most in Ljubljana (3.2 kg). | Left dot: kg of gold for 70 m² in the first year with a € level; right dot: latest quarter. A bar pointing left: cheaper in gold. Official data only: capitals without a € level are not shown. |
| All data · All capitals | 11 | 11 | 2.56 | 1.40 | In all 11 capitals with a € level, 70 m² now cost fewer kilograms of gold than in their first year (median 2.6 → 1.4 kg). | Biggest drop: Ljubljana, 7.4 → 3.2 kg (−57%). Today 70 m² cost the least gold in Sarajevo (1.3 kg) and the most in Ljubljana (3.2 kg). | Left dot: kg of gold for 70 m² in the first year with a € level; right dot: latest quarter. A bar pointing left: cheaper in gold. Hollow gold dots: All data (Low confidence), used only where no official level exists. Diamonds: a second source's latest level, for comparison only. |
| Official · EU | 3 | 3 | 3.97 | 1.97 | In all 3 capitals in “EU” with a € level, 70 m² now cost fewer kilograms of gold than in their first year (median 4.0 → 2.0 kg). | Biggest drop: Ljubljana, 7.4 → 3.2 kg (−57%). Today 70 m² cost the least gold in Sofia (1.4 kg) and the most in Ljubljana (3.2 kg). | Left dot: kg of gold for 70 m² in the first year with a € level; right dot: latest quarter. A bar pointing left: cheaper in gold. Official data only: capitals without a € level are not shown. |

## v1.1 joins

| join | Join growth before | Join growth after | Non-joiners growth before | Non-joiners growth after | Non-joiners compared |
|---|---|---|---|---|---|
| Croatia joins the EU (2013) | −4.6% | −1.5% | −2.3% | +0.3% | 3 |
| Montenegro joins NATO (2017) | +1.3% | −4.5% | +5.5% | +11.0% | 1 |
| North Macedonia joins NATO (2020) | +2.7% | +12.0% | +7.1% | +14.6% | 2 |
| Croatia joins the euro area (2023) | +13.0% | +8.9% | +12.0% | +6.1% | 3 |
| Bulgaria joins the euro area (2026) | - | - | - | - | - |

