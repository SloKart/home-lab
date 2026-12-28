# Print-services plan

The lab has no physical printer and no print server claim. The prepared
target is a dedicated `FS01` Windows member server with a synthetic queue
only if a future operator has a disposable test printer or print driver.

## Scoped design

- Keep printer objects and drivers on FS01, not DC01.
- Name queues `\\FS01\SK-<location>-<function>` and publish only to the
  required department security group.
- Deploy printers through a dedicated workstation GPO linked to
  `OU=Corp-Workstations`, never through Default Domain Policy.
- Use vendor-signed, approved drivers; do not install arbitrary driver
  packages on the domain controller.
- Enable print-service operational logging and review spooler failures.
- Keep management/admin access separate from ordinary user print rights.

## Validation and rollback

1. Confirm DNS, SMB and the workstation GPO before adding a queue.
2. From an authorized pilot, enumerate the intended queue and print a
   harmless test page. From an unauthorized department, confirm the queue
   is not visible or printing is denied according to the selected policy.
3. Check `Get-Printer`, `Get-PrinterDriver`, `Get-PrintJob` and the
   `Microsoft-Windows-PrintService/Operational` log on FS01.
4. Remove only the dedicated printer GPO link or queue after capturing
   evidence. Do not troubleshoot by weakening Defender, firewall or driver
   signing.

This plan remains READY FOR DEPLOYMENT; no printer, driver or spooler
configuration has been changed.
