# Market tier (asking prices): feasibility probe

Probe date: 24 December 2026. Roadmap step B1. Report only: no pipeline, data, model or report file was changed. Promising sources were added to the "Probe sources from GitHub" workflow, so GitHub's servers can test them.

**Result:** a weekly asking-price source that a script may read exists for at most 7 of the 11 capitals. For 4 of those 7, the terms restrict reuse, so they qualify only under the cited-figure rule of 21 December. **Sofia, Podgorica, Tirana and Pristina have no source a script may read.** Step B3 requires every capital to have at least one usable source, so the preliminary verdict is **no-go**. See the end of this page.

## How the probe was done

- **What we looked for:** the current asking price per m² of apartments in each capital, as a city figure (mean or median) that the source publishes itself.
- **Rules:**
  - Terms and robots.txt were read and quoted.
  - No login, paywall, CAPTCHA or bot-check bypass. A challenge page or a 403 means excluded, and we didn't retry with browser headers.
  - One request at a time, at least 2 seconds apart, with an honest User-Agent.
  - No individual listings were read or recorded.
- **Where it was tested:** every status below was tested from a PC. GitHub's servers can get a different answer, as NBRM's 403 shows. The probe workflow run will confirm.
- **How each source is rated:**

| Verdict | Meaning |
|---|---|
| **usable** | The terms don't forbid automated access or reuse, and the script reads the figure |
| **cited figure** | A script can read it, but the terms restrict reuse. Usable only under the owner's rule of 21 December: a single aggregate figure, cited, in the All-data or Market tier, non-commercial |
| **cross-check only** | Not to be published, for the reason given |
| **not usable** | The terms forbid automated access, there's a bot check, or no aggregate is published |

## Coverage per capital

| Capital | Best candidate | Measures | Latest (EUR/m²) | Sample | History | Verdict |
|---|---|---|---|---|---|---|
| Belgrade | GoHome.rs | Median asking price, flats, city | 3,306 (24 Dec 2026) | 13,892 priced listings | none (snapshot) | **usable** |
| Zagreb | GoHome.hr | Median asking price, flats, city | 4,250 (24 Dec 2026) | 7,447 priced listings | none | **usable** |
| Sarajevo | GoHome.ba | Median asking price, flats, city, in KM | 3,500 KM ≈ 1,790 (24 Dec 2026) | 1,140 priced listings | none | **usable** (no terms page at all) |
| Ljubljana | GoHome.si | Median asking price, flats, city | 3,902 (24 Dec 2026) | **130 priced listings** | none | **cross-check only** (sample too thin; far below the GURS transaction level) |
| Skopje | cenakvadrat.com | Mean asking price, flats for sale, city | 2,317 (23 Dec 2026) | not stated | daily from Dec 2021, with gaps | **cited figure** |
| Bucharest | Imobiliare.ro index | Average asking price, flats, city | 2,327 (Nov 2026) | not stated | monthly from Jul 2012 | **cited figure** |
| Athens | ERED / Ask Wire | Median asking price of a reference flat, Municipality of Athens | 2,625 (Sep 2026) | not stated | monthly from Jan 2025 | **cited figure** (republication forbidden) |
| Sofia | – | – | – | – | – | **none** |
| Podgorica | estitor.com (behind Cloudflare) | – | – | – | – | **none** |
| Tirana | Homezone.al (terms forbid automated reading) | Median asking price, flats, city | (2,000, Dec 2026, read once) | 15,643 listings | none | **none by script** (owner-read anchor only) |
| Pristina | – | – | – | – | – | **none** |

## Details per capital

### Belgrade

