# Project Agent Rules

## Mandatory release closure after code changes

For every authorized code or deployment-configuration modification in this repository, **do not stop at editing files**. Complete the following sequence in the same task:

1. Inspect `git status` and preserve unrelated/uncommitted user changes. Review the intended diff and run relevant automated tests, build checks, and any migration/backup checks required for the change. Fix failures before release.
2. Stage only reviewed, relevant files. Commit to the intended development branch with an informative message; never commit secrets, local databases, cache, backups, or generated artifacts.
3. Immediately push the commit to its intended remote branch (normally `origin/main`) after verifying upstream state. Do not force-push or overwrite divergent history. If push fails, diagnose and report the blocker rather than claiming release success.
4. Deploy the **pushed commit** to the miniFNOS Docker Compose installation at `/home/link/apps/futures_quiz`. Preserve the existing SQLite database and backups. Never replace production data with repository data. Rebuild/recreate only the necessary services, without disrupting unrelated containers.
5. Verify the deployment: container state; HTTP endpoints for frontend, question listing/statistics, practice dashboard and question selection; database integrity and foreign keys when touched; and the deployed source revision equals the pushed Git commit. Record the deployed SHA (for example in a release metadata file accessible on miniFNOS) so it is auditable.
6. Re-check `git status -sb`. Report commit SHA, push result, deployed SHA, verification results, and any remaining changes. **Completion requires tests, commit, push, deployment, and production verification**, not just written code or a successful Docker build.

If a task explicitly asks for analysis/design only, do not change code or deploy. For a user-authorized modification, the steps above are pre-authorized as the default release workflow, subject to actual available access, protections, and safety requirements. If credentials, remote access, a failed test, or a potentially destructive database migration blocks release, stop that unsafe step and report `BLOCKED` rather than silently skipping it. Never fabricate verification.

## Application-specific safeguards

- Persistent SQLite: `backend/data/quiz.db` on miniFNOS. Before database schema/data changes, produce and validate a rollback backup; preserve question IDs, FSRS learning records, and answer history.
- Keep quarantined low-quality questions excluded from every practice selection path. Do not infer missing answers from answer counts alone.
- Keep unrelated user changes and live server configuration intact. Prefer minimal-scoped, reversible deployments.
