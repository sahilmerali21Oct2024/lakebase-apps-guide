# Pre-Production Checklist

Before any app goes to prod, verify every item.

## Authentication
- [ ] OBO for user data reads, SP for background/writes
- [ ] No hardcoded tokens anywhere in the codebase
- [ ] Only minimum required scopes declared in app.yaml
- [ ] Tokens are not logged, printed, or written to files

## Permissions
- [ ] App SP has minimum UC + Lakebase grants (documented)
- [ ] CAN MANAGE granted to owner + 1 backup only
- [ ] CAN USE granted to target user group (Entra group)
- [ ] No CAN MANAGE for end users

## Lakebase
- [ ] Separate Lakebase project for prod (not shared with dev/test)
- [ ] Connection strings read from env vars (not hardcoded)
- [ ] OAuth token refresh implemented (45-min cycle)
- [ ] Synced tables configured and validated in prod
- [ ] Lakebase SP role has correct grants in prod
- [ ] Autoscaling min CU set appropriately for prod load
- [ ] Scale-to-zero disabled if sub-10ms latency required

## Deployment
- [ ] Deployed via DABs + GitHub Actions (not manual upload)
- [ ] `bundle run` executed after `bundle deploy` (app restarted)
- [ ] GitHub deployment protection enabled (requires approver for prod)
- [ ] .gitignore excludes node_modules, .venv, __pycache__ (but NOT frontend/dist)

## App Configuration
- [ ] App listens on `0.0.0.0:8000`
- [ ] DATABRICKS_HOST has https:// prefix handling
- [ ] app.yaml resources match prod workspace (warehouse ID, Lakebase project)
- [ ] Multiple Lakebase databases use valueFrom (not default PG* vars)

## Logging & Monitoring
- [ ] Structured logs written to Delta table (not just stdout)
- [ ] /logz endpoint accessible for live debugging
- [ ] Cost tag applied for budget tracking
- [ ] SQL alert configured for permission changes on the app

## Data & Governance
- [ ] UC tables exist with correct schema in prod
- [ ] Metric views created in prod (if referenced by the app)
- [ ] SQL functions deployed to prod (if referenced)
- [ ] Row filters / column masks tested with OBO auth

## Quality
- [ ] Peer review completed (at least one other developer)
- [ ] Tested in test/UAT environment before prod
- [ ] Error handling covers: Lakebase connection failures, token expiry, missing env vars
- [ ] App handles compute shutdown gracefully (no data loss)
