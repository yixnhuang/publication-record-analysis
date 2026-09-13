"""Stage two: turn what OpenAlex returned into flat typed records.

The parser is the only place in the pipeline that knows the shape of an
OpenAlex work. Everything downstream reads columns with names and types, so a
change in the API moves this file and nothing else.

Three tables come out, because the questions have three different grains:

    works.csv        one row per paper
    authorships.csv  one row per (paper, author) pair
    topics.csv       one row per (paper, topic) pair

A wide table with a list stuffed into a cell would collapse all three into one
and force every later script to parse its way back out.
"""

import csv
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
RESPONSES = ROOT / "responses"
RECORDS = ROOT / "records"

# OpenAlex ids are URLs. The tail is stable, shorter, and the only part that is
# ever compared, so it is what gets stored.
def short_id(value):
    return value.rsplit("/", 1)[-1] if value else ""


def clean_doi(value):
    if not value:
        return ""
    return value.replace("https://doi.org/", "").lower()


def rows_from(path, venue):
    """One response file, one year, one venue."""
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            work = json.loads(line)
            work_id = short_id(work.get("id"))
            if not work_id:
                continue

            authorships = work.get("authorships") or []
            topics = work.get("topics") or []
            access = work.get("open_access") or {}

            # oa_status is OpenAlex's own vocabulary: gold, green, hybrid,
            # bronze, closed. It is kept verbatim rather than folded into a
            # boolean, because "green" (a repository copy) and "gold" (the
            # publisher's) are different facts about who pays and what persists.
            yield (
                "works",
                {
                    "work_id": work_id,
                    "venue": venue,
                    "year": work.get("publication_year") or "",
                    "type": work.get("type") or "",
                    "doi": clean_doi(work.get("doi")),
                    "title": (work.get("title") or "").replace("\n", " ").strip(),
                    "author_count": len(authorships),
                    "oa_status": access.get("oa_status") or "",
                    "is_oa": "1" if access.get("is_oa") else "0",
                    "cited_by_count": work.get("cited_by_count") or 0,
                },
            )

            for position, authorship in enumerate(authorships):
                author = authorship.get("author") or {}
                author_id = short_id(author.get("id"))
                if not author_id:
                    continue  # an authorship with no resolved author is not a link
                yield (
                    "authorships",
                    {
                        "work_id": work_id,
                        "venue": venue,
                        "year": work.get("publication_year") or "",
                        "author_id": author_id,
                        "position": position,
                    },
                )

            for topic in topics:
                yield (
                    "topics",
                    {
                        "work_id": work_id,
                        "venue": venue,
                        "year": work.get("publication_year") or "",
                        "topic_id": short_id(topic.get("id")),
                        "topic": topic.get("display_name") or "",
                        "score": round(float(topic.get("score") or 0), 4),
                    },
                )


COLUMNS = {
    "works": ["work_id", "venue", "year", "type", "doi", "title",
              "author_count", "oa_status", "is_oa", "cited_by_count"],
    "authorships": ["work_id", "venue", "year", "author_id", "position"],
    "topics": ["work_id", "venue", "year", "topic_id", "topic", "score"],
}


def main():
    if not RESPONSES.exists():
        sys.exit("no responses/ -- run: python fetch.py --works --since 2016")

    RECORDS.mkdir(exist_ok=True)
    handles, writers, counts = {}, {}, {}
    for table, columns in COLUMNS.items():
        handle = open(RECORDS / f"{table}.csv", "w", encoding="utf-8", newline="")
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        handles[table], writers[table], counts[table] = handle, writer, 0

    # A work can appear in more than one response file if a fetch was re-run
    # across a year boundary. The first occurrence wins; duplicates are counted
    # rather than dropped silently, because a duplicate rate that climbs is a
    # sign the fetch is wrong.
    seen_works, duplicates = set(), 0

    for venue_dir in sorted(RESPONSES.iterdir()):
        if not venue_dir.is_dir():
            continue
        for path in sorted(venue_dir.glob("*.jsonl")):
            for table, row in rows_from(path, venue_dir.name):
                if table == "works":
                    if row["work_id"] in seen_works:
                        duplicates += 1
                        continue
                    seen_works.add(row["work_id"])
                writers[table].writerow(row)
                counts[table] += 1
        print(f"  {venue_dir.name:17s} done")

    for handle in handles.values():
        handle.close()

    for table, count in counts.items():
        print(f"{table:12s} {count:>7} rows -> records/{table}.csv")
    print(f"duplicate works skipped: {duplicates}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
