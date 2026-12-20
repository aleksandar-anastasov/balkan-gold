# Version 1.1 smoke test: expected values

Expected results of the seven v1.1 `EVALUATE`s at the end of `dax/measures.dax`, for data of 2026-12-20. They are recomputed from `data/processed` with pandas, independently of the DAX (`qa/check_headlines.py`), and checked on every run of that script. Regenerate this file after a data change with `python qa/check_headlines.py --print-v11` (keep this introduction).

**How to check in Desktop.** Paste `dax/measures.dax` into DAX query view and run it. For each v1.1 result, either compare it by eye with the table below, or copy the results with their header rows into `qa/dax_result.tsv`, one after another (a blank line between them is optional), and run `python qa/check_headlines.py --dax qa/dax_result.tsv`. Each result is detected and compared on its own at full precision (the `Data tier`, `Group`, `Join` or `Hero headline` column says which table it is; Home sentences are compared character by character); a result that can't be compared is named and makes the run exit 2.

**Reading the tables.**
- `-` = blank in DAX: no value, never a guess. Skopje, Athens and Pristina have no Official € level (index only); Bucharest is under review and Tirana has no Official price source. With All data, Athens (Deloitte 2025 level carried by the Bank of Greece index), Bucharest and Tirana (Deloitte points, 2022–2025 and 2024–2025) gain € values; their index measures stay blank or Official.
- Percentages: the change rounded to a whole percent (joins: one decimal). 12-month changes compare each city's latest index quarter with the same quarter a year earlier; for Bucharest and Tirana with All data, the last two annual points (2024 to 2025).
- Group medians: each city on its own base year. Groups follow membership today (`city_groups.csv`). The gap is the group's median minus its opposite's (non-EU for EU, ...), in index points.
- Home (page 0): the hero and the three cards per group. "Then" medians take each city's first year with data (named in the sentence when not 2010); counts are the cities behind each median.
- Joins: average yearly growth of the apartment € index, from up to 3 years before the join year to the join year, and from the join year to up to 3 complete years after; non-joiners = capitals outside the group today with data in all three years. Bulgaria's euro entry (2026) is too recent: no complete year after it.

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
| All capitals | 49.7 | 91.8 | 1.57 | 14.1 | +10% | 9 | 3 | - | - |
| EU | 46.3 | 101.8 | 1.97 | 13.4 | +10% | 4 | 2 | -6.8 | 10.2 |
| non-EU | 53.1 | 91.7 | 1.49 | 14.9 | +10% | 5 | 1 | 6.8 | -10.2 |
| NATO | 51.4 | 95.9 | 1.73 | 12.9 | +12% | 6 | 2 | 3.0 | 12.7 |
| non-NATO | 48.3 | 83.2 | 1.48 | 16.0 | +6% | 3 | 1 | -3.0 | -12.7 |
| uses the euro | 46.3 | 95.9 | 1.73 | 12.9 | +13% | 6 | 2 | -6.8 | 4.2 |
| non-euro | 53.1 | 91.7 | 1.48 | 16.0 | +6% | 3 | 1 | 6.8 | -4.2 |

## v1.1 home, Official

