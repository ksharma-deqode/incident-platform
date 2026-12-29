# Changelog

## [Stage 1] — Python core
- Event model + parsers: JSON logs, plain text logs, metrics, alerts, deployments
- Time cleaner: UTC normalisation + wrong clock detection
- Severity map: WARN/warning/4/ERROR/5 → one scale
- Correlation engine: fingerprint → trace → service → dependency joins
- First failing service finder
- Incident state machine
- Simulator actions: restart, rollback, add capacity, clear queue (idempotent)
- Acceptance tests: 63 alerts → 1 incident; order-independence; state machine refuses open → closed

## [Stage 0] — Setup
- Repository structure
- Fingerprint function + tests
- 2-service simulator (payments, orders)
- GitHub Actions CI
- README verified from clean clone