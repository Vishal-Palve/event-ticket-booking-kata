"""Local operator commands. Run from the repository root."""
import argparse
import os
from datetime import UTC, datetime, timedelta
from .store import connection, initialize


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo")
    commands.add_parser("promote").add_argument("email")
    args = parser.parse_args()
    path = os.environ.get("DOORLIST_DB", "doorlist.sqlite")
    initialize(path)
    with connection(path, write=True) as db:
        if args.command == "promote":
            changed = db.execute("UPDATE users SET role='admin' WHERE email=?",
                                 (args.email.strip().lower(),)).rowcount
            if not changed:
                parser.exit(1, "Register this email first.\n")
            return
        examples = [
            ("FM-01", "Frequency Shift", "The Mills, Pune", "Concert", 65000, 48),
            ("ST-02", "Objects in Motion", "Design Barn, Pune", "Conference", 45000, 32),
            ("TH-03", "The Quiet Hours", "Black Box, Pune", "Theatre", 35000, 18),
            ("SP-04", "City Run Club", "Riverfront, Pune", "Sports", 20000, 0)]
        for offset, (code, name, venue, category, price, seats) in enumerate(examples, 1):
            starts = (datetime.now(UTC) + timedelta(days=offset*3)).replace(hour=13, minute=0, second=0, microsecond=0)
            db.execute("""INSERT INTO events(code,name,venue,category,starts_at,price_paise,seats)
                VALUES (?,?,?,?,?,?,?) ON CONFLICT(code) DO NOTHING""",
                (code, name, venue, category, starts.isoformat(), price, seats))


if __name__ == "__main__":
    main()
