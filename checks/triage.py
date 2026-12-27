"""Reconstruct failed checks and recoveries from a synthetic service log."""
import csv
from datetime import datetime, timezone
from pathlib import Path
import sys


def analyze(stream):
    """Return one row per observed outage, in order of first failure."""
    reader = csv.DictReader(stream)
    if reader.fieldnames != ["time", "host", "check", "result"]:
        raise ValueError("expected time,host,check,result")
    active = {}
    events = []
    previous = None
    for row in reader:
        line = reader.line_num
        if None in row or not all(value and value.strip() for value in row.values()):
            raise ValueError(f"line {line}: missing or extra fields")
        try:
            when = datetime.fromisoformat(row["time"])
        except ValueError as exc:
            raise ValueError(f"line {line}: invalid timestamp") from exc
        if when.tzinfo is None or when.microsecond:
            raise ValueError(f"line {line}: expected whole seconds and a UTC offset")
        when = when.astimezone(timezone.utc)
        if previous and when < previous:
            raise ValueError(f"line {line}: timestamps out of order")
        previous = when
        key = (row["host"], row["check"])
        if row["result"] == "FAIL":
            if key not in active:
                event = [*key, when, 0, None]
                active[key] = event
                events.append(event)
            active[key][3] += 1
        elif row["result"] == "OK":
            if key in active:
                active.pop(key)[4] = when
        else:
            raise ValueError(f"line {line}: expected OK or FAIL")
    return events


def report(events):
    yield "HOST CHECK FIRST_FAILURE_UTC FAILURES RECOVERY_INTERVAL"
    for host, check, start, failures, end in events:
        interval = f"{int((end - start).total_seconds())}s" if end else "OPEN"
        stamp = start.strftime("%Y-%m-%dT%H:%M:%SZ")
        yield f"{host} {check} {stamp} {failures} {interval}"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 triage.py checks.csv")
    try:
        with Path(sys.argv[1]).open(encoding="utf-8", newline="") as source:
            print(*report(analyze(source)), sep="\n")
    except (OSError, ValueError, csv.Error) as error:
        sys.exit(f"triage: {error}")
