# Kernelab Platform

Independent security, privacy and engineering research platform.

Status: TASK-001 — local proof of concept awaiting independent AUDIT-001. Not for production or deployment.

Scope: public research, project documentation, releases, tracker intelligence, accounts, administration and community. KernelShield and research collectors are independently released products.

This repository is public. Do not commit credentials, private observations or personal data. A distribution license has not yet been selected.

## Local spike (TASK-001)

Prerequisites: Git, Docker Engine or Docker Desktop with Compose v2 (Linux containers), network access to Docker Hub and PyPI. On Windows use PowerShell 7. Port 127.0.0.1:8000 must be free.

The environment files have not yet been built or started with Docker; see `docs/tasks/TASK-001_IMPLEMENTATION_REPORT.md`.

### Linux

```sh
./scripts/new-env.sh          # writes .env with random secrets
docker compose build
docker compose up -d --wait db
docker compose run --rm web python manage.py migrate
docker compose run --rm web python manage.py bootstrap_synthetic
docker compose run --rm web python manage.py test tests
docker compose up -d --wait
python3 scripts/load_test.py --path /en/ --path /en/synthetic-article/
```

### Windows (PowerShell 7)

```powershell
./scripts/new-env.ps1
docker compose build
docker compose up -d --wait db
docker compose run --rm web python manage.py migrate
docker compose run --rm web python manage.py bootstrap_synthetic
docker compose run --rm web python manage.py test tests
docker compose up -d --wait
python scripts/load_test.py --path /en/ --path /en/synthetic-article/
```

Site: http://127.0.0.1:8000/en/ . Admin: http://127.0.0.1:8000/admin/ . Review queue: http://127.0.0.1:8000/admin/kl/review/ .
Synthetic accounts: `contributor@example.test`, `editor@example.test`, `admin@example.test`; their passwords are the `SYNTH_*` values in your local `.env`.

### Stop, clean up, roll back

```
docker compose down            # keeps the database volume
docker compose down -v         # DESTRUCTIVE: deletes the database volume
```

Snapshot before a migration and restore it (same commands on Linux and PowerShell 7; the dump stays binary because it is never piped through the shell):

```
docker compose exec db pg_dump -U kernelab -Fc -f /tmp/pre.dump kernelab
docker compose cp db:/tmp/pre.dump ./pre.dump

docker compose stop web
docker compose cp ./pre.dump db:/tmp/pre.dump
docker compose exec db dropdb -U kernelab kernelab
docker compose exec db createdb -U kernelab kernelab
docker compose exec db pg_restore -U kernelab -d kernelab --exit-on-error /tmp/pre.dump
```

Code rollback: revert the TASK-001 commits, then `docker compose build`.

### Updating the lock

```
uv pip compile requirements.in --generate-hashes --universal --python-version 3.13 -o requirements.lock
pip-audit --require-hashes --disable-pip -r requirements.lock
pip-licenses --python=<venv python> --format=markdown --with-urls
```
