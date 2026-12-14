# Offline repository transfer after hardening is committed

This procedure records the original Linux-to-Windows handoff. Its source checkout
was `/workspace/RET`; the repository now exists natively at `S:\Projects\RET`, as
recorded in [the platform status](platforms.md). The restore commands below are
for a new empty destination and must never be run against the existing checkout.

Git 2.56.1 provides local bundle creation, verification and fetch. The exact init
commands below require Git 2.28+ for --initial-branch. The client can
present a local artifact link and, where supported, **Save as…** a local copy. No
connected Windows filesystem or dedicated direct-to-Windows export tool was available
in that historical session. No repository upload or publication is implied by this
local transfer procedure. Current Windows backup instructions are in
[publication preparation](publication-preparation.md).

## Verify the source revision

The original three-commit history did not include the hardening changes.
Confirm that HEAD contains the reviewed changes and that
`git status --porcelain=v1 --untracked-files=all` is empty before exporting.
Keep local environments, caches and evidence outside the publication tree.

## Create and check the committed repository bundle locally

From the reviewed source checkout, after the clean committed state is approved,
choose a new destination. This example exports only the main branch:

```sh
mkdir -p .ret/transfer
git status --porcelain=v1 --untracked-files=all
git rev-parse HEAD
git for-each-ref --format='%(refname) %(objectname)' refs/heads refs/tags
git bundle create .ret/transfer/RET-final.bundle refs/heads/main
git bundle verify .ret/transfer/RET-final.bundle
git bundle list-heads .ret/transfer/RET-final.bundle
sha256sum .ret/transfer/RET-final.bundle
```

Require empty status output and record the actual commit, advertised refs and hash.
Pass separately approved release tags by their full ref names. Reject any unexpected
advertisement, including HEAD, tool refs or intermediate snapshots. Keep the older
all-refs bundle private and intact.

Verify the bundle in a new empty bare scratch repository to confirm it has no
prerequisites. Unbundle there with `git bundle unbundle` and compare every object
ID from `git cat-file --batch-all-objects --batch-check='%(objectname)'` with the
object IDs from `git rev-list --objects refs/heads/main` in the source checkout.
Include explicitly approved tags in the source inventory when applicable. Require
exact equality and run `git fsck --full --strict` on the imported approved tips.
Stop if any ref or object falls outside the approved inventory.

A future authorized session can link that exact local file for saving. Save it to
an approved local transfer directory on Windows; that local save is a future user
operation, not an upload or publication performed in this session. Compare SHA-256
after copying to detect transfer errors; this hash alone does not authenticate origin.

## Restore to a new empty Windows destination without configuring a remote

Verify Git availability and choose a new empty destination. These example paths
describe the intended future layout, not an observed Windows mount. In PowerShell:

```powershell
Get-FileHash C:\Transfers\RET-final.bundle -Algorithm SHA256
git bundle list-heads C:\Transfers\RET-final.bundle
git init --initial-branch=ret-transfer-empty S:\Projects\RET
git -C S:\Projects\RET bundle verify C:\Transfers\RET-final.bundle
git -C S:\Projects\RET fetch --no-tags C:\Transfers\RET-final.bundle 'refs/heads/main:refs/heads/main'
git -C S:\Projects\RET switch main
git -C S:\Projects\RET rev-parse HEAD
git -C S:\Projects\RET for-each-ref --format='%(refname) %(objectname)' refs/heads refs/tags
git -C S:\Projects\RET status --short
git -C S:\Projects\RET remote -v
```

The bootstrap name ret-transfer-empty must not already be an exported branch; choose
another unused bootstrap name if it is. It stays unborn and disappears when main is
checked out. The example fetch imports only main and creates no remote. Import
approved tags by explicit refspec when applicable. Compare HEAD and all approved
refs with the saved source values. Use a new empty destination.

The Git transfer recipe is tested on a disposable synthetic repository locally;
this is not native Windows verification. Do not infer native filesystem/process
compatibility from successful transport of Git objects.

## What is and is not preserved

Preserved: committed source and documentation, commit history, exported branches,
tags if present, original author/committer metadata and commit hashes.

Not preserved: uncommitted changes, untracked/ignored files, repository-local Git
configuration, virtual environments, caches, generated evidence and artifact files
that were not committed. Configure the approved author identity locally before any
new development; a bundle does not copy local Git settings. Recreate a Windows
Python 3.12+ environment and install appropriate Windows dependencies separately.
Linux virtual environments/native wheels are not a portable replacement. Offline
dependency installation requires a separately reviewed platform-specific wheelhouse.

If evidence must travel too, export only the explicitly selected synthetic/release
bundle and its artifact tree under a separate approved procedure, then verify using
an explicit root. Do not archive the whole workspace or silently include raw logs.
