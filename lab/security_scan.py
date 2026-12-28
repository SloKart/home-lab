"""Scan reviewed source files for high-confidence accidental credentials."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATTERNS = (
    ("private-key-header", re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("literal-secret-assignment", re.compile(
        r"(?i)\b(?:password|passwd|secret|token|api[_ -]?key)\s*[:=]\s*['\"](?!<[^>]+>|REDACTED|PLACEHOLDER|example)[^'\"]+['\"]"
    )),
)
SKIP_PARTS = {".git", "artifacts", "__pycache__", ".venv"}


def candidates(root: Path = ROOT) -> list[Path]:
    return sorted(path for path in root.rglob("*")
                  if path.is_file() and not any(part in SKIP_PARTS for part in path.relative_to(root).parts))


def scan(paths: list[Path]) -> list[dict]:
    findings = []
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for line_number, line in enumerate(text.splitlines(), 1):
            for name, pattern in PATTERNS:
                if pattern.search(line):
                    findings.append({"path": str(path), "line": line_number, "pattern": name})
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--json", action="store_true", help="emit findings as JSON")
    args = parser.parse_args()
    findings = scan(candidates(args.root.resolve()))
    if args.json:
        print(json.dumps({"findings": findings, "result": "FAIL" if findings else "PASS"}, indent=2, sort_keys=True))
    elif findings:
        for finding in findings:
            print(f"{finding['path']}:{finding['line']}: {finding['pattern']}")
    else:
        print("PASS: no high-confidence credential patterns found")
    return int(bool(findings))


if __name__ == "__main__":
    raise SystemExit(main())
