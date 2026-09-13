# publication-record-analysis

What a bibliographic index actually contains, measured rather than assumed:
how much, by whom, how openly, how consistently classified, and how far two
independently built indexes agree about the same journal.

Robotics journals are the first subject, not the definition. The questions and
the pipeline are about the record; the venue list is a file.

## What this is, and what it is not

It is a three-stage pipeline over the OpenAlex and Crossref APIs, the figures
and tables it produces, and a written analysis of them in `report.md`. Seven
journals, listed with their source ids and ISSNs in `venues.json`, with the
reason each was chosen stated there rather than assumed.

It is **not** a ranking. Nothing here says a venue is good, and the counts below
are volume, not quality — a journal that published 1,716 papers last year and
one that published 124 are answering different questions, and this repository
does not pretend to know which question matters.

It is **not** a complete picture of robotics publishing. Conferences are absent,
and §"Why no conferences" says why that is a finding rather than an omission.

## Run it

No account, no key. OpenAlex asks callers to identify themselves by email in
exchange for its faster pool; that address is in `fetch.py`.

```bash
python fetch.py --counts              # 7 requests: works per venue per year
python analyse.py counts              # -> figures/yearly-counts.svg

python fetch.py --crossref --since 2016  # the same counts from a second index
python fetch.py --works --since 2016     # the records themselves, paged
python clean.py                          # -> records/{works,authorships,topics}.csv
python analyse.py                        # every analysis
```

The first two commands produce the first figure from an empty checkout with no
manual step in between. The rest is needed for the questions about authorship,
open access, subject mix and metadata completeness.

`analyse.py` takes the name of a single analysis — `counts`, `articles`,
`access`, `overlap`, `topics`, `quality`, `sources` — or none, meaning all.

## Structure

```text
publication-record-analysis/
├── venues.json      the seven sources, with ISSN and why each is here
├── fetch.py         stage one: ask OpenAlex, write what it answered
├── clean.py         stage two: responses -> three flat tables
├── analyse.py       stage three: records -> figures and tables, never the network
├── report.md        the written analysis, every number cited to a table
├── responses/       API responses, one file per venue and year     (gitignored)
├── records/         typed rows                                     (gitignored)
├── tables/          the numbers behind every claim
└── figures/         the product
```

Every stage hands off through a file rather than a return value. Collection can
run overnight, cleaning can be re-run against what was already collected, and
the figures can be regenerated any number of times without touching the network.
`clean.py` is the only file that knows the shape of an OpenAlex work, so a
change in the API moves one file. `analyse.py` reads columns with names and
types and never opens a socket.

No fetched data is committed. `figures/` and `tables/` are: the figures are the
product, and the tables are what makes a number in the write-up checkable.

## Why no conferences

The first version of this scan targeted CoRL, RSS, ICRA and IROS. Measured on
2026-09-12, none of the four is a usable venue identity in OpenAlex:

| Venue | What the API returns |
|---|---|
| ICRA | One source record per year — `Proceedings - IEEE ICRA` 750 works, `2022 ICRA` 944, `International Conference on Robotics and Automation` 721. No record covers the conference. |
| IROS | The same: `2011 IROS` 1,577, `2021 IROS` 1,042, `2022 IROS` 1,221. |
| CoRL | 143 works, far below the true count. |
| RSS | 29 works, plus a second record differing only in capitalisation. |

DBLP is the natural cross-check for conference completeness. On the same day its
search API refused these queries from this machine: `stream:conf/corl:` returned
HTTP 500 and the venue endpoint returned non-JSON.

Journals resolve cleanly instead — one source, one ISSN, no duplicates — so the
scan starts there. The conferences are worth coming back to once the pipeline
works and there is something to compare against.

## Findings

The written analysis is `report.md`. In short:

- **Between 1% and 17% of a venue's indexed records are not papers.** Tables of
  contents, issue information and society notices are indexed as works.
  OpenAlex's `type` field is not enough on its own: of the 616 records whose
  title repeats five or more times inside one venue, 453 are typed `paratext`
  and **158 are typed `article`** — including `Blank page` and
  `Introducing IEEE Collabratec`. All 158 have no author, so a second structural
  signal removes them; the filter used here is those two together, and the count
  each one removes is reported.
- **Almost all of the decade's growth went to one journal.** RA-L did not exist
  before 2016; in 2025 it published more research articles than the other six in
  this set combined.
- **83.7% of the 34,733 authors appear in only one of the seven.** These are
  largely separate populations joined by a sixth of their people.
- **35% of the research articles are open, and two thirds of those are open
  because an author deposited a copy**, not because the publisher did. None of
  the seven is a gold open-access journal.
- **Two independently built indexes agree to within 3.5% over ten years and
  disagree by up to 46% within a single year.** They are not arguing about
  whether a paper exists but about which year it belongs to — the signature of
  online-first publication. A ten-year total from an index is solid; a single
  year is not.
- **The IJRR dip is real.** Its fall to about a third of its usual output in
  2021 and 2022 appears in both indexes, exactly in 2022. Why is not a question
  this data answers.
- **T-RO is two records** — `IEEE Transactions on Robotics` (ISSN 1552-3098) and
  `IEEE Transactions on Robotics and Automation` (ISSN 1042-296X), the same line
  either side of a 2004 rename. "How many papers does T-RO have" has no single
  answer: two by ISSN, one by what a person means. Both are in `venues.json`, and
  the figure draws the predecessor dashed rather than merging them silently.

## Rights

**Copyright (c) 2026 Yixuan Huang. All rights reserved.** See `LICENSE`. This
is not open source and is not a template: it is readable, not reusable. Reading
the code, running it against the public APIs it names, and citing the findings
with attribution are permitted; copying, modifying or redistributing it is not,
without prior written permission.

"Public" here means visible, not licensed. The distinction is deliberate and is
the same one <https://yixuanhuang.com> has always made.

The data is not mine and is not covered by that. OpenAlex and Crossref both
release their metadata under CC0, and neither is redistributed here — the
repository stores only counts and summaries derived from them, and the fetched
responses are excluded by `.gitignore`.

## Status

`fetch.py`, `clean.py` and `analyse.py` run end to end. The current run covers
2016–2025 across seven sources: 15,858 indexed records, 14,983 research
articles, 76,681 authorships, 51,385 topic assignments. Six analyses produce
four figures and seven tables, and `report.md` is written against them.

Not done, and stated because it bounds every number above:

- **Two indexes, not three.** DBLP would have been a third; its API served a
  bot-check page to this machine rather than a result, which is a refusal to
  automate against rather than a bug to work around.
- **Conferences.** Worth returning to now that the pipeline works, as a second
  problem rather than a precondition.
- **Author identity** is OpenAlex's disambiguation. A person with two ids counts
  twice and depresses the overlap figures; the direction of that error is known,
  the size is not.
- **Topic labels** are OpenAlex's classification, not the field's. Any figure
  using them says so in its own caption.
