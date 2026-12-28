# Fictional company identity model

This model is intentionally small enough to operate on the two existing lab
guests. It is a learning environment, not a production directory export.

## Organization

```mermaid
flowchart TD
  CEO[Alex Rivera | CEO] --> COO[Nora Cole | COO]
  CEO --> CFO[Ben Nguyen | CFO]
  COO --> HR[Elijah Grant | HR Manager]
  COO --> IT[Harper Fox | IT Manager]
  COO --> ENG[Rosa Diaz | Engineering Manager]
  COO --> OPS[Casey Yang | Operations Manager]
  HR --> HRStaff[Avery, Tara, Sasha]
  CFO --> Finance[Jesse, Morgan, Parker, Kim, Max]
  IT --> ITStaff[Ada, Jay, Lin]
  ENG --> EngStaff[Eight engineering staff]
  OPS --> OpsStaff[Five operations staff]
```

`STAFF.CSV` is the source of truth for employee IDs, managers, reserved lab
email addresses, office/field location, extensions, workstation assignments
and access roles. It contains 30 records in six departments. The script does
not create privileged accounts; IT job titles remain ordinary user accounts.

## AGDLP permission flow

```mermaid
flow LR
  U[User account] --> G[SK-G-Department\nGlobal role group]
  G --> L[SK-L-Department\nDomain-local resource group]
  L --> S[Department SMB share]
  L --> N[Department NTFS ACL\nModify]
```

The resource group is the only employee-facing ACL principal. Built-in local
administrators and SYSTEM retain full control for lab administration. The
company package does not assign direct user permissions and does not make IT
membership equivalent to administrator membership. `SK-G-All-Employees` feeds
common read/change resources, while `SK-G-Management` contains the three
Executive accounts and four department managers for the management-only
share.

The roster includes one fictional engineering contractor. Contractors remain
ordinary users, receive only the approved department role, and require the
same manager, asset and offboarding review as employees; contractor status
never grants administrative access.

| Resource | SMB principal | NTFS principal | Access | Scope |
| --- | --- | --- | --- | --- |
| `\\DC01\SK-HR` | `SK-L-HR` | `SK-L-HR` | Change / Modify | HR |
| `\\DC01\SK-Finance` | `SK-L-Finance` | `SK-L-Finance` | Change / Modify | Finance |
| `\\DC01\SK-<dept>` | matching `SK-L-<dept>` | matching `SK-L-<dept>` | Change / Modify | one department |
| `\\DC01\SK-Company` | `SK-L-Company` | `SK-L-Company` | Change / Modify | all employees |
| `\\DC01\SK-Reference` | `SK-L-Company-Read` | `SK-L-Company-Read` | Read / ReadAndExecute | all employees |
| `\\DC01\SK-Management` | `SK-L-Management` | `SK-L-Management` | Change / Modify | Executive and department managers |

## Lifecycle controls

1. Preview the company build and verify DC/SYSVOL/NETLOGON health.
2. Apply creates disabled accounts, then enables only the two pilots after
   passwords are entered interactively.
3. Transfer removes the old role membership before moving the OU and adding
   the new role membership.
4. Disable prevents new authentication but does not terminate existing
   sessions or invalidate already-issued Kerberos tickets.
5. The lifecycle helper requires the SK-Demo ownership marker and supports
   `-WhatIf` for administrative changes.
6. Removal is a separate explicit operation with path and marker checks.

## Live-validation boundary

Offline tests verify CSV consistency, manager references, source guards and
launcher content. They do not prove AD cmdlet behavior, effective Windows
permissions, Group Policy application, Kerberos ticket refresh, or SYSVOL
health. Those require the existing DC01/WS01 and must be recorded as a live
run rather than inferred from this document.