| group | Kg of gold (base year), group median | Kg of gold (latest), group median | Years of average salary (base year), group median | Years of average salary (latest), group median | 12-month change in €, group median | 12-month change in gold, group median | Cities with price in gold | Cities with kg of gold | Cities with years of salary | Cities with 12-month change | Cities on annual points | Hero headline | Hero subline | Card gold sentence | Card salaries sentence | Card 12 months sentence |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| All capitals | 3.05 | 1.57 | 15.5 | 14.1 | +10% | −16% | 9 | 6 | 6 | 9 | 0 | Gold beat the apartment in all 9 capitals with a price index. | Priced in gold, the median apartment now costs 50% less gold than in its base year (2010 for most), because gold rose faster. 9 of 11 capitals have a price index. | Median for 70 m²: 3.1 kg of gold then, 1.6 kg now. Then = each city’s first year with data (2010; Sarajevo 2015). | Median for 70 m²: 15.5 years of average net pay then, 14.1 years now. Then = each city’s first year with data (2010; Podgorica 2012, Sarajevo 2016). | Median over each capital’s latest 12 months: +10% in euros, −16% in gold: gold rose faster than apartment prices. |
| EU | 3.97 | 1.97 | 17.5 | 13.4 | +10% | −18% | 4 | 3 | 3 | 4 | 0 | Gold beat the apartment in all 4 EU capitals with a price index. | Priced in gold, the median apartment now costs 54% less gold than in its base year (2010 for most), because gold rose faster. 4 of 5 EU capitals have a price index: few cities, so read it as a pattern, not a rule. | Median for 70 m²: 4.0 kg of gold then, 2.0 kg now. Then = each city’s first year with data (2010). | Median for 70 m²: 17.5 years of average net pay then, 13.4 years now. Then = each city’s first year with data (2010). | Median over each capital’s latest 12 months: +10% in euros, −18% in gold: gold rose faster than apartment prices. |
| non-EU | 2.68 | 1.49 | 13.4 | 14.9 | +10% | −12% | 5 | 3 | 3 | 5 | 0 | Gold beat the apartment in all 5 non-EU capitals with a price index. | Priced in gold, the median apartment now costs 47% less gold than in its base year (2010 for most), because gold rose faster. 5 of 6 non-EU capitals have a price index. | Median for 70 m²: 2.7 kg of gold then, 1.5 kg now. Then = each city’s first year with data (2010; Sarajevo 2015). | Median for 70 m²: 13.4 years of average net pay then, 14.9 years now. Then = each city’s first year with data (2010; Podgorica 2012, Sarajevo 2016). | Median over each capital’s latest 12 months: +10% in euros, −12% in gold: gold rose faster than apartment prices. |
| NATO | 3.33 | 1.73 | 15.5 | 12.9 | +12% | −14% | 6 | 4 | 4 | 6 | 0 | Gold beat the apartment in all 6 NATO capitals with a price index. | Priced in gold, the median apartment now costs 49% less gold than in its base year (2010 for most), because gold rose faster. 6 of 8 NATO capitals have a price index. | Median for 70 m²: 3.3 kg of gold then, 1.7 kg now. Then = each city’s first year with data (2010). | Median for 70 m²: 15.5 years of average net pay then, 12.9 years now. Then = each city’s first year with data (2010; Podgorica 2012). | Median over each capital’s latest 12 months: +12% in euros, −14% in gold: gold rose faster than apartment prices. |
| non-NATO | 2.63 | 1.48 | 19.4 | 16.0 | +6% | −17% | 3 | 2 | 2 | 3 | 0 | Gold beat the apartment in all 3 non-NATO capitals with a price index. | Priced in gold, the median apartment now costs 52% less gold than in its base year (2010 for most), because gold rose faster. 3 of 3 non-NATO capitals have a price index: few cities, so read it as a pattern, not a rule. | Median for 70 m²: 2.6 kg of gold then, 1.5 kg now. Then = each city’s first year with data (2010; Sarajevo 2015). | Median for 70 m²: 19.4 years of average net pay then, 16.0 years now. Then = each city’s first year with data (2010; Sarajevo 2016). | Median over each capital’s latest 12 months: +6% in euros, −17% in gold: gold rose faster than apartment prices. |
| uses the euro | 3.33 | 1.73 | 15.5 | 12.9 | +13% | −13% | 6 | 4 | 4 | 6 | 0 | Gold beat the apartment in all 6 euro-using capitals with a price index. | Priced in gold, the median apartment now costs 54% less gold than in its base year (2010 for most), because gold rose faster. 6 of 6 euro-using capitals have a price index. | Median for 70 m²: 3.3 kg of gold then, 1.7 kg now. Then = each city’s first year with data (2010). | Median for 70 m²: 15.5 years of average net pay then, 12.9 years now. Then = each city’s first year with data (2010; Podgorica 2012). | Median over each capital’s latest 12 months: +13% in euros, −13% in gold: gold rose faster than apartment prices. |
| non-euro | 2.63 | 1.48 | 19.4 | 16.0 | +6% | −17% | 3 | 2 | 2 | 3 | 0 | Gold beat the apartment in all 3 non-euro capitals with a price index. | Priced in gold, the median apartment now costs 47% less gold than in its base year (2010 for most), because gold rose faster. 3 of 5 non-euro capitals have a price index: few cities, so read it as a pattern, not a rule. | Median for 70 m²: 2.6 kg of gold then, 1.5 kg now. Then = each city’s first year with data (2010; Sarajevo 2015). | Median for 70 m²: 19.4 years of average net pay then, 16.0 years now. Then = each city’s first year with data (2010; Sarajevo 2016). | Median over each capital’s latest 12 months: +6% in euros, −17% in gold: gold rose faster than apartment prices. |

## v1.1 cities, All data

