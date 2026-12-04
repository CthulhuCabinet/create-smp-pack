#!/usr/bin/env python3
"""Fail if the pack's index is stale relative to its files.

Checks, in order:
1. pack.toml's [index].hash equals the sha256 of index.toml (self-consistency).
2. `packwiz refresh` reproduces the same file->hash mapping (formatting
   differences between packwiz versions are ignored).

Usage: check_pack.py <path-to-pack-checkout>
Requires: packwiz on PATH, python >= 3.11.
"""

import hashlib
import pathlib
import re
import shutil
import subprocess
import sys
import tomllib


def fail(msg: str) -> None:
    print(f"::error::pack check failed: {msg}", file=sys.stderr)
    sys.exit(1)


def load_mapping(index_path: pathlib.Path) -> dict[str, str]:
    with index_path.open("rb") as f:
        data = tomllib.load(f)
    mapping = {}
    for entry in data.get("files", []):
        h = entry["hash"]
        # tolerate an optional algorithm prefix ("sha256:...")
        mapping[entry["file"]] = h.split(":", 1)[-1] if ":" in h else h
    return mapping


def main() -> None:
    if len(sys.argv) != 2:
        fail("usage: check_pack.py <path-to-pack-checkout>")
    if shutil.which("packwiz") is None:
        fail("packwiz not found on PATH")
    root = pathlib.Path(sys.argv[1])
    index_path = root / "index.toml"
    pack_path = root / "pack.toml"
    if not index_path.is_file() or not pack_path.is_file():
        fail(f"{root} does not look like a pack checkout (missing pack.toml/index.toml)")

    # 1. self-consistency: pack.toml [index].hash == sha256(index.toml)
    digest = hashlib.sha256(index_path.read_bytes()).hexdigest()
    m = re.search(
        r"\[index\][^\[]*?hash\s*=\s*\"([0-9a-fA-F]{64})\"",
        pack_path.read_text(),
        re.S,
    )
    if not m:
        fail("pack.toml has no [index].hash")
    if m.group(1).lower() != digest:
        fail(
            f"pack.toml [index].hash ({m.group(1)}) != sha256(index.toml) ({digest}). "
            "Run `packwiz refresh` in the pack repo and commit the result."
        )

    # 2. freshness: refresh must not change the file->hash mapping
    before = load_mapping(index_path)
    r = subprocess.run(
        ["packwiz", "refresh"], cwd=root, capture_output=True, text=True
    )
    if r.returncode != 0:
        fail(f"`packwiz refresh` failed: {(r.stderr or r.stdout).strip()}")
    after = load_mapping(index_path)
    if before != after:
        added = sorted(set(after) - set(before))
        removed = sorted(set(before) - set(after))
        changed = sorted(p for p in before.keys() & after.keys() if before[p] != after[p])
        details = []
        if added:
            details.append(f"{len(added)} new file(s) not in index (e.g. {added[0]})")
        if removed:
            details.append(f"{len(removed)} indexed file(s) missing on disk (e.g. {removed[0]})")
        if changed:
            details.append(f"{len(changed)} file(s) changed (e.g. {changed[0]})")
        fail(
            "pack index is stale: "
            + "; ".join(details)
            + ". Run `packwiz refresh` in the pack repo and commit index.toml + pack.toml."
        )
    print(f"pack index is fresh ({len(after)} files)")


if __name__ == "__main__":
    main()
