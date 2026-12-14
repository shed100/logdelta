"""Compare event frequencies in two text logs. Requires Python 3.8+."""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

# Remove time and process metadata, retaining log level, tag, and message.
PREFIX = re.compile(
    r"^\s*(?:"
    r"(?:\d{4}-)?\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d+\s+\d+\s+\d+\s+(?=[VDIWEFA]\s)"
    r"|\[?\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?"
    r"(?:Z|[+-]\d{2}:?\d{2})?\]?\s+"
    r"|\[\s*\d+\.\d+\]\s*"
    r")"
)


def frequencies(path, pattern, raw):
    counts = Counter()
    with path.open(encoding="utf-8-sig", errors="replace") as stream:
        for line in stream:
            event = line.rstrip("\r\n")
            if not raw:
                event = PREFIX.sub("", event).strip()
            if event.strip() and (pattern is None or pattern.search(event)):
                counts[event] += 1
    return counts


def compare(before, after):
    rows = []
    for event in before.keys() | after.keys():
        old, new = before[event], after[event]
        if old != new:
            rows.append(dict(event=event, before=old, after=new, delta=new-old))
    return sorted(rows, key=lambda row: (-row["delta"], row["event"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path, help="baseline log")
    parser.add_argument("after", type=Path, help="new log")
    parser.add_argument("--match", help="case-insensitive regular expression for events")
    parser.add_argument("--raw", action="store_true", help="keep timestamps and spacing")
    parser.add_argument("--json", action="store_true", help="print a JSON array")
    parser.add_argument("--fail-on-increase", action="store_true",
                        help="exit 1 if any matching event becomes more frequent")
    args = parser.parse_args()
    try:
        pattern = re.compile(args.match, re.I) if args.match else None
        rows = compare(frequencies(args.before, pattern, args.raw),
                       frequencies(args.after, pattern, args.raw))
    except (OSError, re.error) as error:
        parser.error(str(error))

    if args.json:
        print(json.dumps(rows, indent=2))
    elif rows:
        print("  BEFORE    AFTER    DELTA  EVENT")
        for row in rows:
            print("{before:8} {after:8} {delta:+8}  {event}".format(**row))
    else:
        print("No changes in matching event counts.")
    return int(args.fail_on_increase and any(row["delta"] > 0 for row in rows))


if __name__ == "__main__":
    sys.exit(main())