| Source | Measures | Latest, date | History | Sample | Format and URL | robots.txt | Terms | From PC | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| GoHome.rs (Pravi Klik d.o.o., Zagreb) | Market overview box on the city search page: median and mean asking price, flats for sale | median 3,306, mean 3,484 (24 Dec) | none | 13,967 listings, 13,892 priced, from 55 portals and agencies | HTML, `gohome.rs/nekretnine/beograd/stan` | `User-agent: *` / `Disallow: /NacionalNekretnineGradoviAbc.aspx` only | "Uslovi poslovanja" covers advertising contracts only. No clause on automated access or reuse (re-read 24 Dec) | 200 | **usable** |
| 4zida.rs | Average (older buildings) and quarterly median asking price | average 3,389; median Q4 2026 3,366 | quarterly from 2019 | not stated | JSON in HTML, `4zida.rs/prosecna-cena-kvadrata-nekretnine/prodaja-stanova/beograd` | allows the page | "Zabranjeno je njegovo preuzimanje bez dozvole… osim za lične potrebe posetilaca" (taking content without permission is forbidden, except for visitors' personal needs) | 200 | **not usable** by script; owner-read cited figure at most |
| Halo oglasi | Average asking price, twice-monthly | 3,691 (15 Dec) | from 2015 | not stated | JSON widget behind `/uporedne-cene-nekretnina` | allows, with `ai-train=no` | §1.13: personal use only; copying and publishing forbidden | 200 | **not usable** |
| nekretnine.rs | Articles only | – | – | – | – | – | – | 403, DataDome CAPTCHA | **not usable** |
| cityexpert.rs, mojkvadrat.rs | No aggregate page | – | – | – | – | – | – | 200 | **not usable** |

### Zagreb

| Source | Measures | Latest, date | History | Sample | Format and URL | robots.txt | Terms | From PC | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| GoHome.hr | Median and mean asking price, flats for sale | median 4,250, mean 4,518 (24 Dec) | none | 7,639 listings, 7,447 priced, from 136 portals and agencies | HTML, `gohome.hr/nekretnine/zagreb/stanovi` | `/nekretnine/` allowed (only `/oglas/`, `/trazi`, search and sort parameters disallowed) | "Uvjeti poslovanja" covers payments and privacy only | 200 | **usable** |
| Crozilla | – | – | – | – | – | – | – | 405, CAPTCHA | **not usable** |
| Njuškalo, Index oglasi | No standing price-statistics page | – | – | – | – | – | – | 200 | **not usable** |

### Ljubljana

| Source | Measures | Latest, date | History | Sample | Format and URL | robots.txt | Terms | From PC | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| GoHome.si | Median and mean asking price, flats | median 3,902, mean 3,969 (24 Dec) | none | **138 listings, 130 priced**, from 34 portals and agencies; nepremicnine.net is not covered | HTML, `gohome.si/nepremicnine/ljubljana/stanovanje` | `Disallow: /NacionalNekretnineGradoviAbc.aspx` only | "Dokumenti… se lahko reproducirajo le v nekomercialne namene, pri čemer morajo ohraniti vsa navedena opozorila o avtorskih pravicah" (documents may be reproduced for non-commercial purposes only, keeping the copyright notices) | 200 | **cross-check only**: thin sample, and well below the GURS transaction median (about 5,600, H1 2026) |
| nepremicnine.net | – | – | – | – | – | robots.txt itself blocked | – | 403, Cloudflare | **not usable** |
| Slonep | – | – | – | – | – | – | – | 403, Cloudflare | **not usable** |
| bolha.com | No aggregate | – | – | – | – | – | – | 200 | **not usable** |

### Sarajevo

| Source | Measures | Latest, date | History | Sample | Format and URL | robots.txt | Terms | From PC | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| GoHome.ba | Median and mean asking price, flats, in KM | median 3,500 KM ≈ 1,790 €, mean 3,963 KM (24 Dec) | none | 1,974 listings, 1,140 priced, from 21 portals and agencies | HTML, `gohome.ba/nekretnine/sarajevo/stan` | `Disallow: /NacionalNekretnineGradoviAbc.aspx` only | No terms page (`/uslovi-poslovanja` gives 404) | 200 | **usable** (converted at the fixed 1.95583 KM per €) |
| olx.ba | – | – | – | – | – | – | – | 403, Cloudflare | **not usable** |
| realitica | – | – | – | – | – | – | – | 403, CloudFront | **not usable** |
| nekretnine.ba | No aggregate | – | – | – | – | – | – | 200 | **not usable** |

### Podgorica

| Source | Measures | Latest, date | History | Sample | Format and URL | robots.txt | Terms | From PC | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| estitor.com market stats | Asking price per city (search snippets show about 2,707, Q1 2026) | – | – | – | `estitor.com/me-en/market-stats/podgorica/` | robots.txt itself blocked | – | 403, Cloudflare | **not usable** by script |
| realitica | – | – | – | – | – | – | – | 403, CloudFront | **not usable** |
| nekretnina.me | No aggregate | – | – | – | – | – | – | 200 | **not usable** |
| gohome.me | Parked domain, not part of GoHome | – | – | – | – | – | – | – | **not usable** |

### Skopje

| Source | Measures | Latest, date | History | Sample | Format and URL | robots.txt | Terms | From PC | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| cenakvadrat.com | Mean asking price, flats for sale, city (headline = mean of up to the last 50 daily averages); also 9 neighbourhoods | 2,317.06 (23 Dec) | daily from 9 Dec 2021, with gaps (2022: 14 days, 2025: 281); yearly means 1,354 (2022) → 2,187 (2026) | not stated; where its listings come from is not stated | JSON API, `cenakvadrat.com/api/market/v1/cities/skopje` and `…/history`. Its `/market-data` page says the endpoints exist "so people, search engines and AI agents can find the average asking price" | `User-agent: *` / `Allow: /` | Terms (in force 14 Dec 2026): "You may not copy, distribute, or exploit any part of the service without our express written consent." No clause on automated access | 200, JSON | **cited figure**. Also a new site with an unknown operator. Its Q3 2024 values (about 1,600) are near NBRM's 1,680 asking figure |
| pazar3.mk | Listings only | – | – | – | – | "Collecting content for any other purpose, including building datasets, price or listing aggregation … is prohibited." | – | 200 | **not usable** |
| reklama5.mk | Listings only | – | – | – | – | no `*` group | – | 200 | **not usable** |
| kvadrat.house | Repackages the cadastre's transaction prices (excluded: "all rights reserved") | – | – | – | – | – | – | 200 | **not usable** (not asking; source excluded) |
| NBRM average asking price (1,680, Q3 2024) | Cited by Republika; the original document was not found in NBRM's quarterly reports | – | – | – | – | – | – | 403 from GitHub | **not usable** (not recurring; stays the All-data anchor) |

### Bucharest

| Source | Measures | Latest, date | History | Sample | Format and URL | robots.txt | Terms | From PC | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| Imobiliare.ro index | "Prețul mediu solicitat" (average asking price) per m² of usable area, flats, city; also new and existing. The JSON key is named median, so mean or median is unclear | 2,327 (Nov 2026; new 2,612, existing 2,288) | **monthly from Jul 2012** (173 months, in the page) | not stated | JSON in HTML, `imobiliare.ro/indicele-imobiliare-ro/bucuresti` | disallows search filters, `/api/` and widgets, nothing about the index pages | §21: use of the platform's listing data by third parties "nu sunt permise" (is not allowed). The only ban on bots and scraping (§15.6 g) covers its AI assistant | 200 | **cited figure** (§21 is worded for listing data; `docs/all_data_sources.md` excluded it on §21) |
| Storia.ro | `/ro/preturi` is the advertising price list, not a statistic | – | – | – | – | allows `/` | – | 200 | **not usable** |
| analizeimobiliare.ro | Market analyses | – | – | – | – | `Allow: /` | – | 522 (origin down) | **not usable** for now |

### Athens

| Source | Measures | Latest, date | History | Sample | Format and URL | robots.txt | Terms | From PC | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| ERED / Ask Wire | Median asking price of a reference flat (80 m², 35 years old, 2nd floor), from more than 350,000 de-duplicated listings; rows for the Municipality of Athens and four sectors | 2,625 (Sep 2026) | monthly from Jan 2025 (22 months on the page) | monthly count of recorded transactions shown (167, Sep 2026) | Static HTML table, `ered.gr/el/property-market/` | allows all | §12: "Απαγορεύεται η μη εξουσιοδοτημένη αντιγραφή, αναπαραγωγή… αναδημοσίευση" (unauthorised copying, reproduction or republication is forbidden). No clause on automated access | 200 | **cited figure** / cross-check |
| Spitogatos SPI | Asking price by area, quarterly | – | – | – | `spitogatos.gr/en/spi` | allows | – | 405, hCaptcha | **not usable** |
| xe.gr | – | – | – | – | – | blocked | – | 405, AWS WAF | **not usable** |
| Global Property Guide (quotes Spitogatos) | Athens Center 2,500, Q1 2026 | – | – | – | – | allows | "Reproducing, distributing, scraping, or reselling our content is strictly prohibited" | 200 | **not usable** by script (stays the owner-read anchor, as now) |

### Sofia

| Source | Measures | Latest, date | History | Format and URL | Terms | From PC | Verdict |
|---|---|---|---|---|---|---|---|
| imot.bg "Средни цени" | Asking price by district, weekly; no Sofia-wide figure | week of 17 Dec 2026 | weekly, years back | HTML, `imot.bg/sredni-ceni` | "…само за лична употреба… не могат да се ползват за търговска и/или служебна дейност или да бъдат предоставяни на трети лица" (personal use only, not to be passed to third parties) | 200 | **not usable** |
| imoti.net | – | – | – | – | – | 403 | **not usable** |
| homes.bg | Stats behind an undocumented session API | – | – | JS app | – | 200, empty shell | **not usable** |
| ocenime.bg | A Sofia average is reported in the press; nothing in the HTML | – | – | JS app | – | 200, empty shell | **not usable** |
| address.bg, Yavlena, Bulgarian Properties | Articles and agency sales prices, no stable aggregate | – | – | – | – | 200 | **not usable** |

### Tirana

| Source | Measures | Latest, date | History | Sample | Format and URL | robots.txt | Terms | From PC | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| Homezone.al "Çmimet për m²" | Median asking price, flats for sale, city, with interquartile range and about 60 zones | 2,000 (IQR 1,579–2,517), updated 24 Dec 2026 | current month only | 15,643 listings | HTML, `homezone.al/report/sale-prices` | allows | §10: no copying, no "scraping" by automated means, no reuse in another product without written permission. Adjacent pages answer with a JavaScript challenge | 200 (page), 403 (terms, stats) | **not usable** by script. The best candidate for an owner-read anchor |
| Key Data (keydata.al) | Average asking price by zone; values not in the HTML (looks like a subscription product) | press only | from 2021 (press) | – | – | – | – | 200 | **not usable** |
| duashpi.al | One-off analysis | – | – | – | – | – | §8.1.1: "Ndalohet rreptësisht çdo formë e scraping…" (any form of scraping is strictly prohibited) | 200 | **not usable** |
| merrjep.al | Listings | – | – | – | – | "price or listing aggregation … is prohibited" | – | 200 | **not usable** |
| njoftime.com, Century21 Albania | No aggregate | – | – | – | – | – | – | 200 | **not usable** |

### Pristina

| Source | Measures | Latest, date | Format and URL | Terms or robots | From PC | Verdict |
|---|---|---|---|---|---|---|
| Reporteri.net (the current All-data anchor) | Mean 1,367, median 1,250, asking, city | Nov 2024, one-off | article | – | 200 | one-off anchor only |
| nekretnine.rs Kosovo price pages | Asking price by municipality | – | `nekretnine.rs/en/cene-nekretnina/kosovo-i-metohija/` | – | 403, DataDome CAPTCHA | **not usable** |
| merrjep.com | Listings | – | – | "price or listing aggregation … is prohibited" | 200 | **not usable** |
| Telegrafi, Kosovo 2.0, Koha, kosovo-online | Ad-hoc ranges | – | – | – | – | **not usable** |

## Numbeo

**Not suitable, either as a published source or as an unpublished cross-check.**

- **Terms:** they forbid automated reading (re-read on 24 Dec): "Automated data collection methods (such as scraping or crawling) are strictly prohibited unless you have obtained prior written permission from Numbeo."
- **API:** paid, from 260 USD a month. Even the paid licence "does not permit the republication or dissemination of Numbeo data through other APIs or public-facing data feeds". Our processed CSVs are a public data feed.
- **History:** the city history pages are behind a subscription (Advantage or Premier, 250 USD a month). There are no free yearly history pages for prices per m².
- **robots.txt:** it does not block the property pages, but the terms rule out a script anyway.
- **Sample sizes:** the property pages give one count for the whole page (rents, prices, salaries, mortgage rate), not for the price per m². Over 12–18 months, the small capitals rest on 18 contributors (Pristina), 22 (Skopje, Sarajevo), 24 (Podgorica) and 27 (Tirana).
- **Basis:** contributors' own estimates, not listings or transactions. There are only "city centre" and "outside of centre" figures, with no city average.
- **Consistency:** the outside-to-centre ratio swings from 54% (Tirana) to 84% (Athens). Some centre values sit well above other sources: Tirana's centre (3,360) is close to Athens's (3,613), and Belgrade's centre (4,779) is far above its listing medians (about 3,300).
- **Values read once on 24 Dec, for reference only** (source: [Numbeo.com](https://www.numbeo.com/property-investment/)):

| City | Centre | Outside centre | City | Centre | Outside centre |
|---|---|---|---|---|---|
| Skopje | 2,435 | 1,629 | Athens | 3,613 | 3,031 |
| Belgrade | 4,779 | 2,922 | Tirana | 3,360 | 1,802 |
| Sofia | 3,901 | 2,761 | Sarajevo | 2,880 | 2,233 |
| Zagreb | 4,808 | 3,377 | Podgorica | 2,871 | 2,315 |
| Ljubljana | 6,174 | 4,472 | Pristina | 2,226 | 1,314 |
| Bucharest | 3,258 | 2,024 | | | |

- **Only remaining route:** your call. A hand-read figure per city in `anchors.csv`, citing the "personal blogs, websites… link back" clause. That would be a one-off level, not a weekly line, and the basis problems above remain.

## The regional "average asking price online" comparison

The figures (Ljubljana 5,220, Zagreb 3,850, Belgrade 2,810, Podgorica 2,400, Skopje 1,810, Tirana 1,770, Pristina 1,330 €/m²) come from **Adriatic Advisors**, a real-estate consultancy. They were published by Alfa Press and Scan TV on 30 July 2025 as "average advertised prices online", one-bedroom apartments, 2025. Sofia, Bucharest, Athens and Sarajevo are not covered.

We found no original report, no method, no sample size and no sign that it repeats. The one-bedroom median-asking framing matches Global Property Guide's tables, but that link is not verified, and GPG's terms forbid scraping. **Not usable**, except as a single secondary cited figure.

It should not be confused with the 2022 Al Jazeera Balkans comparison (Ljubljana 4,277, Belgrade 3,099, Pristina 1,365), which used Numbeo city-centre figures.

## Added to the GitHub probe

`scripts/probe_sources.py` has eight new entries with measure "market". The script and its 1-second pause are unchanged:

| Probe id | URL | What the regex confirms |
|---|---|---|
| `gohome_belgrade` | `gohome.rs/nekretnine/beograd/stan` | median €/m² in the market overview box |
| `gohome_zagreb` | `gohome.hr/nekretnine/zagreb/stanovi` | same |
| `gohome_ljubljana` | `gohome.si/nepremicnine/ljubljana/stanovanje` | same |
| `gohome_sarajevo` | `gohome.ba/nekretnine/sarajevo/stan` | median in KM/m² |
| `cenakvadrat_skopje` | `cenakvadrat.com/api/market/v1/cities/skopje` | `avgPricePerSqm` in the JSON |
| `cenakvadrat_skopje_hist` | `…/skopje/history` | daily history; first and last month are read |
| `imobiliare_bucharest` | `imobiliare.ro/indicele-imobiliare-ro/bucuresti` | the "Prețul mediu solicitat … București" sentence |
| `ered_athens` | `ered.gr/el/property-market/` | the Municipality of Athens row |

All eight answered 200 with the figure present from a PC on 24 Dec.

**From GitHub's servers** (run for commit `6dfacaf`, 24 Dec): six of eight answered 200 with the figure present: `gohome_zagreb`, `gohome_sarajevo`, both `cenakvadrat_skopje` entries (history 2021-12 to 2026-12), `imobiliare_bucharest` and `ered_athens`. `gohome_belgrade` and `gohome_ljubljana` answered **HTTP 429 (too many requests)**, from the first request to each site, so GoHome.rs and GoHome.si limit GitHub's shared addresses. A second run (Actions → Probe sources from GitHub → Run workflow) will show whether the 429 is persistent. Until then, Belgrade counts as usable from a PC only.

The probe workflow runs on its own after every push that changes the probe script, and on demand. Sources whose terms forbid automated reading are left out on purpose: Numbeo, Homezone, 4zida, Halo oglasi and Global Property Guide. Sources behind a bot check are left out too: estitor, nepremicnine.net, olx.ba, realitica, Spitogatos, xe.gr and nekretnine.rs.

## Preliminary go/no-go for step B3

**No-go for a Market tier covering all 11 capitals.**

| Group | Capitals |
|---|---|
| Usable by script, no restricting terms | Zagreb, Sarajevo; Belgrade from a PC only (HTTP 429 from GitHub) |
| Usable only under the cited-figure rule | Skopje, Bucharest, Athens |
| Cross-check only (thin sample) | Ljubljana |
| No source a script may read | Sofia, Podgorica, Tirana, Pristina |

**Even the usable sources differ in basis:**
- GoHome gives a median of active listings.
- cenakvadrat gives a mean of daily averages.
- Imobiliare gives an average, possibly a median.
- ERED gives a median for a reference flat.

**History:** GoHome has none, so a weekly series would start on the day we begin fetching. Only Imobiliare (from 2012) and cenakvadrat (from 2021) carry history.

**Options, for the owner to choose:**

1. **Stop at B1** (recommended for the launch). Keep the current All-data levels. Re-probe after launch, since portals add statistics pages often (cenakvadrat started in 2021, Homezone's report is new).
2. **Partial Market tier** for the capitals that have a source, with "no market source" shown for the rest. The tier would then not cover every capital, which B3 rules out as written.
3. **Owner-read anchors for the gaps.** Homezone for Tirana and estitor for Podgorica, read in a browser. This is not weekly, so it would be a level and not a Market line. Sofia and Pristina would still have nothing recurring.

**Before any go:** re-run the GitHub probe to see whether GoHome's 429 for Belgrade persists, and read the terms of any source we would publish once more on the day we adopt it.