| city | Level base year | Kg of gold per 70 m² (base year) | Kg of gold per 70 m² (latest) | Years of average net salary per 70 m² (base year) | Years of average net salary per 70 m² (latest) | Years of minimum net salary per 70 m² (base year) | Years of minimum net salary per 70 m² (latest) | 12-month change in € | 12-month change in gold | 12-month change in salaries | € level tier |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Skopje | - | - | - | - | - | - | - | +10% | −12% | +5% | - |
| Belgrade | 2010 | 3.43 | 1.66 | 25.6 | 17.1 | 45.4 | 31.3 | +6% | −21% | −2% | Official |
| Sofia | 2010 | 1.89 | 1.40 | 17.5 | 11.1 | 48.1 | 31.3 | +13% | −16% | 0% | Official |
| Zagreb | 2010 | 3.97 | 1.97 | 13.4 | 13.4 | 32.8 | 25.7 | +19% | −11% | +13% | Official |
| Ljubljana | 2010 | 7.36 | 3.16 | 18.9 | 19.6 | 35.5 | 32.9 | +6% | −21% | +1% | Official |
| Bucharest | 2022 | 2.16 | 1.24 | 13.0 | 10.2 | - | - | +15% | −16% | +6% | All data |
| Athens | 2010 | 8.43 | 2.55 | 13.5 | 14.5 | - | - | +5% | −22% | −1% | All data |
| Tirana | 2024 | 1.97 | 1.28 | 18.7 | 17.7 | 33.5 | 33.8 | +5% | −24% | −6% | All data |
| Sarajevo | 2015 | 1.83 | 1.30 | 13.1 | 14.9 | - | - | +4% | −17% | −2% | Official |
| Podgorica | 2010 | 2.68 | 1.49 | 13.4 | 12.3 | - | - | +18% | −6% | −4% | Official |
| Pristina | - | - | - | - | - | - | - | +12% | −10% | −9% | - |

## v1.1 groups, All data

| group | Price in gold (latest), group median | Price in salaries (latest), group median | Kg of gold (latest), group median | Years of average salary (latest), group median | 12-month change in €, group median | Cities cheaper in gold | Cities where apartments beat wages | Group gap in gold | Group gap in salaries |
|---|---|---|---|---|---|---|---|---|---|
| All capitals | 49.7 | 91.8 | 1.49 | 14.5 | +10% | 9 | 3 | - | - |
| EU | 46.3 | 101.8 | 1.97 | 13.4 | +13% | 4 | 2 | -6.8 | 10.2 |
| non-EU | 53.1 | 91.7 | 1.39 | 16.0 | +8% | 5 | 1 | 6.8 | -10.2 |
| NATO | 51.4 | 95.9 | 1.49 | 13.4 | +12% | 6 | 2 | 3.0 | 12.7 |
| non-NATO | 48.3 | 83.2 | 1.48 | 16.0 | +6% | 3 | 1 | -3.0 | -12.7 |
| uses the euro | 46.3 | 95.9 | 1.97 | 13.4 | +13% | 6 | 2 | -6.8 | 4.2 |
| non-euro | 53.1 | 91.7 | 1.29 | 16.0 | +6% | 3 | 1 | 6.8 | -4.2 |

## v1.1 home, All data

