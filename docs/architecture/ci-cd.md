# CI/CD and release policy
Status: PROPOSED
Task branch -> pull request -> lint/type checks -> unit/integration tests -> migration and authorization tests -> dependency/secret scan -> independent review -> owner approval -> immutable release image -> staging smoke test -> approved production deployment.
Use least-privilege workflow tokens, pinned action commit SHAs, locked dependencies and isolated untrusted PR jobs. Never expose deployment secrets to untrusted PR code. Build once, promote by image digest; record commit, digest, dependency inventory and migration version. Deployment credentials narrowly scoped; no unrestricted remote Docker socket.
Before release: backup verification, migration compatibility review, health checks and rollback plan. Prefer expand/contract migrations; destructive migrations require explicit approval and tested restore. Roll back application image only when schema compatible; otherwise use documented forward fix or recovery plan. Do not deploy from mutable latest tags.
No workflow or deployment automation is enabled by this document. Branch protection and environment approvals require verification of repository capabilities.
