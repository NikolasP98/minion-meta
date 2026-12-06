---
id: 2026-12-05-restore-drill-verify-only-addendum
title: "Addendum to the off-server backups rollout: a verify-only restore drill that proves recovery without netcup"
status: draft
created: 2026-12-05
updated: 2026-12-05
repos: [minion]
tags: [infra]
effort: S
source: erp-books-icm-2026-12-05
---

# Addendum: a verify-only restore drill that proves recovery without netcup

This is an addendum, not a new plan. It adds rules to two existing items:

- Proposal `2026-11-04-offsite-volume-backups-rollout` (minion-meta PR #936, open). Its DELTA items 2 (measure on production and run the drill), 3 (confirm Supabase PITR) and 8 (monthly drill timer) are the ones this addendum touches.
- Finding 3 "Restores are not proven" of the 2026-12-05 backend review (`kip/memory/minion-backend-ddia-review-2026-12-05.md`), including its 22:10 addendum.

Gateway code: minion-ai #366 (merged 2026-11-05) added `deploy/backup/`; minion-ai #365 (open) is the earlier version of the same work.

## Problem

Evidence, 2026-12-05 (backend review finding 3 and its 22:10 addendum, read D):

- The backup that runs on netcup is not the one in the gateway repository. It is `/usr/local/bin/minion-backup.sh`: restic to B2 through rclone, nightly at 03:13. It has covered `minion_default_state` and `minion_faces_state` since 2026-12-05.
- That script copies the live SQLite files and excludes `*.db-wal` and `*.db-shm`, with no staging step. A copy taken while a gateway writes may be missing committed data, or may not open.
- The repository's drill (`minion-backup-drill.sh`) expects snapshots tagged `volume:<name>`. The installed job writes none, so the monthly drill timer would find nothing to restore.
- A first drill started on netcup on 2026-12-05 at 22:05 (unit `minion-restore-drill-20261205`). Its result was not recorded when this addendum was written.
- The restic and B2 credentials are stored on the same host. Whether they also depend on Infisical, which runs on that host, is not verified. If they do, losing netcup also loses the means to restore.
- Supabase point-in-time recovery is unconfirmed (read B: dashboard only).

## Proposed change

Add four rules to the drill in proposal `2026-11-04-offsite-volume-backups-rollout`:

1. **Verify only.** The drill restores to an encrypted scratch disk, checks the files, records the result, then wipes the disk. It never starts a gateway on restored data. A gateway started on a restored WhatsApp session would log in as the live clinic number, and a restored outbound queue would resend messages that were pending at snapshot time.
2. **Off-host.** At least one drill runs from a clean machine that holds only off-host credentials (B2 key and restic password from the owner's password manager). This proves a restore works when netcup is gone.
3. **One backup, one drill.** Either install the repository's backup job, or change the drill to read the installed job's snapshots. Enable the monthly timer only after one drill has passed against the job that actually runs.
4. **Consistent copy.** Decide between pausing the gateways during the copy (a few seconds of downtime) and copying through SQLite's own backup API into a staging folder, as the repository's job already does.

**Example.** From a laptop with only the B2 key and the restic password:

```bash
restic -r rclone:backups:minion-backups/restic check --read-data-subset=5%
restic -r rclone:backups:minion-backups/restic restore latest --tag <faces snapshot tag> --target /mnt/scratch
sqlite3 /mnt/scratch/<restored db file> 'PRAGMA integrity_check;'
```

Then compare restored file hashes with `restic ls --json` for the same snapshot, record the times, and wipe `/mnt/scratch`. The repository path is the one the installed script uses (read D). The tag and file names come from that snapshot's listing.

## Experiment, measure and baseline

| Measure | Baseline (2026-12-05) | Target |
|---|---|---|
| Restore time per volume, from a machine other than netcup | never measured | recorded; owner decides whether it is acceptable |
| `PRAGMA integrity_check` on every restored SQLite file | not run | `ok` on all |
| Restored file hashes match the snapshot listing | not checked | 100% |
| Drills passed per month | 0 (the 2026-12-05 22:05 drill is the first; result pending) | 1 |
| PITR window recorded | unconfirmed | written into the rollout proposal |

## Needs the owner's go-ahead

- Each drill run. It reads the production backups and downloads clinic data, including WhatsApp credentials, to the drill machine.
- Which machine and disk serve as the off-host drill target, and where the off-host credentials are kept.
- The consistency choice in rule 4 (pause the gateways, or copy through SQLite's backup API).
- The Supabase dashboard check for PITR (read B).

## Not covered

- The Hub's own backup feature and its retirement: DELTA item 6 of the rollout proposal.
- Database dumps for single-table restores: an alternative in finding 3, not proposed here.
- Valkey: it holds cache only. Its public port is a separate open item.
- File visibility is not a restore guarantee. A snapshot that lists files but has never been restored proves nothing.
