# Synthetic incident case template

Use this template for a fictional or explicitly sanitized lab exercise. Keep
original evidence private, read-only and outside Git. Analyze a working copy.

## Case identity

- Case ID:
- Classification: `SIMULATED` / `LIVE-SANITIZED`
- Analyst:
- Reported UTC:
- Source ticket:
- Affected fictional identity/assets:

## Initial report and scope

- Report:
- Initial hypothesis:
- Competing explanation:
- Systems and logs in scope:
- Systems explicitly out of scope:

## Evidence manifest

| Evidence ID | Private path | Collection UTC | Original owner | SHA-256 | Working-copy path |
| --- | --- | --- | --- | --- | --- |
| E-001 |  |  |  |  |  |

Generate a manifest outside the evidence directory:

```bash
python3 lab/07-dfir/evidence_manifest.py /private/case-01/evidence \
  --output /private/case-01/evidence-manifest.sha256
```

Never analyze the only original. A matching hash proves byte equality for
the files listed; it does not prove that collection was complete.

## Timeline

| UTC | Source | Event / artifact | Actor or target | Interpretation | Confidence |
| --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |

## Containment, recovery and lessons

- Containment decision and authorization:
- Recovery action:
- Validation control:
- Root cause or unresolved alternatives:
- Evidence gaps:
- Lessons learned:
- Reviewer and date:
