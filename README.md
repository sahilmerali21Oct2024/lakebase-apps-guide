# Databricks Apps + Lakebase Best Practices Guide

Production patterns for building Databricks Apps backed by Lakebase, distilled from real deployments at a top-5 US hospital system (50+ apps, 7+ Lakebase-backed production apps).

## What's In This Repo

```
├── docs/
│   ├── 01-authentication.md        # OBO vs SP auth patterns
│   ├── 02-lakebase-standards.md    # Project/DB/schema strategy, test vs prod
│   ├── 03-permissions.md           # App SP grants, user access, UC integration
│   ├── 04-deployment.md            # DABs + GitHub Actions, env promotion
│   ├── 05-monitoring.md            # Logging, audit, cost tracking
│   ├── 06-troubleshooting.md       # Common issues and fixes
│   └── 07-pre-prod-checklist.md    # Go-live checklist
├── templates/
│   ├── app.yaml                    # Standard app.yaml with Lakebase resource
│   ├── databricks.yml              # Multi-env DAB config
│   └── lakebase-connection.py      # OAuth token refresh pattern
├── examples/
│   ├── python-fastapi/             # Complete FastAPI + Lakebase example
│   └── node-appkit/                # Complete AppKit + Lakebase example
└── .github/
    └── workflows/
        └── deploy.yml              # CI/CD template
```

## Quick Links

| I need to... | Go to |
|---|---|
| Understand OBO vs SP auth | [01-authentication.md](docs/01-authentication.md) |
| Set up Lakebase for my app | [02-lakebase-standards.md](docs/02-lakebase-standards.md) |
| Configure permissions correctly | [03-permissions.md](docs/03-permissions.md) |
| Deploy from Git to prod | [04-deployment.md](docs/04-deployment.md) |
| Set up logging and monitoring | [05-monitoring.md](docs/05-monitoring.md) |
| Debug a broken app | [06-troubleshooting.md](docs/06-troubleshooting.md) |
| Go-live checklist | [07-pre-prod-checklist.md](docs/07-pre-prod-checklist.md) |

## Key Principles

1. **OBO for reads, SP for writes.** User-facing data queries go through On-Behalf-Of auth so UC permissions apply automatically. Background operations and Lakebase writes use the app's Service Principal.

2. **Separate Lakebase projects for test and prod.** Never share a Lakebase project across environments. Connection strings differ, sync configs differ, and a mistake in test shouldn't affect prod.

3. **Deploy from Git, never manually.** Use DABs + GitHub Actions. Manual deploys skip env var injection and cause the exact bugs this guide was written to prevent.

4. **The app listens on 0.0.0.0:8000.** Always. The Databricks Apps platform proxy expects this. Binding to localhost or a different port causes "App Not Available" errors.

5. **Log to Delta, not just stdout.** App compute logs are lost on shutdown. Write structured logs to a UC Delta table for persistence.

## References

- [Databricks Apps Docs](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/)
- [Lakebase Docs](https://docs.databricks.com/aws/en/oltp/projects)
- [Apps + Lakebase Integration](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/lakebase)
- [AppKit](https://github.com/databricks/appkit)
- [APX](https://github.com/databricks-solutions/apx)
- [Apps Cookbook](https://github.com/databricks-solutions/databricks-apps-cookbook)
