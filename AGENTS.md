# Project Agent Rules

## Mandatory Commit + Push after every code change; deploy when needed

For every authorized change to source code, tests, scripts, build configuration, or agent/project instructions, **always finish with Git Commit and Push in the same task**. Do not stop after editing or testing. Deploy running Docker containers when the change affects deployed application behavior, dependencies, configuration, or the container image. Pure documentation/test-only changes that do not alter runtime behavior do not require a container rebuild; state the reason for skipping deployment.

1. Inspect `git status` and preserve unrelated/uncommitted user changes. Review the intended diff and run relevant automated tests, build checks, and any migration/backup checks required for the change. Fix failures before release.
2. Stage only reviewed, relevant files. Commit to the intended development branch with an informative message; never commit secrets, live SQLite files, cache, or backups. The sole exception is an explicitly user-authorized, integrity-checked, learning-history-free recovery snapshot in `database_snapshot/quiz.db`; never sync the live DB automatically.
3. Immediately push the commit to its intended remote branch (normally `origin/main`) after verifying upstream state. Do not force-push or overwrite divergent history. If push fails, diagnose and report the blocker rather than claiming release success.
4. Decide whether the pushed change requires a running-container update. If **yes**, deploy the pushed commit to the miniFNOS Docker Compose installation at `/home/link/apps/futures_quiz`. Preserve SQLite and backups, never replace production data with repository data, and update only affected services. If **no**, document the runtime impact assessment and do not rebuild or restart containers unnecessarily.
5. For a required deployment, verify container state; HTTP endpoints for frontend, question listing/statistics, practice dashboard and question selection; database integrity and foreign keys when touched; and deployed source revision equals the pushed Git commit. Record the deployed SHA on miniFNOS. If deployment is skipped, leave the production deployment SHA unchanged: a newer source-only commit must not be misrepresented as the running release.
6. Re-check `git status -sb`. Report commit SHA, Push result, whether deployment was needed (with reason), deployment SHA and checks if deployed, and remaining changes. **Completion of every modification requires relevant checks, Commit, and Push; when runtime is affected, it additionally requires deployment and production verification.**

If a task explicitly asks for analysis/design only, do not change code or deploy. For a user-authorized modification, the steps above are pre-authorized as the default release workflow, subject to actual available access, protections, and safety requirements. If credentials, remote access, a failed test, or a potentially destructive database migration blocks release, stop that unsafe step and report `BLOCKED` rather than silently skipping it. Never fabricate verification.

## Application-specific safeguards

- Persistent SQLite: `backend/data/quiz.db` on miniFNOS. Before database schema/data changes, produce and validate a rollback backup; preserve question IDs, FSRS learning records, and answer history.
- Keep quarantined low-quality questions excluded from every practice selection path. Do not infer missing answers from answer counts alone.
- Keep unrelated user changes and live server configuration intact. Prefer minimal-scoped, reversible deployments.
