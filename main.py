#!/usr/bin/env python3
"""Recovery lab helper for safe, repeatable deletion/retrieval exercises.

This script does NOT recover files itself. It prepares realistic test data,
simulates accidental deletion, and verifies recovered files after using tools
like Recuva/TestDisk.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import shutil
import string
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class SampleSpec:
    relative_path: str
    kind: str
    size: int


DEFAULT_SPECS = [
    SampleSpec("docs/notes.txt", "text", 4096),
    SampleSpec("docs/todo.md", "text", 2048),
    SampleSpec("datasets/grades.csv", "csv", 4096),
    SampleSpec("datasets/users.json", "json", 3072),
    SampleSpec("media/image.bin", "binary", 10240),
    SampleSpec("media/archive.bin", "binary", 20480),
]


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def random_text(size: int) -> str:
    alphabet = string.ascii_letters + string.digits + " \n"
    return "".join(random.choice(alphabet) for _ in range(size))


def write_sample(path: Path, spec: SampleSpec) -> None:
    ensure_parent(path)
    if spec.kind == "text":
        path.write_text(random_text(spec.size), encoding="utf-8")
    elif spec.kind == "csv":
        rows = ["id,name,score"]
        for i in range(1, 61):
            rows.append(f"{i},Student{i},{random.randint(40, 100)}")
        content = "\n".join(rows)
        path.write_text(content[: spec.size] if len(content) > spec.size else content, encoding="utf-8")
    elif spec.kind == "json":
        payload = {
            "lab": "lost-data-retrieval",
            "records": [
                {"id": i, "active": bool(i % 2), "value": random.randint(1, 9999)}
                for i in range(1, 50)
            ],
        }
        blob = json.dumps(payload, indent=2)
        path.write_text(blob[: spec.size] if len(blob) > spec.size else blob, encoding="utf-8")
    else:
        path.write_bytes(os.urandom(spec.size))


def iter_files(root: Path) -> Iterable[Path]:
    for p in root.rglob("*"):
        if p.is_file():
            yield p


def write_manifest(data_root: Path, manifest_path: Path) -> None:
    ensure_parent(manifest_path)
    with manifest_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["relative_path", "sha256", "size_bytes"])
        for file_path in sorted(iter_files(data_root)):
            rel = file_path.relative_to(data_root).as_posix()
            writer.writerow([rel, sha256_of(file_path), file_path.stat().st_size])


def read_manifest(manifest_path: Path) -> dict[str, tuple[str, int]]:
    records: dict[str, tuple[str, int]] = {}
    with manifest_path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            records[row["relative_path"]] = (row["sha256"], int(row["size_bytes"]))
    return records


def cmd_init(args: argparse.Namespace) -> None:
    root = Path(args.lab_root).resolve()
    source = root / "source_files"
    artifacts = root / "artifacts"

    if root.exists() and args.force:
        shutil.rmtree(root)

    source.mkdir(parents=True, exist_ok=True)
    artifacts.mkdir(parents=True, exist_ok=True)

    for spec in DEFAULT_SPECS:
        write_sample(source / spec.relative_path, spec)

    manifest = artifacts / "manifest_before_delete.csv"
    write_manifest(source, manifest)
    print(f"[OK] Lab initialized at: {root}")
    print(f"[OK] Seed files: {source}")
    print(f"[OK] Manifest: {manifest}")


def cmd_prepare(args: argparse.Namespace) -> None:
    root = Path(args.lab_root).resolve()
    source = root / "source_files"
    scenario = root / f"scenario_{args.filesystem.lower()}"
    data = scenario / "data"

    if not source.exists():
        raise FileNotFoundError("Run 'init' first to generate source files.")

    if scenario.exists() and args.force:
        shutil.rmtree(scenario)

    shutil.copytree(source, data, dirs_exist_ok=True)
    write_manifest(data, scenario / "manifest_before_delete.csv")
    print(f"[OK] Scenario prepared: {scenario}")


def cmd_delete(args: argparse.Namespace) -> None:
    root = Path(args.lab_root).resolve()
    data = root / f"scenario_{args.filesystem.lower()}" / "data"
    log_path = root / "artifacts" / f"delete_log_{args.filesystem.lower()}.txt"

    if not data.exists():
        raise FileNotFoundError("Run 'prepare' for the selected filesystem first.")

    files = sorted(iter_files(data))
    if not files:
        raise RuntimeError("No files found to delete.")

    delete_count = min(args.count, len(files))
    targets = random.sample(files, delete_count)

    ensure_parent(log_path)
    with log_path.open("w", encoding="utf-8") as f:
        for target in targets:
            rel = target.relative_to(data).as_posix()
            f.write(rel + "\n")
            target.unlink()

    print(f"[OK] Deleted {delete_count} file(s) from {data}")
    print(f"[OK] Deletion log: {log_path}")


def cmd_verify(args: argparse.Namespace) -> None:
    recovered = Path(args.recovered_path).resolve()
    manifest = Path(args.manifest).resolve()
    output = Path(args.output).resolve()

    if not recovered.exists():
        raise FileNotFoundError(f"Recovered path not found: {recovered}")
    if not manifest.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest}")

    expected = read_manifest(manifest)
    ensure_parent(output)

    recovered_count = 0
    exact_count = 0
    with output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["relative_path", "status", "expected_sha256", "actual_sha256"])

        for rel, (expected_hash, _expected_size) in sorted(expected.items()):
            candidate = recovered / rel
            if not candidate.exists():
                writer.writerow([rel, "missing", expected_hash, ""])
                continue

            recovered_count += 1
            actual_hash = sha256_of(candidate)
            status = "exact" if actual_hash == expected_hash else "corrupt_or_modified"
            if status == "exact":
                exact_count += 1
            writer.writerow([rel, status, expected_hash, actual_hash])

    total = len(expected)
    print(f"[OK] Verification written to: {output}")
    print(f"[INFO] Recovered: {recovered_count}/{total}")
    print(f"[INFO] Exact match: {exact_count}/{total}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Safe lost-data retrieval lab helper")
    parser.add_argument("--lab-root", default="recovery_lab", help="Root directory for lab artifacts")

    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create seed files and baseline manifest")
    p_init.add_argument("--force", action="store_true", help="Delete existing lab root before init")
    p_init.set_defaults(func=cmd_init)

    p_prepare = sub.add_parser("prepare", help="Create a filesystem scenario copy (ntfs/fat32)")
    p_prepare.add_argument("filesystem", choices=["ntfs", "fat32"])
    p_prepare.add_argument("--force", action="store_true", help="Replace existing scenario")
    p_prepare.set_defaults(func=cmd_prepare)

    p_delete = sub.add_parser("delete", help="Randomly delete files from scenario/data")
    p_delete.add_argument("filesystem", choices=["ntfs", "fat32"])
    p_delete.add_argument("--count", type=int, default=3, help="Number of files to delete")
    p_delete.set_defaults(func=cmd_delete)

    p_verify = sub.add_parser("verify", help="Compare recovered files against manifest")
    p_verify.add_argument("--recovered-path", required=True, help="Path to recovered file tree")
    p_verify.add_argument("--manifest", required=True, help="CSV manifest to compare against")
    p_verify.add_argument(
        "--output",
        default="recovery_lab/artifacts/recovery_results.csv",
        help="CSV output for verification results",
    )
    p_verify.set_defaults(func=cmd_verify)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

