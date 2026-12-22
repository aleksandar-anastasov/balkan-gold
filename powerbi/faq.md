# Questions & answers (FAQ): build guide (v1.1)

A hidden page with 19 questions in four groups, opened from Home's top link "Questions" and the footer's "Questions & answers". Every measure is in `dax/measures.dax` (folder "v1.1 FAQ"); paste `dax/measures.tmdl` once and all of them exist. Preview: `preview/faq.png` (as it opens) and `preview/faq_all_open.png` (every answer open), drawn by `preview/render_hidden.py` from the measures' own text.

## 1. Page

- **Name:** `FAQ` (the buttons point to this name), hidden.
- **Canvas:** Custom **1440 × 900**, vertical alignment Top, page view **Fit to page**, background #F5F1E8, as the other hidden pages.
- **No Data tier toggle:** every number in the answers is read in Official data for all capitals, whatever Home's toggle says, so nothing on the page depends on the tier.

| Visual | Type | Content | x | y | w | h |
|---|---|---|---|---|---|---|
| Back | Blank button | "← Back to the story", Page navigation → Home | 24 | 16 | 200 | 32 |
| Page header | HTML Content | `HTML page faq` | 56 | 64 | 1328 | 80 |
| Questions | HTML Content | `HTML page faq content`, **Allow opening URLs** on | 56 | 168 | 1328 | 700 |

HTML Content settings as everywhere else (`page-a.md` section 3): measure in Values, title, background, border and shadow off, padding 0. The Back button as on the other hidden pages (`home.md` section 12).

## 2. How it works

- **Accordion:** each question is a `<details>` with its `<summary>`, the pattern tested in Desktop: a `<style>` block (`[FAQ style]`), `summary::after` showing "+" and "−" when open, the browser's marker hidden. A click opens or closes a question, with no script. The first question is open when the page opens. Open answers close again whenever the visual redraws (leaving the page, a refresh).
- **Layout:** two columns. Left: THE IDEA (5) and THE NUMBERS (6). Right: TRUST AND SOURCES (5) and USING IT (3). Small gold eyebrow per group.
- **Scrolling:** as it opens (first answer open) everything fits, with no scrollbar. With several answers open the content can grow past 700 px (1243 px with all 19 open); then only the accordion scrolls, with a thin scrollbar (#D9CFBC). The outer block keeps the no-scroll rule (`[HTML reset]`, root `height:100vh;overflow:hidden`), so `build_tmdl.py`'s check still holds.
- **Answers:** answer first: sentence 1 answers, sentence 2 adds one detail. Plain words, changes in %, no index numbers.
- **Links:** "GitHub ↗" and "message 2DATAiL on LinkedIn ↗" (from `Footer: LinkedIn URL`) open from the HTML, which is why **Allow opening URLs** is on. Other pages can't be opened from HTML, so answers say "(see How we calculate)", "(see City profile)" or name the Sources and licences page.

## 3. The questions and their live numbers

Every number in an answer is a measure, never typed. Values of the data of 2026-12-20; the full list is table "v1.1 faq" in `smoke-test-v1.1.md`.

| Group | Question | Live numbers (measure: today's value) |
|---|---|---|
| The idea | Why measure apartments in gold? | `FAQ: gold 2010` €29,700, `FAQ: gold latest week` €109,400, `FAQ: gold as of` 18 Dec 2026, `FAQ: gold multiple` 3.7 |
| | Why 70 m²? | – |
| | Why these 11 capitals? | – |
| | Why since 2010? | – |
| | What does “price in gold” mean? | `FAQ: median in gold` −51% |
| The numbers | Why net pay, not gross? | – |
| | Why does gold make apartments look cheaper? | `FAQ: median period` Q2 2026, `FAQ: gold rise` +319%, `FAQ: median apartment rise` +106%, `FAQ: cheaper in gold` all 10 |
| | `FAQ: Bucharest question`: "Why is Bucharest down in euros?" (it becomes "Why has Bucharest risen so little in euros?" if the € index climbs back above 2010) | `FAQ: Bucharest in euros` −4%, `FAQ: Bucharest quarter` Q2 2026, `FAQ: Bucharest in gold` −77% |
| | Why is Ljubljana so expensive? | `FAQ: Ljubljana rank` the highest, `FAQ: Ljubljana € per m²` €5,633, `FAQ: Ljubljana quarter` Q2 2026, `FAQ: Ljubljana kg` 3.2, `FAQ: Ljubljana years` 19.6 |
| | Why do some capitals start later? | `FAQ: later base cities` Sarajevo 2015 and Pristina 2018 |
| | What is “the last 12 months” exactly? | `FAQ: 12-month window` Q2 2025 → Q2 2026 |
| Trust and sources | Official or All data: what is the difference? | `FAQ: estimate cities` Athens, Bucharest, Pristina, Skopje and Tirana |
| | What does “(estimate)” mean? | – |
| | Why do Skopje, Athens and Pristina have no official € price? | – |
| | How sure are these numbers? | `FAQ: confidence counts` 2 High, 6 Medium and 2 Low, `FAQ: rated capitals` 10 |
| | Where does the data come from? | `FAQ: official publishers` 14 (MPGI, cross-check only, is not shown or counted), `FAQ: all-data publishers` 5 |
| Using it | How often is it updated? | `FAQ: gold as of` 18 Dec 2026, `FAQ: latest price quarter` Q3 2026 |
| | Can I use these numbers or charts? | – |
| | I found a mistake or know a better source. What do I do? | – |

**Before launch, your call:** "Can I use these numbers or charts?" answers "Yes, for non-commercial use, with a credit to 2DATAiL and to the original sources." The repository has no LICENSE file yet, so that answer is the only statement of terms. Either add a licence that says the same (for example CC BY-NC 4.0 for the data and charts) or change the answer.

## 4. Check

- `qa/desktop_check.dax` has a row per FAQ number ("FAQ · …"); FAILED must read 0.
- In DAX query view, `measures.dax`'s "v1.1 faq" `EVALUATE` returns them in one row; paste it into `qa/dax_result.tsv` and run `python qa/check_headlines.py --dax qa/dax_result.tsv`.
- On the page: click a few questions open, then open them all: only the questions area scrolls, the header and the Back button stay put. Click "GitHub ↗" (opens in a new tab under Publish to web; in Desktop, Ctrl+click).
- `python qa/audit_text.py` audits the answers with the rest of the reader-facing text.
