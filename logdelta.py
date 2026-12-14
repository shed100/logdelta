"""Compare event frequencies in two text logs. Requires Python 3.8+."""
import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

SGR = re.compile(r"\x1b\[[0-9;:]*m")
BRIEF = re.compile(r"^([VDIWEFA])/([^:()\r\n]*?[^:()\s])\s*\(\s*\d+\):\s*")

# Require matching brackets around ISO timestamps when an opening '[' is present.
PREFIX = re.compile(
    r"^(?:"
    r"(?:\d{4}-)?\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d+\s+\d+\s+\d+\s+(?=[VDIWEFA]\s)"
    r"|(?P<bracket>\[)?\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?"
    r"(?:Z|[+-]\d{2}:?\d{2})?(?(bracket)\])\s+"
    r"|\[\s*\d+\.\d+\]\s*"
    r")"
)


def normalize(event):
    """Keep the level, tag and message while ignoring display metadata."""
    event = SGR.sub("", event).strip()
    event = PREFIX.sub("", event)
    return BRIEF.sub(r"\1 \2: ", event).rstrip()


def frequencies(path, pattern, raw):
    counts = Counter()
    with path.open(encoding="utf-8-sig", errors="replace") as stream:
        for line in stream:
            event = line.rstrip("\r\n")
            if not raw:
                event = normalize(event)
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
    parser.add_argument("--raw", action="store_true", help="keep prefixes, colors and spacing")
    parser.add_argument("--json", action="store_true", help="print a JSON array")
    parser.add_argument("--fail-on-increase", action="store_true",
                        help="exit 1 if any matching event becomes more frequent")
    args = parser.parse_args()
    try:
        pattern = re.compile(args.match, re.I) if args.match else None
    except (re.error, OverflowError, RecursionError) as error:
        parser.error(f"invalid --match expression: {error}")
    try:
        rows = compare(frequencies(args.before, pattern, args.raw),
                       frequencies(args.after, pattern, args.raw))
    except OSError as error:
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
    # Windows pipes can otherwise encode reports using a legacy code page.
    if not sys.stdout.isatty() and not os.environ.get("PYTHONIOENCODING"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
