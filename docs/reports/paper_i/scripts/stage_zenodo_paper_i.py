#!/usr/bin/env python3
"""Stage the Zenodo dataset deposit of Paper I: the 64 full-run shards and Supplementary Material S1.

The 64 full-run shard.npz files (254.31 MiB) are not in git (PI WP5 size rule, 2026-12-28); their
SHA-256 values are, in experiments/exp_i/full/NPZ_SHA256_MANIFEST.csv. This script:

1. checks that every shard of the manifest exists with the recorded size and SHA-256, and that no
   shard.npz of experiments/exp_i/full/ is missing from the manifest;
2. checks that the files it copies from git (manifest, meta.json, HOST.md, S1, deposit README)
   have no uncommitted change, so the deposit matches a commit;
3. writes, in docs/reports/paper_i/zenodo/staging/ (ignored by git):
   - paper_i_full_shards.zip: the shards, their meta.json files, HOST.md and the manifest, at their
     repository paths, stored without compression (the .npz files are already compressed), in sorted
     order with a fixed timestamp;
   - NPZ_SHA256_MANIFEST.csv, paper_i_supplement_S1.pdf, paper_i_supplement_S1.docx, README.md;
   - SHA256SUMS.txt for the files above, with the commit they were staged from.

Tracked files are read from the commit (git blobs), not from the working tree, so their bytes do
not depend on the line-ending settings of the clone: the same commit and the same shards always give
the same zip bytes.

It uploads nothing. The author uploads the staging folder (docs/reports/paper_i/zenodo/RELEASE.md).

    python docs/reports/paper_i/scripts/stage_zenodo_paper_i.py [--check]

--check verifies the shards and the clean state only, and writes nothing.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
FULL = ROOT / "experiments" / "exp_i" / "full"
MANIFEST = FULL / "NPZ_SHA256_MANIFEST.csv"
PAPER_I = ROOT / "docs" / "reports" / "paper_i"
ZENODO = PAPER_I / "zenodo"
STAGING = ZENODO / "staging"
DEPOSIT_README = ZENODO / "README_DEPOSIT.md"
S1 = [PAPER_I / "submission" / "paper_i_supplement_S1.pdf",
      PAPER_I / "submission" / "paper_i_supplement_S1.docx"]
ZIP_NAME = "paper_i_full_shards.zip"
EXPECTED_SHARDS = 64
FIXED_TIME = (2026, 12, 31, 0, 0, 0)


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True,
                          text=True).stdout.strip()


def committed(p: Path) -> bytes:
    """The bytes of a tracked file as committed at HEAD."""
    return subprocess.run(["git", "show", f"HEAD:{rel(p)}"], cwd=ROOT, check=True,
                          capture_output=True).stdout


def check_shards() -> tuple[list[Path], list[str]]:
    problems: list[str] = []
    with MANIFEST.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    shards: list[Path] = []
    for row in rows:
        p = ROOT / row["path"]
        if not p.is_file():
            problems.append(f"missing shard {row['path']}")
            continue
        if p.stat().st_size != int(row["bytes"]):
            problems.append(f"{row['path']}: {p.stat().st_size} bytes, manifest {row['bytes']}")
            continue
        if sha256(p) != row["sha256"]:
            problems.append(f"{row['path']}: SHA-256 differs from the manifest")
            continue
        shards.append(p)
    listed = {row["path"] for row in rows}
    extra = sorted(rel(p) for p in FULL.glob("*/*/shard.npz") if rel(p) not in listed)
    problems += [f"shard not in the manifest: {e}" for e in extra]
    if len(rows) != EXPECTED_SHARDS:
        problems.append(f"the manifest lists {len(rows)} shards, not {EXPECTED_SHARDS}")
    return sorted(shards), problems


def tracked_files(shards: list[Path]) -> list[Path]:
    """Files copied from git: the manifest, HOST.md, each shard's meta.json, S1 and the README."""
    metas = [p.with_name("meta.json") for p in shards]
    return [MANIFEST, FULL / "HOST.md", *metas, *S1, DEPOSIT_README]


def check_clean(files: list[Path]) -> list[str]:
    problems = []
    for p in files:
        if not p.is_file():
            problems.append(f"missing {rel(p)}")
            continue
        if git("ls-files", rel(p)) == "":
            problems.append(f"{rel(p)} is not tracked by git")
        elif git("status", "--porcelain", "--", rel(p)):
            problems.append(f"{rel(p)} has an uncommitted change")
    return problems


def write_zip(target: Path, shards: list[Path], tracked: list[Path]) -> None:
    """Shards from the disk (they are not in git), the other members from the commit."""
    members = {rel(p): p for p in shards} | {rel(p): p for p in tracked}
    shard_names = {rel(p) for p in shards}
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_STORED) as z:
        for name in sorted(members):
            info = zipfile.ZipInfo(name, date_time=FIXED_TIME)
            info.external_attr = 0o644 << 16
            with z.open(info, "w", force_zip64=True) as dst:
                if name in shard_names:
                    with members[name].open("rb") as src:
                        shutil.copyfileobj(src, dst, 1 << 20)
                else:
                    dst.write(committed(members[name]))


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="Verify only; write nothing.")
    args = parser.parse_args(argv)

    shards, problems = check_shards()
    files = tracked_files(shards)
    problems += check_clean(files)
    if problems:
        sys.exit("Paper I Zenodo staging stopped:\n" + "\n".join(f"- {p}" for p in problems))
    total = sum(p.stat().st_size for p in shards)
    print(f"OK: {len(shards)} shards match {rel(MANIFEST)} ({total / 2**20:.2f} MiB)")
    if args.check:
        return 0

    commit = git("rev-parse", "HEAD")
    if STAGING.exists():
        shutil.rmtree(STAGING)
    STAGING.mkdir(parents=True)
    write_zip(STAGING / ZIP_NAME, shards, [p for p in files if p.is_relative_to(FULL)])
    for p in [MANIFEST, *S1]:
        (STAGING / p.name).write_bytes(committed(p))
    (STAGING / "README.md").write_bytes(committed(DEPOSIT_README))

    with zipfile.ZipFile(STAGING / ZIP_NAME) as z:
        bad = z.testzip()
        if bad:
            sys.exit(f"the zip fails its CRC test at {bad}")
        n_members = len(z.namelist())

    deposit = sorted(p for p in STAGING.iterdir() if p.name != "SHA256SUMS.txt")
    lines = [f"# SHA-256 of the Paper I Zenodo deposit, staged from commit {commit}"]
    lines += [f"{sha256(p)}  {p.name}" for p in deposit]
    (STAGING / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"OK: staged {rel(STAGING)} from {commit[:9]} ({n_members} files in {ZIP_NAME})")
    for p in deposit + [STAGING / "SHA256SUMS.txt"]:
        print(f"  {p.stat().st_size / 2**20:9.2f} MiB  {p.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