| group | Kg of gold (base year), group median | Kg of gold (latest), group median | Years of average salary (base year), group median | Years of average salary (latest), group median | 12-month change in €, group median | 12-month change in gold, group median | Cities with price in gold | Cities with kg of gold | Cities with years of salary | Cities with 12-month change | Cities on annual points | Hero headline | Hero subline | Card gold sentence | Card salaries sentence | Card 12 months sentence |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| All capitals | 2.68 | 1.49 | 13.5 | 14.5 | +10% | −16% | 9 | 9 | 9 | 11 | 2 | Gold beat the apartment in all 9 capitals with a price index. | Priced in gold, the median apartment now costs 50% less gold than in its base year (2010 for most), because gold rose faster. 9 of 11 capitals have a price index. | Median for 70 m²: 2.7 kg of gold then, 1.5 kg now. Then = each city’s first year with data (2010; Sarajevo 2015, Bucharest 2022, Tirana 2024). | Median for 70 m²: 13.5 years of average net pay then, 14.5 years now. Then = each city’s first year with data (2010; Podgorica 2012, Sarajevo 2016, Bucharest 2022, Tirana 2024). | Median over each capital’s latest 12 months: +10% in euros, −16% in gold: gold rose faster than apartment prices. 2 All-data cities use annual points. |
| EU | 3.97 | 1.97 | 13.5 | 13.4 | +13% | −16% | 4 | 5 | 5 | 5 | 1 | Gold beat the apartment in all 4 EU capitals with a price index. | Priced in gold, the median apartment now costs 54% less gold than in its base year (2010 for most), because gold rose faster. 4 of 5 EU capitals have a price index: few cities, so read it as a pattern, not a rule. | Median for 70 m²: 4.0 kg of gold then, 2.0 kg now. Then = each city’s first year with data (2010; Bucharest 2022). | Median for 70 m²: 13.5 years of average net pay then, 13.4 years now. Then = each city’s first year with data (2010; Bucharest 2022). | Median over each capital’s latest 12 months: +13% in euros, −16% in gold: gold rose faster than apartment prices. 1 All-data city uses annual points. |
| non-EU | 2.33 | 1.39 | 16.1 | 16.0 | +8% | −14% | 5 | 4 | 4 | 6 | 1 | Gold beat the apartment in all 5 non-EU capitals with a price index. | Priced in gold, the median apartment now costs 47% less gold than in its base year (2010 for most), because gold rose faster. 5 of 6 non-EU capitals have a price index. | Median for 70 m²: 2.3 kg of gold then, 1.4 kg now. Then = each city’s first year with data (2010; Sarajevo 2015, Tirana 2024). | Median for 70 m²: 16.1 years of average net pay then, 16.0 years now. Then = each city’s first year with data (2010; Podgorica 2012, Sarajevo 2016, Tirana 2024). | Median over each capital’s latest 12 months: +8% in euros, −14% in gold: gold rose faster than apartment prices. 1 All-data city uses annual points. |
| NATO | 2.68 | 1.49 | 13.5 | 13.4 | +12% | −16% | 6 | 7 | 7 | 8 | 2 | Gold beat the apartment in all 6 NATO capitals with a price index. | Priced in gold, the median apartment now costs 49% less gold than in its base year (2010 for most), because gold rose faster. 6 of 8 NATO capitals have a price index. | Median for 70 m²: 2.7 kg of gold then, 1.5 kg now. Then = each city’s first year with data (2010; Bucharest 2022, Tirana 2024). | Median for 70 m²: 13.5 years of average net pay then, 13.4 years now. Then = each city’s first year with data (2010; Podgorica 2012, Bucharest 2022, Tirana 2024). | Median over each capital’s latest 12 months: +12% in euros, −16% in gold: gold rose faster than apartment prices. 2 All-data cities use annual points. |
| non-NATO | 2.63 | 1.48 | 19.4 | 16.0 | +6% | −17% | 3 | 2 | 2 | 3 | 0 | Gold beat the apartment in all 3 non-NATO capitals with a price index. | Priced in gold, the median apartment now costs 52% less gold than in its base year (2010 for most), because gold rose faster. 3 of 3 non-NATO capitals have a price index: few cities, so read it as a pattern, not a rule. | Median for 70 m²: 2.6 kg of gold then, 1.5 kg now. Then = each city’s first year with data (2010; Sarajevo 2015). | Median for 70 m²: 19.4 years of average net pay then, 16.0 years now. Then = each city’s first year with data (2010; Sarajevo 2016). | Median over each capital’s latest 12 months: +6% in euros, −17% in gold: gold rose faster than apartment prices. |
| uses the euro | 3.97 | 1.97 | 13.5 | 13.4 | +13% | −13% | 6 | 5 | 5 | 6 | 0 | Gold beat the apartment in all 6 euro-using capitals with a price index. | Priced in gold, the median apartment now costs 54% less gold than in its base year (2010 for most), because gold rose faster. 6 of 6 euro-using capitals have a price index. | Median for 70 m²: 4.0 kg of gold then, 2.0 kg now. Then = each city’s first year with data (2010). | Median for 70 m²: 13.5 years of average net pay then, 13.4 years now. Then = each city’s first year with data (2010; Podgorica 2012). | Median over each capital’s latest 12 months: +13% in euros, −13% in gold: gold rose faster than apartment prices. |
| non-euro | 2.06 | 1.29 | 15.9 | 16.0 | +6% | −17% | 3 | 4 | 4 | 5 | 2 | Gold beat the apartment in all 3 non-euro capitals with a price index. | Priced in gold, the median apartment now costs 47% less gold than in its base year (2010 for most), because gold rose faster. 3 of 5 non-euro capitals have a price index: few cities, so read it as a pattern, not a rule. | Median for 70 m²: 2.1 kg of gold then, 1.3 kg now. Then = each city’s first year with data (2010; Sarajevo 2015, Bucharest 2022, Tirana 2024). | Median for 70 m²: 15.9 years of average net pay then, 16.0 years now. Then = each city’s first year with data (2010; Sarajevo 2016, Bucharest 2022, Tirana 2024). | Median over each capital’s latest 12 months: +6% in euros, −17% in gold: gold rose faster than apartment prices. 2 All-data cities use annual points. |

## v1.1 joins

| join | Join growth before | Join growth after | Non-joiners growth before | Non-joiners growth after | Non-joiners compared |
|---|---|---|---|---|---|
| Croatia joins the EU (2013) | −4.6% | −1.5% | −2.3% | +0.3% | 3 |
| Montenegro joins NATO (2017) | +1.3% | −4.5% | +5.5% | +11.0% | 1 |
| North Macedonia joins NATO (2020) | +2.7% | +12.0% | +7.1% | +14.6% | 2 |
| Croatia joins the euro area (2023) | +13.0% | +8.9% | +12.0% | +6.1% | 3 |
| Bulgaria joins the euro area (2026) | - | - | - | - | - |

