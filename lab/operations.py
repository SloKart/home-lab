"""Validate and summarize the synthetic service desk and asset records."""
import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).parent
COMPANY = ROOT / '03-windows-ad-gpo' / 'company' / 'STAFF.CSV'
TICKETS = ROOT / '09-operations' / 'tickets.csv'
ASSETS = ROOT / '10-assets' / 'assets.csv'

TICKET_FIELDS = {'Ticket', 'Requester', 'Department', 'Asset', 'Category', 'Priority', 'Impact', 'Urgency', 'Symptoms', 'DiagnosticSteps', 'Findings', 'Resolution', 'Validation', 'UserCommunication', 'EscalationCriteria', 'ClosureNotes'}
ASSET_FIELDS = {'AssetTag', 'DeviceType', 'Manufacturer', 'Model', 'Serial', 'AssignedSam', 'Department', 'Location', 'OperatingSystem', 'Status', 'AcquisitionDate', 'WarrantyExpiration', 'ReplacementDate', 'LifecycleState'}


def read_csv(path):
    with path.open(newline='', encoding='utf-8') as handle:
        return list(csv.DictReader(handle))


def validate(tickets_path=TICKETS, assets_path=ASSETS):
    staff = read_csv(COMPANY)
    tickets = read_csv(tickets_path)
    assets = read_csv(assets_path)
    staff_by_sam = {row['Sam']: row for row in staff}
    assets_by_tag = {row['AssetTag']: row for row in assets}
    if len(staff_by_sam) != len(staff):
        raise ValueError('duplicate staff identity')
    if len(assets_by_tag) != len(assets):
        raise ValueError('duplicate asset tag')
    if not tickets or len(tickets) < 20:
        raise ValueError('ticket set must contain at least 20 records')
    for row in tickets:
        if set(row) != TICKET_FIELDS or any(not row[field].strip() for field in TICKET_FIELDS):
            raise ValueError(f'incomplete ticket: {row.get("Ticket")}')
        if row['Requester'] not in staff_by_sam or row['Asset'] not in assets_by_tag:
            raise ValueError(f'ticket references unknown identity or asset: {row["Ticket"]}')
        if row['Department'] != staff_by_sam[row['Requester']]['Dept']:
            raise ValueError(f'ticket department mismatch: {row["Ticket"]}')
    for row in assets:
        if set(row) != ASSET_FIELDS or not row['Serial'].startswith('SYN-'):
            raise ValueError(f'invalid asset: {row.get("AssetTag")}')
        if row['AssignedSam'] and row['AssignedSam'] not in staff_by_sam:
            raise ValueError(f'asset references unknown user: {row["AssetTag"]}')
        if row['AssignedSam'] and row['Department'] != staff_by_sam[row['AssignedSam']]['Dept']:
            raise ValueError(f'asset department mismatch: {row["AssetTag"]}')
    return {'staff': len(staff), 'tickets': len(tickets), 'assets': len(assets), 'assigned_assets': sum(bool(row['AssignedSam']) for row in assets)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tickets', type=Path, default=TICKETS)
    parser.add_argument('--assets', type=Path, default=ASSETS)
    args = parser.parse_args()
    summary = validate(args.tickets, args.assets)
    print('Validated synthetic operations records:', ', '.join(f'{key}={value}' for key, value in summary.items()))


if __name__ == '__main__':
    main()
