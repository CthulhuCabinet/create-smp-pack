#!/usr/bin/env python3
"""Cut the stable channel's GitHub Release for a clean pack version.

Idempotent: exits successfully when the release tag already exists, so
manual rebuilds never duplicate a release. The changelog lists the pull
requests merged into the pack repo's build branch since the previous
release — for the first release, every PR merged into build (the branch
only exists since its creation).

Usage: cut_release.py --version 0.1.0 --mrpack _site/create-smp-0.1.0.mrpack [--dry-run]

Requires: gh on PATH, GITHUB_TOKEN (host repo, contents:write) and
PACK_SYNC_TOKEN (pack repo read) in the environment.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile

HOST_REPO = "CthulhuCabinet/create-smp-pack"
PACK_REPO = "CthulhuCabinet/create-smp"
PACK_URL = "https://cthulhucabinet.github.io/create-smp-pack"


def fail(msg: str) -> None:
    print(f"::error::release cut failed: {msg}", file=sys.stderr)
    sys.exit(1)


def gh(args: list[str], token: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["GH_TOKEN"] = token
    return subprocess.run(["gh"] + args, capture_output=True, text=True, env=env)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True, help="clean pack version, e.g. 0.1.0")
    parser.add_argument("--mrpack", required=True, help="versioned .mrpack asset path")
    parser.add_argument("--dry-run", action="store_true", help="print instead of creating")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN")
    pack_token = os.environ.get("PACK_SYNC_TOKEN")
    if not token:
        fail("GITHUB_TOKEN not set")
    if not pack_token:
        fail("PACK_SYNC_TOKEN not set")
    if "-dev" in args.version:
        fail(f"version {args.version!r} is a dev build — stable channel releases clean versions only")
    if not os.path.isfile(args.mrpack):
        fail(f"mrpack asset not found: {args.mrpack}")

    tag = f"v{args.version}"

    # Idempotency: skip when this version was already released.
    proc = gh(["release", "view", tag, "-R", HOST_REPO, "--json", "tagName"], token)
    if proc.returncode == 0:
        print(f"release {tag} already exists — skipping (idempotent).")
        return

    # The previous release bounds the changelog window.
    proc = gh(["release", "list", "-R", HOST_REPO, "--limit", "1",
               "--json", "tagName,publishedAt"], token)
    if proc.returncode != 0:
        fail(f"gh release list failed: {proc.stderr.strip()}")
    releases = json.loads(proc.stdout or "[]")
    since = releases[0]["publishedAt"] if releases else None
    scope = releases[0]["tagName"] if releases else "the build branch was created"

    # Merged PRs into build since then (oldest first).
    cmd = ["pr", "list", "-R", PACK_REPO, "--state", "merged", "--base", "build",
           "--limit", "500", "--json", "number,title,mergedAt"]
    if since:
        cmd += ["--search", f"merged:>={since[:10]}"]
    proc = gh(cmd, pack_token)
    if proc.returncode != 0:
        fail(f"gh pr list failed: {proc.stderr.strip()}")
    prs = json.loads(proc.stdout or "[]")
    if since:
        prs = [p for p in prs if p["mergedAt"] > since]
    prs.sort(key=lambda p: p["mergedAt"])

    lines = [
        f"Create archipelago **{tag}** — stable channel.",
        "",
        f"### Changes since {scope}",
        "",
    ]
    if prs:
        lines += [f"- {p['title']} (#{p['number']})" for p in prs]
    else:
        lines.append("_No merged pull requests._")
    lines += [
        "",
        f"Install one-step: the attached `create-smp-{args.version}.mrpack`.",
        f"Auto-updating instances: {PACK_URL}/pack.toml",
    ]
    body = "\n".join(lines) + "\n"

    if args.dry_run:
        print(f"[dry-run] would create release {tag} on {HOST_REPO}")
        print(f"[dry-run] asset: {args.mrpack}")
        print("--- body ---")
        print(body)
        return

    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
        f.write(body)
        notes_path = f.name
    try:
        proc = gh(["release", "create", tag, "-R", HOST_REPO,
                   "--title", tag, "--notes-file", notes_path, args.mrpack], token)
    finally:
        os.unlink(notes_path)
    if proc.returncode != 0:
        fail(f"gh release create failed: {proc.stderr.strip()}")
    print(proc.stdout.strip())


if __name__ == "__main__":
    main()