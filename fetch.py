"""Stage one: ask OpenAlex, write what it answered, change nothing.

Two things are fetched, because they answer different questions at very
different costs.

    --counts   one request per venue. Returns how many works each venue has in
               each year. Enough for the first figure, and cheap enough to re-run
               while iterating.

    --works    paged, one request per 200 works. Returns the records themselves,
               which questions about authors, open access and topics need.

Nothing here interprets a response. Every stage hands off through a file rather
than a return value, so this can run overnight and the stages after it can be
re-run any number of times without touching the network again.
"""

import argparse
import csv
import json
import pathlib
import sys
import time
import urllib.parse
import urllib.request

API = "https://api.openalex.org"
CROSSREF = "https://api.crossref.org"

# OpenAlex asks callers to identify themselves in exchange for the faster,
# more predictable pool. It is not authentication and there is no key.
MAILTO = "yixhuang@umich.edu"
HEADERS = {"User-Agent": f"publication-record-analysis (mailto:{MAILTO})"}

ROOT = pathlib.Path(__file__).resolve().parent
RESPONSES = ROOT / "responses"
RECORDS = ROOT / "records"

# Be a good client. The published rate limit is far above this; the pause is
# here so a long --works run never looks like an attack.
PAUSE_SECONDS = 0.4

# The last year treated as finished. A year still being filled cannot be
# compared with one that is complete.
LAST_YEAR = 2025


def get(url):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def load_venues():
    with open(ROOT / "venues.json", encoding="utf-8") as handle:
        return json.load(handle)["venues"]


def fetch_counts(venues):
    """One request per venue: works per publication year.

    Written as a long table (venue, year, works) rather than a matrix, because
    a matrix has to be reshaped before anything can be done with it and the
    venues do not all cover the same years.
    """
    RECORDS.mkdir(exist_ok=True)
    rows = []
    for venue in venues:
        url = (
            f"{API}/works"
            f"?filter=primary_location.source.id:{venue['source_id']}"
            f"&group_by=publication_year"
        )
        payload = get(url)
        for group in payload["group_by"]:
            # OpenAlex returns the year as a string key and can include an
            # "unknown" bucket. A record with no year cannot go on a time axis.
            if not group["key"].isdigit():
                continue
            rows.append((venue["key"], int(group["key"]), group["count"]))
        print(f"  {venue['key']:17s} {len(payload['group_by']):>3} years")
        time.sleep(PAUSE_SECONDS)

    rows.sort(key=lambda row: (row[0], row[1]))
    out = RECORDS / "yearly-counts.csv"
    with open(out, "w", encoding="utf-8", newline="") as handle:
        handle.write("venue,year,works\n")
        for venue_key, year, count in rows:
            handle.write(f"{venue_key},{year},{count}\n")
    print(f"wrote {out.relative_to(ROOT)} ({len(rows)} rows)")


# Ask for the fields the questions need and nothing else. A full work record is
# several kilobytes of abstract inverted index and location lists that no stage
# after this one reads; selecting cuts the transfer by roughly an order of
# magnitude and makes a re-fetch cheap enough to be worth doing.
WORK_FIELDS = ",".join([
    "id",
    "doi",
    "title",
    "publication_year",
    "type",
    "cited_by_count",
    "authorships",
    "open_access",
    "topics",
    "primary_location",
])


def fetch_works(venues, since):
    """Paged records, one file per venue and year.

    Cursor paging rather than page numbers: OpenAlex caps deep page-number
    access, and a cursor survives the result set changing under a long run.
    """
    for venue in venues:
        target = RESPONSES / venue["key"]
        target.mkdir(parents=True, exist_ok=True)
        for year in range(since, 2027):
            path = target / f"{year}.jsonl"
            if path.exists():
                continue  # already fetched; delete the file to refetch it
            cursor, written = "*", 0
            with open(path, "w", encoding="utf-8") as handle:
                while cursor:
                    url = (
                        f"{API}/works"
                        f"?filter=primary_location.source.id:{venue['source_id']},"
                        f"publication_year:{year}"
                        f"&select={WORK_FIELDS}"
                        f"&per-page=200&cursor={urllib.parse.quote(cursor)}"
                    )
                    payload = get(url)
                    for work in payload["results"]:
                        handle.write(json.dumps(work, ensure_ascii=False) + "\n")
                        written += 1
                    cursor = payload["meta"].get("next_cursor")
                    time.sleep(PAUSE_SECONDS)
            if written == 0:
                path.unlink()  # an empty year is not a fact worth storing
            else:
                print(f"  {venue['key']:17s} {year}  {written:>5} works")


def fetch_crossref(venues, since):
    """The same question asked of a second index, by ISSN.

    Crossref is the registration agency the publishers deposit with, so it is
    an independent view rather than a copy of the same pipeline: a record exists
    there because a publisher created a DOI for it. Comparing the two is the
    only way to tell a gap in one index from a fact about a venue.

    Counts only. Pulling the records would double the storage to answer a
    question the counts already answer.
    """
    RECORDS.mkdir(exist_ok=True)
    rows = []
    for venue in venues:
        issn = venue.get("issn")
        if not issn:
            continue
        for year in range(since, LAST_YEAR + 1):
            url = (
                f"{CROSSREF}/journals/{issn}/works"
                f"?filter=from-pub-date:{year}-01-01,until-pub-date:{year}-12-31"
                f"&rows=0"
            )
            try:
                payload = get(url)
            except Exception as error:          # noqa: BLE001 - reported, not raised
                print(f"  {venue['key']:17s} {year}  unavailable: {type(error).__name__}")
                continue
            rows.append((venue["key"], issn, year, payload["message"]["total-results"]))
            time.sleep(PAUSE_SECONDS)
        print(f"  {venue['key']:17s} done")

    out = RECORDS / "crossref-counts.csv"
    with open(out, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["venue", "issn", "year", "works"])
        writer.writerows(sorted(rows))
    print(f"wrote {out.relative_to(ROOT)} ({len(rows)} rows)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--counts", action="store_true", help="works per year, one request per venue")
    parser.add_argument("--crossref", action="store_true", help="the same counts from Crossref, by ISSN")
    parser.add_argument("--works", action="store_true", help="full records, paged")
    parser.add_argument("--since", type=int, default=2015, help="first year for --works (default 2015)")
    args = parser.parse_args()

    if not (args.counts or args.works or args.crossref):
        parser.print_help()
        return 1

    venues = load_venues()
    if args.counts:
        print("counts:")
        fetch_counts(venues)
    if args.crossref:
        print(f"crossref, {args.since} onward:")
        fetch_crossref(venues, args.since)
    if args.works:
        print(f"works, {args.since} onward:")
        fetch_works(venues, args.since)
    return 0


if __name__ == "__main__":
    sys.exit(main())
