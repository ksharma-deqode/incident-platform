# Changelog

## [Stage 3] — PySpark
- Synthetic log generator: 5M lines Parquet, fixed seed, wrong clocks, late logs, rare errors, metrics
- PySpark local session + Parquet reader
- Normal levels per (service, metric, hour): p50/p95/p99/mean
- Deployment impact: error rate before/after each deployment, likely-related vs misleading
- Loader: Spark Parquet results → SQLite (`normal_levels`, `deployment_impact`)
- `GET /trends/normal-levels` and `GET /trends/deployment-impact` (auth protected)
- Trend anomaly: `is_anomalous(value, p95)`
- Slow end-to-end test (100k rows)

## [Stage 2] — FastAPI
- FastAPI app with `GET /health`
- SQLite + SQLAlchemy models (`EventRow`, `IncidentRow`, `IncidentEventRow`)
- Alembic migrations for events, incidents, incident_events
- `POST /events` — receive and store alerts
- `GET /incidents` — list incidents with optional status filter
- `POST /incidents/correlate` — run correlation on stored events
- `GET /incidents/{id}` — incident detail with joined events and reasons
- `POST /auth/login` — token login
- Protected incident endpoints with Bearer token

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