"""Stage three: read records, write figures and tables. Never touches the network.

Output is SVG and CSV. A figure whose source is text can be diffed,
hand-corrected and re-rendered; a PNG cannot, and a number quoted in prose with
no table behind it cannot be checked.

    python analyse.py            every analysis
    python analyse.py counts     works per year per venue, unfiltered
    python analyse.py articles   research articles only, and what the filter removes
    python analyse.py access     open-access share
    python analyse.py overlap    authors appearing in more than one venue
    python analyse.py topics     subject mix over time
    python analyse.py quality    metadata completeness
    python analyse.py sources    OpenAlex against Crossref
"""

import collections
import csv
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
RECORDS = ROOT / "records"
FIGURES = ROOT / "figures"
TABLES = ROOT / "tables"

# Distinguishable in the three common forms of colour blindness, and legible in
# grayscale print, which is how a resume-adjacent figure usually gets read.
COLOURS = {
    "ra-l": "#0b6fb4",
    "t-ro": "#d1495b",
    "t-ra": "#d1495b",
    "ijrr": "#2a9d3f",
    "science-robotics": "#8a4fbd",
    "jfr": "#c77c17",
    "auro": "#00808a",
}
DASHED = {"t-ra"}  # the same line as t-ro before the 2004 rename

# The current year is always a partial count. Plotting it draws a cliff that is
# an artefact of the fetch date rather than a fact about a venue.
LAST_COMPLETE_YEAR = 2025
FIRST_WORKS_YEAR = 2016


# ------------------------------------------------------------ what counts as a paper
#
# A venue's record contains more than its papers. Tables of contents, issue
# information, calls for papers, advertisements and blank pages are all indexed
# as works, and in this data they are up to a sixth of a venue's records.
#
# OpenAlex has a `type` field meant to separate them, and on its own it is not
# enough. Take the records whose title repeats five or more times inside one
# venue -- a threshold no real paper title reaches -- and 453 are typed
# `paratext` while 158 are typed `article`, among them "Blank page" and
# "Introducing IEEE Collabratec". Filtering on type alone keeps all 158.
#
# The second signal is structural and cheap: a research paper has an author.
# Every one of those 158 has none, so the two signals together remove all 616.
# That is measured rather than assumed -- `analyse.py quality` writes the table
# the numbers come from.

RESEARCH_TYPES = {"article", "review", "letter", "book-chapter"}

# A title repeating this often inside one venue is front matter, not a paper.
REPEAT_THRESHOLD = 5


def is_research_article(row):
    if row.get("type") not in RESEARCH_TYPES:
        return False
    try:
        return int(row.get("author_count") or 0) > 0
    except ValueError:
        return False


# --------------------------------------------------------------------------- io

def read_table(name):
    path = RECORDS / f"{name}.csv"
    if not path.exists():
        sys.exit(f"missing records/{name}.csv -- see README")
    with open(path, encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_table(name, header, rows):
    TABLES.mkdir(exist_ok=True)
    path = TABLES / f"{name}.csv"
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"wrote tables/{name}.csv ({len(rows)} rows)")


def write_figure(name, body):
    FIGURES.mkdir(exist_ok=True)
    (FIGURES / f"{name}.svg").write_text(body, encoding="utf-8")
    print(f"wrote figures/{name}.svg")


# ----------------------------------------------------------------- svg helpers

def svg_open(width, height, title):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" font-family="Georgia, serif" font-size="12">',
        f"<title>{title}</title>",
        '<rect width="100%" height="100%" fill="#ffffff"/>',
    ]


def stagger(labels, gap=14.0):
    """Push end-of-line labels apart without moving the lines they name.

    Several of these venues end within a hundred works of one another, so their
    labels land on top of each other. Spreading them from the bottom up and
    drawing a short leader keeps the association visible without a legend box
    sitting on the plot.
    """
    labels.sort(key=lambda label: -label[1])
    for i in range(1, len(labels)):
        if labels[i - 1][1] - labels[i][1] < gap:
            labels[i][1] = labels[i - 1][1] - gap
    return labels


