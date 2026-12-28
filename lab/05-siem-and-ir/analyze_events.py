"""Summarize sanitized Windows event fixtures without a live collector."""
import argparse
import csv
from collections import Counter
from datetime import datetime
from pathlib import Path

DEFAULT = Path(__file__).parent / 'events.csv'
SUPPORTED = {4624, 4625, 4740, 4720, 4724, 4725, 4728, 4729, 4732, 4739, 4719, 1102, 4663, 4688, 4104}


def read_events(path=DEFAULT):
    with path.open(newline='', encoding='utf-8') as handle:
        rows = list(csv.DictReader(handle))
    required = {'EventTimeUtc', 'Source', 'EventId', 'Subject', 'Target', 'Action', 'Result', 'Details'}
    if not rows or any(set(row) != required for row in rows):
        raise ValueError('event fixture has an invalid schema')
    for row in rows:
        datetime.fromisoformat(row['EventTimeUtc'].replace('Z', '+00:00'))
        if int(row['EventId']) not in SUPPORTED:
            raise ValueError(f'unsupported event ID {row["EventId"]}')
    return rows


def summarize(rows):
    return {
        'events': len(rows),
        'sources': dict(Counter(row['Source'] for row in rows)),
        'event_ids': dict(sorted(Counter(row['EventId'] for row in rows).items())),
        'failures': sum(row['Result'] == 'Failure' for row in rows),
        'high_signal': sum(int(row['EventId']) in {4740, 4725, 1102, 4719} for row in rows),
    }


def high_signal_events(rows):
    """Return events that deserve analyst review before routine events."""
    return [row for row in rows if int(row['EventId']) in {4740, 4724, 4725, 4728, 4729, 4719, 1102, 4663}]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('events', nargs='?', type=Path, default=DEFAULT)
    parser.add_argument('--high-signal', action='store_true', help='print a compact review timeline')
    args = parser.parse_args()
    rows = read_events(args.events)
    summary = summarize(rows)
    for key, value in summary.items():
        print(f'{key}: {value}')
    if args.high_signal:
        print('high-signal timeline:')
        for row in high_signal_events(rows):
            print(f"{row['EventTimeUtc']} {row['Source']} {row['EventId']} {row['Subject']} -> {row['Target']} | {row['Action']} | {row['Result']}")


if __name__ == '__main__':
    main()
