"""Command-line entry point for the wheel inventory check."""

import argparse
import json
from pathlib import Path
from zipfile import BadZipFile

from . import check


def main():
    parser = argparse.ArgumentParser(description="Find documented python -m entries in one wheel.")
    parser.add_argument("--readme", type=Path, required=True)
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--package", action="append", required=True, help="owned top-level import name; repeatable")
    args = parser.parse_args()
    try:
        report = check(args.readme, args.wheel, args.package)
    except (OSError, ValueError, BadZipFile) as exc:
        print(json.dumps({"error": str(exc)}))
        return 2
    print(json.dumps(report, indent=2))
    if report["counts"]["missing"]:
        return 1
    if report["counts"]["unknown"] or not report["findings"]:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