def line_chart(name, title, series, years, y_max, y_step, caption, y_format=str):
    width, height = 900, 470
    left, right, top, bottom = 62, 200, 30, 46
    plot_w, plot_h = width - left - right, height - top - bottom
    first, last = years[0], years[-1]

    def x(year):
        return left + plot_w * (year - first) / max(1, last - first)

    def y(value):
        return top + plot_h * (1 - value / y_max)

    parts = svg_open(width, height, title)
    gridline = 0
    while gridline <= y_max + 1e-9:
        gy = y(gridline)
        parts.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{left + plot_w}" y2="{gy:.1f}" stroke="#e6e6e6"/>')
        parts.append(f'<text x="{left - 8}" y="{gy + 4:.1f}" text-anchor="end" fill="#555">{y_format(gridline)}</text>')
        gridline += y_step
    for year in years:
        if year % 2 == 0 or year in (first, last):
            parts.append(f'<text x="{x(year):.1f}" y="{top + plot_h + 20}" text-anchor="middle" fill="#555">{year}</text>')

    labels = []
    for venue in sorted(series, key=lambda v: max(series[v].get(yr, 0) for yr in years)):
        points = [(yr, series[venue][yr]) for yr in years if yr in series[venue]]
        if len(points) < 2:
            continue
        path = " ".join(("M" if i == 0 else "L") + f"{x(yr):.1f},{y(v):.1f}" for i, (yr, v) in enumerate(points))
        dash = ' stroke-dasharray="4 3"' if venue in DASHED else ""
        parts.append(f'<path d="{path}" fill="none" stroke="{COLOURS.get(venue, "#666")}" stroke-width="2"{dash}/>')
        labels.append([x(points[-1][0]), y(points[-1][1]), venue, points[-1][1]])

    true_y = {label[2]: label[1] for label in labels}
    for anchor_x, label_y, venue, value in stagger(labels):
        colour = COLOURS.get(venue, "#666")
        if abs(true_y[venue] - label_y) > 1.5:
            parts.append(
                f'<line x1="{anchor_x + 3:.1f}" y1="{true_y[venue]:.1f}" x2="{anchor_x + 7:.1f}" '
                f'y2="{label_y - 4:.1f}" stroke="{colour}" stroke-width="0.8"/>'
            )
        parts.append(f'<text x="{anchor_x + 9:.1f}" y="{label_y:.1f}" fill="{colour}">{venue} ({y_format(value)})</text>')

    parts.append(f'<text x="{left}" y="{height - 10}" fill="#777" font-size="11">{caption}</text>')
    parts.append("</svg>")
    write_figure(name, "\n".join(parts))


# ------------------------------------------------------------------- analyses

