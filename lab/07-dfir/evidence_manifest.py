"""Create a deterministic SHA-256 manifest without modifying evidence."""
import argparse
import hashlib
from pathlib import Path


def manifest(root):
    root = root.resolve()
    if not root.is_dir():
        raise ValueError('evidence root must be a directory')
    records = []
    for path in sorted(root.rglob('*')):
        if not path.is_file() or path.is_symlink():
            continue
        digest = hashlib.sha256()
        with path.open('rb') as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b''):
                digest.update(chunk)
        records.append(f'{digest.hexdigest()}  {path.relative_to(root).as_posix()}  {path.stat().st_size}')
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('-o', '--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.output.resolve()
    if output == root or root in output.parents:
        raise SystemExit('manifest output must be outside the evidence root')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text('\n'.join(manifest(root)) + '\n', encoding='ascii')
    print(f'Wrote {len(manifest(root))} records to {output}')


if __name__ == '__main__':
    main()
