#!/usr/bin/env python3
"""Fetch the public CS2680 course materials listed in course.json."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path, PurePosixPath
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "course.json"


def load_manifest() -> dict:
    with MANIFEST_PATH.open(encoding="utf-8") as source:
        return json.load(source)


def target_path(relative_path: str) -> Path:
    relative = PurePosixPath(relative_path)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"Unsafe output path in manifest: {relative_path}")
    target = ROOT.joinpath(*relative.parts).resolve()
    if ROOT.resolve() not in target.parents:
        raise ValueError(f"Output path escapes workspace: {relative_path}")
    return target


def fetch(asset: dict, force: bool) -> tuple[str, str]:
    destination = target_path(asset["path"])
    if destination.exists() and destination.stat().st_size and not force:
        return "kept", hashlib.sha256(destination.read_bytes()).hexdigest()

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".download")
    curl = shutil.which("curl")
    if curl:
        result = subprocess.run(
            [
                curl, "--fail", "--location", "--silent", "--show-error",
                "--connect-timeout", "15", "--max-time", "600",
                "--retry", "1", "--retry-delay", "1",
                "--continue-at", "-",
                "--user-agent", "CS2680-local-course-pack/1.0",
                "--output", str(temporary), asset["url"],
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode:
            if temporary.exists() and temporary.stat().st_size == 0:
                temporary.unlink()
            return "failed", result.stderr.strip() or f"curl exited {result.returncode}"
        data = temporary.read_bytes()
    else:
        request = Request(
            asset["url"],
            headers={"User-Agent": "CS2680-local-course-pack/1.0"},
        )
        try:
            with urlopen(request, timeout=45) as response:
                data = response.read()
        except (HTTPError, URLError, TimeoutError, OSError) as error:
            return "failed", str(error)

    if not data:
        temporary.unlink(missing_ok=True)
        return "failed", "empty response"
    if asset["kind"] == "pdf" and not data.startswith(b"%PDF-"):
        temporary.unlink(missing_ok=True)
        return "failed", "response is not a PDF (possibly an access or error page)"
    if asset["kind"] == "archive" and not data.startswith(b"\x1f\x8b"):
        temporary.unlink(missing_ok=True)
        return "failed", "response is not a gzip archive (possibly an access or error page)"

    if curl:
        temporary.replace(destination)
    else:
        destination.write_bytes(data)
    return "saved", hashlib.sha256(data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--category", choices=("course", "assignments", "slides", "readings"))
    parser.add_argument("--workers", type=int, default=4, help="parallel downloads (default: 4)")
    parser.add_argument("--force", action="store_true", help="replace existing files")
    parser.add_argument("--skip-external", action="store_true", help="fetch only cs2680.com-hosted assets")
    parser.add_argument("--check", action="store_true", help="list missing local files without fetching")
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be at least 1")

    assets = load_manifest()["assets"]
    selected = [
        asset for asset in assets
        if asset["kind"] != "link"
        and (args.category is None or asset["category"] == args.category)
        and (not args.skip_external or asset["url"].startswith("https://cs2680.com/"))
    ]

    failures = 0
    missing = 0
    if args.check:
        for asset in selected:
            destination = target_path(asset["path"])
            if not destination.is_file() or destination.stat().st_size == 0:
                print(f"MISSING  {asset['path']}  <- {asset['url']}")
                missing += 1
            else:
                print(f"OK       {asset['path']}")
    else:
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            tasks = {executor.submit(fetch, asset, args.force): asset for asset in selected}
            for task in as_completed(tasks):
                asset = tasks[task]
                try:
                    status, detail = task.result()
                except Exception as error:
                    status, detail = "failed", str(error)
                failures += status == "failed"
                print(f"{status.upper():8} {asset['path']}" + (f" ({detail})" if status == "failed" else ""), flush=True)

    if args.check:
        print(f"\n{missing} of {len(selected)} selected files missing.")
        return 1 if missing else 0
    print(f"\n{failures} of {len(selected)} selected downloads failed.")
    if failures:
        print("Review access restrictions or retry on a network that can reach the listed sources.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
