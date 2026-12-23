# Deployment architecture
Status: PROPOSED
Baseline: owner-reported VPS 2 vCPU, 8 GiB RAM, 100 GB SSD, Ubuntu 24.04 LTS; verify actual capacity and existing workloads before deployment.
Development: local Compose, synthetic fixtures, separate credentials. CI: ephemeral database and application. Staging: temporary isolated environment, no production secrets or raw data. Production: reverse proxy, application, private PostgreSQL; optional cache and worker only after measurement.
Only HTTPS/HTTP proxy exposed publicly; administrative SSH via VPN after verified fallback access. No public DB, Redis, Docker socket or metrics ports. Verify Docker-published ports independently of UFW. Restrict admin routes via VPN or equivalent access policy plus application MFA. Public application remains accessible without VPN.
Use separate container networks, non-root application, dropped capabilities, no privileged containers or host socket, read-only filesystem where compatible. Research workers run on separate hosts/VMs, with restricted egress and no production credentials. Publish sanitized artifacts through authenticated staging import.
Initial resource planning (not measured): reserve 2 GiB for OS/headroom, 2 GiB DB, 2 GiB application, 1 GiB proxy/optional worker, 1 GiB contingency. Validate under representative load. Avoid colocating full monitoring stack or forum initially.
Scale based on sustained CPU, memory, disk, query latency and request saturation. Extract DB or workers before adding orchestration complexity.
