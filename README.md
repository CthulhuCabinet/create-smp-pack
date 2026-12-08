# create-smp-pack

Public GitHub Pages host for the **Create SMP** packwiz pack — the
**stable channel**. This repo holds no pack content — only the workflow that
builds the pack from the private `create-smp` repository and publishes it.
Every build also goes to the dev channel (`create-smp-pack-dev`); this site
updates only on clean (non `-dev`) pack versions — i.e. release-candidate
merges — and cuts a GitHub Release for each.

**Pack URL — point servers and installers here:**

    https://cthulhucabinet.github.io/create-smp-pack/pack.toml

**Player download — one-step instance import (`.mrpack`):**

    https://cthulhucabinet.github.io/create-smp-pack/create-smp.mrpack

**Releases — versioned `.mrpack` snapshots + changelog:**

    https://github.com/CthulhuCabinet/create-smp-pack/releases

## How it works

1. A push to `build` in `create-smp` fires a `repository_dispatch`
   (`pack-updated`) that triggers the *Build and deploy pack* workflow.
2. The workflow checks out the pack repo (submodules included) with the
   `PACK_SYNC_TOKEN` secret, verifies the pack index is fresh (`packwiz
   refresh` must produce no changes, and `pack.toml`'s hash must match
   `index.toml`), collects the exact file set listed in `index.toml`, and
   exports a Modrinth `.mrpack` (one-step instance import for players).
3. If the pack version is clean (no `-dev`), it deploys to GitHub Pages and
   cuts a GitHub Release (tag `v<version>`, asset
   `create-smp-<version>.mrpack`, changelog of the PRs merged into `build`
   since the previous release — `scripts/cut_release.py`, idempotent per
   tag). A `-dev` build validates but no-ops; those versions live on the
   dev channel site.
4. A stale or inconsistent index fails the build; the site keeps the last
   good publish.

## Required secret

`PACK_SYNC_TOKEN` — a classic PAT (`repo` scope) from an account that can read
the private pack repo, its submodules, and both host repos. Set it here
(Settings → Secrets and variables → Actions) **and** in `create-smp` and
`create-smp-pack-dev`. Full details, rotation and troubleshooting live in
`docs/pack-host.md` of the pack repo.

## Manual rebuild

Actions → **Build and deploy pack** → **Run workflow** (rebuilds current
`build` of the pack repo; deploys and releases only when the version is
clean).