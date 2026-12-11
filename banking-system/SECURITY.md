# Security and integrity notes

This is an **educational simulation**, not a production banking platform. Do not
store real customer information or process real funds.

## Existing exposed key

A Django `SECRET_KEY` was committed to repository history. Removing it from the
current settings file does **not** remove it from Git history. Treat it as compromised:
rotate the key in any deployment and invalidate existing sessions and signed tokens.
If the old secret protected real data, follow an incident-response process.

## Operational guidance

- Set `DJANGO_SECRET_KEY` via environment or secrets manager.
- Deploy with `DJANGO_DEBUG=0`, configured allowed hosts, HTTPS and secure cookies.
- Use PostgreSQL for serious concurrent transaction tests: SQLite does not provide
  equivalent `SELECT FOR UPDATE` semantics.
- Do not use the project as an actual bank. A real ledger requires idempotency keys,
  reconciliation, immutable double-entry postings, audit controls and regulatory review.
- Celery Beat should have a single scheduler. Audit and reconcile historical
  interest records before relying on new results.
