# Backup and recovery controls

The [recovery plan](recovery-plan.json) is a deliberately small, reviewable
model of the lab's recovery objectives. Run its offline validator with:

```bash
python3 lab/08-backup-recovery/recovery_plan.py
```

It does not create backups or restore guests. It verifies that every major
service has an RTO/RPO, at least two independent recovery sources, explicit
validation steps, private-storage handling and an operator-approval boundary.
Snapshots remain short-term checkpoints, never the only recovery source.
