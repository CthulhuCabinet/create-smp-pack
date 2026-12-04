#!/usr/bin/env python3
"""Copy the exact packwiz file set from a pack checkout into a publish dir.

The file set = every file listed in index.toml, plus pack.toml and
index.toml itself. Nothing else is published.

Usage: collect_pack.py <path-to-pack-checkout> <destination-dir>
"""

import pathlib
import shutil
import sys
import tomllib


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit("usage: collect_pack.py <pack-checkout> <destination-dir>")
    src = pathlib.Path(sys.argv[1])
    dst = pathlib.Path(sys.argv[2])
    index_path = src / "index.toml"
    if not index_path.is_file():
        sys.exit(f"no index.toml under {src}")
    with index_path.open("rb") as f:
        entries = tomllib.load(f).get("files", [])
    paths = [e["file"] for e in entries]
    missing = [p for p in paths if not (src / p).is_file()]
    if missing:
        preview = ", ".join(missing[:5])
        sys.exit(
            f"ERROR: index.toml lists {len(missing)} file(s) that do not exist, e.g.: {preview}"
        )
    count = 0
    for p in paths:
        target = dst / p
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / p, target)
        count += 1
    for name in ("pack.toml", "index.toml"):
        shutil.copy2(src / name, dst / name)
    print(f"collected {count} indexed file(s) + pack.toml + index.toml")


if __name__ == "__main__":
    main()
