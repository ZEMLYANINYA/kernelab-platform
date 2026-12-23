# Observability and capacity
Status: PROPOSED except owner-approved D11 targets.
Initial metrics: request rate, p50/p95 latency, 5xx rate, CPU, memory, disk/inodes, DB connections, slow queries, backup age, TLS expiry and worker queue lag if enabled. Structured logs with request ID, event type and outcome; redact credentials, cookies, tokens, query identifiers and personal data. No third-party behavioral analytics by default. Metrics and logs private; bounded retention and rotation.
Proposed initial alerts: disk >80%, sustained memory >85%, backup older than 26h, repeated health failures, elevated 5xx. Tune after baseline; these are not measured limits. Provisional service objectives: 99% monthly availability (owner-approved; RPO 24h, RTO 4h) and p95 server response <500ms for representative cached/public routes, excluding external network latency; validate under load before commitment.
Start with lightweight host/application metrics and external uptime check; add Prometheus/Grafana only when justified or hosted separately. Load tests local/staging only unless explicitly authorized. Record bottlenecks and capacity evidence before scaling.

Deletion ledger and audit durability are production gates.
