"""Assignment 1, Q1: fetch books from a REST API, store in SQLite, display.

API used: Open Library search (free, no key)
  https://openlibrary.org/search.json?q=python&limit=10
Each result has title, author_name (list) and first_publish_year.

Assumption documented: if the network/API is unavailable, a small built-in
sample list is used so the script still runs end-to-end offline. The source
used is printed, so a reviewer can tell live data from sample data.
"""
import argparse
import json
import sqlite3
import sys
import urllib.request

API_URL = "https://openlibrary.org/search.json?q={query}&limit={limit}"

SAMPLE_BOOKS = [
    {"title": "Python Crash Course", "author": "Eric Matthes", "year": 2019},
    {"title": "Clean Code", "author": "Robert C. Martin", "year": 2008},
    {"title": "Designing Data-Intensive Applications",
     "author": "Martin Kleppmann", "year": 2017},
]


def fetch_books(query="python", limit=10, timeout=10):
    """Return (books, source). Books are dicts: title, author, year."""
    url = API_URL.format(query=urllib.request.quote(query), limit=limit)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "accuknox-assignment/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # network down, API error, bad JSON
        print(f"API fetch failed ({exc}); using sample data.", file=sys.stderr)
        return list(SAMPLE_BOOKS), "sample (offline fallback)"

    books = []
    for doc in payload.get("docs", []):
        title = (doc.get("title") or "").strip()
        if not title:
            continue
        authors = doc.get("author_name") or ["Unknown"]
        books.append({
            "title": title,
            "author": ", ".join(authors),
            "year": doc.get("first_publish_year"),
        })
    if not books:
        return list(SAMPLE_BOOKS), "sample (API returned no books)"
    return books, f"Open Library API ({url})"


def save_books(books, db_path):
    """Insert books into SQLite. Same title+author is stored only once."""
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                publication_year INTEGER,
                UNIQUE(title, author)
            )""")
        before = conn.total_changes
        conn.executemany(
            "INSERT OR IGNORE INTO books (title, author, publication_year)"
            " VALUES (?, ?, ?)",
            [(b["title"], b["author"], b["year"]) for b in books],
        )
        conn.commit()
        return conn.total_changes - before
    finally:
        conn.close()


def display_books(db_path):
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT title, author, publication_year FROM books"
            " ORDER BY publication_year IS NULL, publication_year, title"
        ).fetchall()
    finally:
        conn.close()
    print(f"\n{'Title':<55} {'Author':<35} Year")
    print("-" * 100)
    for title, author, year in rows:
        print(f"{title[:54]:<55} {author[:34]:<35} {year or '-'}")
    print(f"\nTotal books in database: {len(rows)}")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", default="python", help="search term")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--db", default="books.db")
    args = parser.parse_args()

    books, source = fetch_books(args.query, args.limit)
    print(f"Source: {source}")
    print(f"Fetched {len(books)} books.")
    inserted = save_books(books, args.db)
    print(f"Inserted {inserted} new rows into {args.db} "
          f"({len(books) - inserted} already present).")
    display_books(args.db)


if __name__ == "__main__":
    main()
