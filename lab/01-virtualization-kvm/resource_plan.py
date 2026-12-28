"""Validate resource-conscious, read-only guest profiles."""
import argparse
import json
from pathlib import Path

DEFAULT = Path(__file__).with_name('resource-plan.json')


def load_plan(path=DEFAULT):
    plan = json.loads(path.read_text(encoding='utf-8'))
    guests = plan['guests']
    if plan['host_memory_gib'] <= plan['host_reserve_gib']:
        raise ValueError('host reserve must leave usable memory')
    for name, guest in guests.items():
        if guest['vcpus'] < 1 or guest['memory_gib'] < 1 or guest['disk_gib'] < 1:
            raise ValueError(f'invalid resource values for {name}')
    usable = plan['host_memory_gib'] - plan['host_reserve_gib']
    for profile, names in plan['profiles'].items():
        if len(names) != len(set(names)) or any(name not in guests for name in names):
            raise ValueError(f'invalid guest reference in {profile}')
        memory = sum(guests[name]['memory_gib'] for name in names)
        if memory > usable:
            raise ValueError(f'{profile} exceeds host headroom: {memory} GiB')
    return plan


def profile_summary(plan):
    return {
        profile: {
            'guests': names,
            'memory_gib': sum(plan['guests'][name]['memory_gib'] for name in names),
            'disk_ceiling_gib': sum(plan['guests'][name]['disk_gib'] for name in names),
        }
        for profile, names in plan['profiles'].items()
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, default=DEFAULT)
    args = parser.parse_args()
    plan = load_plan(args.plan)
    for profile, summary in profile_summary(plan).items():
        print(f'{profile}: {summary["memory_gib"]} GiB RAM, {summary["disk_ceiling_gib"]} GiB disk, {len(summary["guests"])} guests')


if __name__ == '__main__':
    main()
