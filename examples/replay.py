"""Replay pinned public README/wheel comparisons without installing either package."""

import argparse
import hashlib
import json
import subprocess
import sys
import urllib.request
from pathlib import Path
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
LIMIT = 5 * 1024 * 1024


def artifact(record, name, folder, offline):
    path = folder / name
    if path.exists():
        with path.open("rb") as stream:
            data = stream.read(LIMIT + 1)
    elif offline:
        raise ValueError(f"Offline cache is missing {path.name}")
    else:
        with urllib.request.urlopen(record["url"], timeout=30) as response:
            data = response.read(LIMIT + 1)
    if len(data) > LIMIT or hashlib.sha256(data).hexdigest() != record["sha256"]:
        raise ValueError(f"Size or SHA-256 check failed for {path.name}")
    if not path.exists():
        path.write_bytes(data)
    return path


def replay(folder, offline):
    folder.mkdir(parents=True, exist_ok=True)
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    for case in cases:
        readme = artifact(case["readme"], case["package"] + "-README.md", folder, offline)
        wheel = artifact(case["wheel"], case["wheel"]["url"].rsplit("/", 1)[1], folder, offline)
        result = subprocess.run(
            [sys.executable, "-m", "readme_wheel_check", "--readme", str(readme),
             "--wheel", str(wheel), "--package", case["package"]],
            cwd=HERE.parent, capture_output=True, text=True, check=False,
        )
        if result.returncode != case["exit_code"]:
            raise ValueError(f"{case['package']} returned {result.returncode}: {result.stderr} {result.stdout}")
        report = json.loads(result.stdout)
        expected = {key: case[key] for key in ("module", "line", "status", "path")}
        if expected not in report["findings"]:
            raise ValueError(f"Expected {expected}: {report}")
        print(f"{case['package']} {case['version']}: line {case['line']}, {case['module']} {case['status']}, exit {result.returncode}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="Reuse verified copies in this directory")
    parser.add_argument("--offline", action="store_true", help="Read cached artifacts without fetching")
    args = parser.parse_args()
    if args.offline and not args.cache:
        parser.error("--offline requires --cache")
    if args.cache:
        replay(args.cache.resolve(), args.offline)
    else:
        with TemporaryDirectory() as temp:
            replay(Path(temp), False)
