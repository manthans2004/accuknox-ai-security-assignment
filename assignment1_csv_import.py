"""Assignment 1, Q3: read users from a CSV file into a SQLite database.

CSV format (header required):  name,email
Rows with a missing name or an email without '@' are skipped and reported.
Email is UNIQUE, so re-running the import never creates duplicates.
All inserts use parameterised queries (no string-built SQL).
"""
import argparse
import csv
import sqlite3
import sys


def read_users(csv_path):
    valid, skipped = [], []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None or \
                {h.strip().lower() for h in reader.fieldnames} < {"name", "email"}:
            raise ValueError("CSV must have a header row: name,email")
        for line_no, row in enumerate(reader, start=2):
            name = (row.get("name") or "").strip()
            email = (row.get("email") or "").strip().lower()
            if not name or "@" not in email or "." not in email.split("@")[-1]:
                skipped.append((line_no, row))
                continue
            valid.append((name, email))
    return valid, skipped


def import_users(users, db_path):
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE
            )""")
        before = conn.total_changes
        conn.executemany(
            "INSERT OR IGNORE INTO users (name, email) VALUES (?, ?)", users)
        conn.commit()
        inserted = conn.total_changes - before
        total = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        return inserted, total
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", default="data/users.csv")
    parser.add_argument("--db", default="users.db")
    args = parser.parse_args()

    try:
        users, skipped = read_users(args.csv)
    except (OSError, ValueError) as exc:
        print(f"Could not read CSV: {exc}", file=sys.stderr)
        raise SystemExit(1)

    inserted, total = import_users(users, args.db)
    print(f"Read {len(users) + len(skipped)} rows from {args.csv}")
    print(f"Inserted {inserted} new users into {args.db} "
          f"({len(users) - inserted} duplicates ignored, "
          f"{len(skipped)} invalid rows skipped).")
    for line_no, row in skipped:
        print(f"  skipped line {line_no}: {row}")
    print(f"Total users in database: {total}")


if __name__ == "__main__":
    main()
