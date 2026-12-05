# create-smp-pack

Public GitHub Pages host for the **Create SMP** packwiz pack. This repo holds
no pack content — only the workflow that builds the pack from the private
`create-smp` repository and publishes it.

**Pack URL — point servers and installers here:**

    https://cthulhucabinet.github.io/create-smp-pack/pack.toml

**Player download — one-step instance import (`.mrpack`):**

    https://cthulhucabinet.github.io/create-smp-pack/create-smp.mrpack

## How it works

1. A push to `main` in `create-smp` fires a `repository_dispatch`
   (`pack-updated`) that triggers the *Build and deploy pack* workflow.
2. The workflow checks out the pack repo (submodules included) with the
   `PACK_SYNC_TOKEN` secret, verifies the pack index is fresh (`packwiz
   refresh` must produce no changes, and `pack.toml`'s hash must match
   `index.toml`), collects the exact file set listed in `index.toml`, exports
   a Modrinth `.mrpack` (one-step instance import for players), and deploys
   both to GitHub Pages.
3. A stale or inconsistent index fails the build; the site keeps the last
   good publish.

## Required secret

`PACK_SYNC_TOKEN` — a classic PAT (`repo` scope) from an account that can read
the private pack repo, its submodules, and this repo. Set it here (Settings →
Secrets and variables → Actions) **and** in `create-smp` (used for the
dispatch). Full details, rotation and troubleshooting live in `docs/pack-host.md`
of the pack repo.

## Manual rebuild

Actions → **Build and deploy pack** → **Run workflow** (rebuilds current
`main` of the pack repo).