def analyse_counts():
    """Works per publication year. Uses the cheap counts file, not the records."""
    series = collections.defaultdict(dict)
    for row in read_table("yearly-counts"):
        series[row["venue"]][int(row["year"])] = int(row["works"])
    years = list(range(2005, LAST_COMPLETE_YEAR + 1))
    peak = max(series[v].get(y, 0) for v in series for y in years)
    line_chart(
        "yearly-counts",
        f"Works per year, seven robotics journals, {years[0]}-{years[-1]}",
        series, years,
        y_max=max(200, -(-peak // 200) * 200), y_step=200,
        caption=("Works per publication year. Source: OpenAlex, one source id per venue. "
                 "t-ra is t-ro before the 2004 rename, drawn dashed."),
    )


def analyse_access():
    """Share of each year's works that OpenAlex records as open access.

    Share rather than count, because the venues differ in size by an order of
    magnitude and a count chart would only redraw the size difference.
    """
    total = collections.Counter()
    open_access = collections.Counter()
    status = collections.Counter()
    for row in read_table("works"):
        year = int(row["year"]) if row["year"] else 0
        if not (FIRST_WORKS_YEAR <= year <= LAST_COMPLETE_YEAR):
            continue
        if not is_research_article(row):
            continue
        key = (row["venue"], year)
        total[key] += 1
        if row["is_oa"] == "1":
            open_access[key] += 1
        status[(row["venue"], row["oa_status"])] += 1

    series = collections.defaultdict(dict)
    for key, count in total.items():
        # A handful of works in a year is not a share worth plotting.
        if count >= 20:
            series[key[0]][key[1]] = 100.0 * open_access[key] / count
    years = list(range(FIRST_WORKS_YEAR, LAST_COMPLETE_YEAR + 1))
    line_chart(
        "open-access-share", "Open-access share by venue", series, years,
        y_max=100, y_step=20,
        caption=("Percentage of each year's works OpenAlex records as open access. "
                 "Years with fewer than 20 works are omitted."),
        y_format=lambda v: f"{v:.0f}%",
    )

    venues = sorted({key[0] for key in status})
    kinds = ["gold", "hybrid", "green", "bronze", "closed"]
    write_table(
        "open-access-status", ["venue"] + kinds + ["total"],
        [[v] + [status[(v, k)] for k in kinds] + [sum(status[(v, k)] for k in kinds)] for v in venues],
    )


def analyse_overlap():
    """How many authors publish in more than one of these venues.

    The question behind it: are these separate communities, or one community
    with several outlets? Counted over distinct authors, not over papers, so a
    prolific author counts once per venue pair rather than once per paper.
    """
    venues_by_author = collections.defaultdict(set)
    for row in read_table("authorships"):
        year = int(row["year"]) if row["year"] else 0
        if FIRST_WORKS_YEAR <= year <= LAST_COMPLETE_YEAR:
            venues_by_author[row["author_id"]].add(row["venue"])

    spread = collections.Counter(len(v) for v in venues_by_author.values())
    write_table(
        "author-spread", ["venues_published_in", "authors"],
        [[n, spread[n]] for n in sorted(spread)],
    )

    venues = sorted({v for vs in venues_by_author.values() for v in vs})
    pair = collections.Counter()
    for author_venues in venues_by_author.values():
        for a in author_venues:
            for b in author_venues:
                if a < b:
                    pair[(a, b)] += 1
    totals = collections.Counter()
    for author_venues in venues_by_author.values():
        for v in author_venues:
            totals[v] += 1

    # Jaccard rather than a raw count: RA-L has more authors than everything
    # else combined, so raw overlap would rank every pair by whether RA-L is in
    # it. Jaccard asks what fraction of the two populations is shared.
    rows = []
    for i, a in enumerate(venues):
        for b in venues[i + 1:]:
            shared = pair[(a, b)]
            union = totals[a] + totals[b] - shared
            rows.append([a, b, shared, totals[a], totals[b], round(shared / union, 4) if union else 0])
    rows.sort(key=lambda r: -r[5])
    write_table("venue-overlap", ["venue_a", "venue_b", "shared_authors",
                                  "authors_a", "authors_b", "jaccard"], rows)


def analyse_topics():
    """Subject mix, using OpenAlex's own topic labels.

    These labels are not mine and not the field's: they are OpenAlex's
    classification, applied by a model. Any reading of this figure has to carry
    that, which is why the caption says so on the figure itself rather than in
    prose somewhere else.
    """
    rows = read_table("topics")
    primary = {}
    for row in rows:
        year = int(row["year"]) if row["year"] else 0
        if not (FIRST_WORKS_YEAR <= year <= LAST_COMPLETE_YEAR):
            continue
        score = float(row["score"])
        key = row["work_id"]
        # One topic per work: the highest-scoring one. Counting every assigned
        # topic would let a work with six labels outvote one with two.
        if key not in primary or score > primary[key][2]:
            primary[key] = (row["topic"], year, score)

    counts = collections.Counter(t for t, _, _ in primary.values())
    top = [t for t, _ in counts.most_common(6)]
    by_year = collections.Counter()
    year_total = collections.Counter()
    for topic, year, _ in primary.values():
        year_total[year] += 1
        if topic in top:
            by_year[(topic, year)] += 1

    write_table("topic-totals", ["topic", "works"], counts.most_common(25))

    years = list(range(FIRST_WORKS_YEAR, LAST_COMPLETE_YEAR + 1))
    series = {}
    palette = ["#0b6fb4", "#d1495b", "#2a9d3f", "#8a4fbd", "#c77c17", "#00808a"]
    for i, topic in enumerate(top):
        label = topic if len(topic) <= 34 else topic[:32] + "..."
        COLOURS[label] = palette[i % len(palette)]
        series[label] = {
            y: 100.0 * by_year[(topic, y)] / year_total[y] for y in years if year_total[y] >= 50
        }
    peak = max((v for s in series.values() for v in s.values()), default=1)
    line_chart(
        "topic-mix", "Primary topic share across the seven journals", series, years,
        y_max=max(5, -(-peak // 5) * 5), y_step=5,
        caption=("Share of works whose highest-scoring OpenAlex topic is the one named. "
                 "The labels are OpenAlex's classification, not the field's own."),
        y_format=lambda v: f"{v:.0f}%",
    )


def analyse_front_matter_titles():
    """Titles that repeat inside one venue, and what each index calls them.

    A real paper title does not appear five times in one journal. Anything that
    does is front matter, which makes this an independent detector -- it does
    not consult `type` -- and therefore a way to test whether `type` is enough.
    """
    works = read_table("works")
    counts = collections.defaultdict(collections.Counter)
    for row in works:
        key = " ".join((row["title"] or "").lower().split())
        if key:
            counts[row["venue"]][key] += 1

    repeated = {(venue, title)
                for venue, titles in counts.items()
                for title, n in titles.items() if n >= REPEAT_THRESHOLD}
    selected = [row for row in works
                if (row["venue"], " ".join((row["title"] or "").lower().split())) in repeated]

    by_type = collections.Counter(row["type"] for row in selected)
    survivors = [row for row in selected if is_research_article(row)]

    rows = []
    grouped = collections.defaultdict(collections.Counter)
    for row in selected:
        key = " ".join((row["title"] or "").lower().split())
        grouped[(row["venue"], key)][row["type"]] += 1
    for (venue, title), types in sorted(grouped.items(), key=lambda kv: -sum(kv[1].values())):
        rows.append([venue, title, sum(types.values()),
                     types.get("paratext", 0), types.get("article", 0),
                     types.get("editorial", 0)])
    write_table("front-matter-titles",
                ["venue", "title", "records", "typed_paratext", "typed_article",
                 "typed_editorial"], rows)

    print(f"  titles repeating {REPEAT_THRESHOLD}+ times in one venue: {len(repeated)}")
    print(f"  records they account for: {len(selected)} ({dict(by_type.most_common())})")
    print(f"  surviving the two-signal filter: {len(survivors)}")


def analyse_quality():
    """What is missing, per venue.

    The point of this table is not to grade OpenAlex. It is that every number
    in the other analyses rests on these fields being present, so the size of
    the gaps is the size of the error bar nobody prints.
    """
    works = [row for row in read_table("works") if is_research_article(row)]
    topics = read_table("topics")
    has_topic = {row["work_id"] for row in topics}

    stats = collections.defaultdict(lambda: collections.Counter())
    for row in works:
        venue = row["venue"]
        stats[venue]["works"] += 1
        if not row["doi"]:
            stats[venue]["no_doi"] += 1
        if not row["title"]:
            stats[venue]["no_title"] += 1
        if int(row["author_count"]) == 0:
            stats[venue]["no_author"] += 1
        if row["work_id"] not in has_topic:
            stats[venue]["no_topic"] += 1
        if not row["oa_status"]:
            stats[venue]["no_oa_status"] += 1

    header = ["venue", "works", "no_doi", "no_title", "no_author", "no_topic",
              "no_oa_status", "pct_no_doi", "pct_no_topic"]
    rows = []
    for venue in sorted(stats):
        s = stats[venue]
        n = s["works"] or 1
        rows.append([venue, s["works"], s["no_doi"], s["no_title"], s["no_author"],
                     s["no_topic"], s["no_oa_status"],
                     round(100.0 * s["no_doi"] / n, 2), round(100.0 * s["no_topic"] / n, 2)])
    write_table("metadata-gaps", header, rows)

    # Duplicate titles within a venue: the cheapest detector for the same paper
    # recorded twice, which is the failure mode that quietly inflates a count.
    seen = collections.defaultdict(collections.Counter)
    for row in works:
        key = " ".join((row["title"] or "").lower().split())
        if key:
            seen[row["venue"]][key] += 1
    dupes = [[v, t, n] for v, c in seen.items() for t, n in c.items() if n > 1]
    dupes.sort(key=lambda r: -r[2])
    write_table("duplicate-titles", ["venue", "title", "records"], dupes[:200])

    analyse_front_matter_titles()


def analyse_articles():
    """How much of each venue's record is not a paper, and what the filter costs.

    Two numbers per venue that are usually reported as one. The headline count
    from the group_by endpoint cannot be filtered -- it counts every indexed
    record -- so every share computed elsewhere in this repository is computed
    over the filtered set and this table is what reconciles the two.
    """
    rows = read_table("works")
    in_range = [r for r in rows
                if r["year"] and FIRST_WORKS_YEAR <= int(r["year"]) <= LAST_COMPLETE_YEAR]

    by_venue = collections.defaultdict(lambda: collections.Counter())
    for row in in_range:
        venue = row["venue"]
        by_venue[venue]["records"] += 1
        if row.get("type") not in RESEARCH_TYPES:
            by_venue[venue]["wrong_type"] += 1
        elif int(row.get("author_count") or 0) == 0:
            by_venue[venue]["no_author"] += 1
        else:
            by_venue[venue]["articles"] += 1

    header = ["venue", "records", "articles", "removed_by_type",
              "removed_by_missing_author", "pct_not_a_paper"]
    table = []
    for venue in sorted(by_venue):
        c = by_venue[venue]
        removed = c["wrong_type"] + c["no_author"]
        table.append([venue, c["records"], c["articles"], c["wrong_type"],
                      c["no_author"], round(100.0 * removed / (c["records"] or 1), 2)])
    write_table("front-matter", header, table)

    series = collections.defaultdict(dict)
    per_year = collections.Counter()
    for row in in_range:
        if is_research_article(row):
            per_year[(row["venue"], int(row["year"]))] += 1
    for (venue, year), count in per_year.items():
        series[venue][year] = count
    years = list(range(FIRST_WORKS_YEAR, LAST_COMPLETE_YEAR + 1))
    peak = max((v for s in series.values() for v in s.values()), default=1)
    line_chart(
        "article-counts", "Research articles per year, front matter removed",
        series, years,
        y_max=max(200, -(-peak // 200) * 200), y_step=200,
        caption=("Records typed article, review, letter or book-chapter and carrying at least "
                 "one author. Compare figures/yearly-counts.svg, which counts every record."),
    )


def analyse_sources():
    """The same counts from two indexes, and where they disagree.

    OpenAlex builds its record from many upstreams; Crossref holds what the
    publisher deposited when it minted the DOI. They are not the same pipeline,
    so a venue-year where they agree is a number that survived two independent
    constructions, and one where they do not is a question.

    Both counts here are unfiltered, because the Crossref figure is a total and
    cannot be filtered the way the OpenAlex records can. The comparison is
    therefore about coverage, not about what counts as a paper.
    """
    openalex = collections.defaultdict(dict)
    for row in read_table("yearly-counts"):
        openalex[row["venue"]][int(row["year"])] = int(row["works"])

    crossref = collections.defaultdict(dict)
    for row in read_table("crossref-counts"):
        crossref[row["venue"]][int(row["year"])] = int(row["works"])

    years = list(range(FIRST_WORKS_YEAR, LAST_COMPLETE_YEAR + 1))
    rows, totals = [], collections.Counter()
    for venue in sorted(crossref):
        for year in years:
            a = openalex[venue].get(year)
            b = crossref[venue].get(year)
            if a is None or b is None:
                continue
            rows.append([venue, year, a, b, a - b,
                         round(100.0 * (a - b) / b, 2) if b else ""])
            totals[(venue, "openalex")] += a
            totals[(venue, "crossref")] += b
    write_table("source-comparison",
                ["venue", "year", "openalex", "crossref", "difference", "pct_difference"],
                rows)

    summary = []
    for venue in sorted(crossref):
        a, b = totals[(venue, "openalex")], totals[(venue, "crossref")]
        if not b:
            continue
        summary.append([venue, a, b, a - b, round(100.0 * (a - b) / b, 2)])
    summary.sort(key=lambda r: -abs(r[4]))
    write_table("source-comparison-totals",
                ["venue", "openalex", "crossref", "difference", "pct_difference"], summary)

    series = {}
    for venue in sorted(crossref):
        series[venue] = {}
        for year in years:
            a, b = openalex[venue].get(year), crossref[venue].get(year)
            if a is not None and b:
                series[venue][year] = 100.0 * (a - b) / b
    spread = max((abs(v) for s in series.values() for v in s.values()), default=10)
    line_chart(
        "source-disagreement", "OpenAlex against Crossref, same venue and year",
        series, years,
        y_max=max(10, -(-spread // 10) * 10), y_step=10,
        caption=("OpenAlex count minus Crossref count, as a percentage of Crossref. "
                 "Zero means two independently built indexes agree."),
        y_format=lambda v: f"{v:+.0f}%",
    )


ANALYSES = {
    "counts": analyse_counts,
    "articles": analyse_articles,
    "access": analyse_access,
    "overlap": analyse_overlap,
    "topics": analyse_topics,
    "quality": analyse_quality,
    "sources": analyse_sources,
}


def main():
    names = sys.argv[1:] or list(ANALYSES)
    for name in names:
        if name not in ANALYSES:
            sys.exit(f"unknown analysis {name!r}; choose from {', '.join(ANALYSES)}")
    for name in names:
        print(f"{name}:")
        ANALYSES[name]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
