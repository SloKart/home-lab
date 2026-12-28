# Service-management exercise views

`tickets.csv` is the reviewed solution fixture: it contains the symptoms,
diagnostic steps, findings, resolution, validation and closure fields. The
validator checks all cross-references against the fictional staff and asset
records.

Generate a learner-facing exercise CSV without the solution fields:

```bash
python3 lab/operations.py --view exercise > /tmp/sk-tickets-exercise.csv
```

Generate the full solution CSV when reviewing an answer:

```bash
python3 lab/operations.py --view solution > /tmp/sk-tickets-solution.csv
```

Both views are emitted to stdout and leave the checked-in fixture unchanged.
Do not add real customer information or publish private ticket exports.

Use `python3 lab/operations.py --metrics` for a read-only JSON summary of
ticket priority/category/department distributions and asset assignment and
lifecycle state. It is a fixture-backed operational view, not a live ITSM
system.
