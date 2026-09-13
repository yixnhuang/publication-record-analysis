# Where robotics research is published, and how well the record of it holds together

Seven robotics journals, 2016 to 2025, from the OpenAlex API. 15,858 indexed
records in that window, of which 14,983 are research articles. Every number
below has a file behind it in `tables/`, and every figure has the script that
drew it.

The fetch also holds 1,985 records already dated 2026. They are excluded
everywhere: a year still being filled cannot be compared with a year that is
finished, and including it would put a false decline on the right edge of every
figure.

Measured 2026-09-12.

## What was measured, and what was not

Seven journals: RA-L, T-RO and its pre-2004 predecessor T-RA, IJRR, Science
Robotics, JFR and Autonomous Robots. `venues.json` gives the OpenAlex source id,
the ISSN, and the reason each one is in the set.

The conferences are absent, and that is a finding rather than an omission. The
README section "Why no conferences" has the measurements: ICRA and IROS are
split across one source record per year, CoRL returns 143 works and RSS returns
29 plus a duplicate record differing only in capitalisation. A venue that has no
single identity in the data cannot be counted, and pretending otherwise would
have put a number on the page that nothing supports.

This is volume, not quality. Nothing here says a venue is good.

## The record contains things that are not papers

This has to come first, because it changes every count that follows.

Tables of contents, issue information, calls for papers and society notices are
indexed as works. In this data they are between 1% and 17% of a venue's records:

| Venue | Indexed records | Research articles | Not a paper |
|---|---|---|---|
| JFR | 1,243 | 1,034 | **16.8%** |
| T-RO | 2,188 | 1,904 | **13.0%** |
| Autonomous Robots | 696 | 666 | 4.3% |
| IJRR | 862 | 829 | 3.8% |
| RA-L | 9,985 | 9,678 | 3.1% |
| Science Robotics | 883 | 872 | 1.3% |

`tables/front-matter.csv`

OpenAlex has a `type` field meant to separate these, and on its own it is not
enough. Take an independent detector that never consults `type`: titles that
repeat five or more times inside a single venue, a threshold no real paper title
reaches. Twenty-four titles qualify, accounting for 616 records — and of those,
**453 are typed `paratext` while 158 are typed `article`**, among them
`Blank page`, `Introducing IEEE Collabratec` and `Share Your Preprint Research
with the World!`. A further 202 records typed `article` anywhere in the data
carry no author at all.

Filtering on `type` alone keeps all 158.

So the filter used throughout is two signals rather than one: the record's type
must be `article`, `review`, `letter` or `book-chapter`, **and** it must have at
least one author. Every one of those 158 has no author, so the two together
remove all 616 — checked rather than assumed, in
`tables/front-matter-titles.csv`. The count each signal removes is reported per
venue alongside it, so the size of the correction sits next to the numbers it
corrects.

A consequence worth stating: once front matter is removed, **every remaining
record has a title, an author and a topic**. The metadata gaps that looked
alarming before filtering — JFR with 86 untitled records, 91 with no topic — were
not gaps in the description of papers. They were papers that were never there.
What remains is a thin band of missing DOIs: JFR 3.7%, Autonomous Robots 1.0%,
T-RO 0.8%, IJRR 0.4%, and none at all in RA-L or Science Robotics
(`tables/metadata-gaps.csv`).

## Almost all of the growth went to one venue

![Research articles per year](figures/article-counts.svg)

| | 2016 | 2025 | Change |
|---|---|---|---|
| RA-L | 207 | 1,663 | **×8.0** |
| JFR | 65 | 252 | ×3.9 |
| Science Robotics | 6 | 128 | ×21 from a standing start |
| IJRR | 42 | 121 | ×2.9 |
| T-RO | 139 | 312 | ×2.2 |
| Autonomous Robots | 76 | 47 | ×0.6 |

RA-L did not exist before 2016. In 2025 it published more research articles than
the other six journals in this set combined, and more than five times the
flagship transactions.

The consequence for anyone reading a publication list: **a count of journal
papers in robotics is now largely a count of RA-L papers**, and two researchers
with the same number of journal articles may be doing quite different things.

`figures/yearly-counts.svg` shows the same series back to 2005 without the
filter, because the endpoint that reaches that far back cannot be filtered. The
two figures disagree by exactly the front matter in the table above; keeping
both, rather than quietly showing one, is the point.

## These are largely separate populations

34,733 distinct authors appear across the seven journals in ten years.

| Published in | Authors | Share |
|---|---|---|
| 1 venue | 29,074 | **83.7%** |
| 2 venues | 4,064 | 11.7% |
| 3 venues | 1,134 | 3.3% |
| 4 or more | 461 | 1.3% |

`tables/author-spread.csv`

So the answer to "is this one community with several outlets, or several
communities" is: **mostly several**, joined by a sixth of its people.

Where the overlap concentrates is not where size alone would predict. Measured
as Jaccard similarity — shared authors over the union of both author
populations, so that RA-L's size does not automatically put it at the top of
every pair:

| Pair | Shared authors | Jaccard |
|---|---|---|
| RA-L — T-RO | 2,909 | **0.112** |
| IJRR — T-RO | 759 | **0.101** |
| Autonomous Robots — IJRR | 365 | 0.078 |
| … | | |
| JFR — Science Robotics | 161 | 0.019 |

`tables/venue-overlap.csv`

IJRR is a twentieth of T-RO's size and shares nearly as large a fraction of its
authors with it as RA-L does. The two strongest ties are the two that a
robotics researcher would name without any data — but the third, Autonomous
Robots with IJRR, is between two of the smallest journals in the set, and the
weakest tie is between the two whose subject matter looks least alike.

## Open access is a minority, and mostly not the publisher's doing

Of the 14,983 research articles, **5,243 (35.0%) are openly available**.

| Route | Articles |
|---|---|
| closed | 9,740 |
| green — a repository copy | 3,533 |
| hybrid — paid open in a subscription journal | 1,372 |
| bronze — free to read, no licence | 328 |
| gold — a fully open journal | 10 |

`tables/open-access-status.csv`

**Two thirds of the open articles are open because an author put a copy in a
repository, not because the publisher made them so.** None of these journals is
gold open access; the ten gold records are individual exceptions.

By venue the share runs from 46% (Autonomous Robots) and 45% (IJRR) down to 32%
(RA-L) and 30% (Science Robotics). The two most recently founded journals are the
two least open, which is the opposite of the direction the last decade is
usually described as moving in.

`figures/open-access-share.svg`

## What the field says it is about

![Primary topic share](figures/topic-mix.svg)

Counting each article once, under its highest-scoring topic:

| Topic | Articles |
|---|---|
| Robotics and Sensor-Based Localization | 1,610 |
| Robotic Path Planning Algorithms | 1,305 |
| Robot Manipulation and Learning | 1,281 |
| Soft Robotics and Applications | 1,134 |
| Robotic Locomotion and Control | 719 |
| Modular Robots and Swarm Intelligence | 449 |

`tables/topic-totals.csv`

**These labels are OpenAlex's, not the field's.** They come from a classifier,
the granularity is theirs, and a topic like "Robot Manipulation and Learning"
merges two things a robotics researcher would separate. The figure carries that
caveat in its own caption rather than leaving it to prose that travels
separately from the image.

## A second index, and what it settles

Every count above is OpenAlex's. Crossref is the registration agency publishers
deposit with when they mint a DOI, so it is built by a different process from a
different input — not a copy of the same pipeline. Asking it the same question
by ISSN is the cheapest available check on whether any of this is an artefact
of one index.

Over the ten years, the two agree closely:

| Venue | OpenAlex | Crossref | Difference |
|---|---|---|---|
| Science Robotics | 883 | 883 | **0.0%** |
| IJRR | 862 | 860 | 0.2% |
| T-RO | 2,188 | 2,168 | 0.9% |
| Autonomous Robots | 696 | 689 | 1.0% |
| RA-L | 9,985 | 9,794 | 2.0% |
| JFR | 1,243 | 1,201 | **3.5%** |

`tables/source-comparison-totals.csv`

JFR disagrees most, and JFR is also the venue with the most front matter. The
messiest record is messy in both dimensions, which is at least consistent.

### The IJRR dip is real

The open question earlier in this analysis was whether IJRR's fall to 51 and 35
articles in 2021 and 2022 was a change in the journal or a hole in OpenAlex.
Crossref reports 53 and 35 for the same years, against roughly 100 on either
side, and for 2022 the two indexes agree **exactly**.

Two independently constructed records showing the same collapse is as close to
settled as this method gets: **the journal published about a third of its usual
output for two years.** Why is not a question this data can answer.

### But a year is not a fact

The per-year agreement is far worse than the per-decade agreement, and that
gap is the more useful finding:

| Venue | Year | OpenAlex | Crossref | Difference |
|---|---|---|---|---|
| JFR | 2016 | 86 | 59 | **+46%** |
| T-RO | 2021 | 238 | 180 | +32% |
| RA-L | 2016 | 214 | 172 | +24% |
| T-RO | 2025 | 320 | 372 | **−14%** |

`tables/source-comparison.csv` · `figures/source-disagreement.svg`

Totals that agree within 1% are built from years that disagree by 46%. The two
indexes are not arguing about whether a paper exists — they are arguing about
**which year it belongs to**, and the sign of the disagreement flips between
early years and the most recent one, which is the signature of online-first
publication: a paper appears online in one year and in an issue the next, and
the two records date it differently.

The consequence is a rule for reading any of this: **a ten-year total from a
bibliographic index is solid, and a single year from one is not.** Every
year-by-year figure in this report should be read as a shape, not as a set of
values.

## Limits

- **Two sources, not three.** OpenAlex and Crossref agree within 3.5% over ten
  years and disagree by up to 46% within a single year. DBLP would have been a
  third, and its API served a bot-check page to this machine rather than a
  result; that is a refusal to automate against, not a bug to work around.
- **The 2025 column may still be filling**, and the two indexes disagree about
  it by 14% for T-RO in opposite directions from their early-year disagreement.
  The most recent year is the least settled in both senses.
- **T-RA contributes one record** to the 2016–2025 window, correctly: the journal
  was renamed in 2004. Its history is in `figures/yearly-counts.svg`, not here.
- **The filter is a judgement.** Two signals catch most front matter and not all
  of it. `tables/duplicate-titles.csv` lists what still repeats after filtering.
- **Author identity is OpenAlex's disambiguation.** A person with two author ids
  counts twice and lowers the overlap figures; the direction of that error is
  known, the size is not.

## Reproducing this

```bash
python fetch.py --counts
python fetch.py --crossref --since 2016
python fetch.py --works --since 2016
python clean.py
python analyse.py
```

Five commands from an empty checkout, about ten minutes, no account and no key
for either index. Nothing fetched is committed; the figures and tables are.
