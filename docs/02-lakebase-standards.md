# Lakebase Standards

## Project and Database Strategy

### Recommended: One Shared Project, One Database Per App

```
Lakebase Project: apps-lakebase-prod
├── xray_db           (X-Ray Financial Reporting)
├── ema_db            (EMA Patient Scheduling)
├── emma_db           (EMMA Surgical Inventory)
├── provider_prefs_db (Provider Preferences)
├── ohif_db           (OHIF Viewer)
└── shared_db         (Cross-app state, lookups)
```

**Why not one project per app?** Lakebase projects have a limit per workspace. Shared infrastructure (autoscaling config, backups, networking) is simpler with one project.

**Why not one database for everything?** Schema collisions, permission sprawl, harder to reason about ownership.

## Test vs Prod (Critical)

**Separate Lakebase projects for each environment. Always.**

| Environment | Lakebase Project | Why |
|---|---|---|
| Dev | `apps-lakebase-dev` | Developers can break things freely |
| Test/UAT | `apps-lakebase-test` | Validation before prod |
| Prod | `apps-lakebase-prod` | Production data, production users |

**Never share a project across environments.** This is the #1 source of deployment pain. Connection strings (`PGHOST`, `PGPORT`) differ between projects. Sync table configurations are project-scoped. A schema change in dev shouldn't break prod.

### What Goes Wrong Without Separation

- Synced tables in dev point to dev Delta tables. If the same project is used for prod, the synced tables serve dev data to prod users.
- Lakebase roles created by the dev app SP persist and may conflict with prod app SP roles.
- Autoscaling settings optimized for dev (low min CU) may cause latency in prod under load.

## Connection Configuration

### Never Hardcode Connection Strings

```python
# BAD
conn = asyncpg.connect(host="my-lakebase-abc123.cloud.databricks.com", port=5432)

# GOOD
conn = await asyncpg.connect(
    host=os.environ["PGHOST"],
    port=int(os.environ.get("PGPORT", "5432")),
    database=os.environ["PGDATABASE"],
    user=os.environ["PGUSER"],
    password=get_oauth_token(),  # Refresh every 45 min
    ssl="require",
)
```

### OAuth Token Refresh

Lakebase uses OAuth tokens that expire after ~1 hour. Your app must refresh the connection.

```python
import asyncpg
import asyncio
from typing import Optional

class LakebasePool:
    def __init__(self):
        self._pool: Optional[asyncpg.Pool] = None
        self._refresh_task: Optional[asyncio.Task] = None

    async def get_pool(self) -> asyncpg.Pool:
        if self._pool is None:
            await self._create_pool()
            self._refresh_task = asyncio.create_task(self._refresh_loop())
        return self._pool

    async def _create_pool(self):
        token = get_oauth_token()
        self._pool = await asyncpg.create_pool(
            host=os.environ["PGHOST"],
            port=int(os.environ.get("PGPORT", "5432")),
            database=os.environ["PGDATABASE"],
            user=os.environ["PGUSER"],
            password=token,
            ssl="require",
            min_size=2,
            max_size=10,
        )

    async def _refresh_loop(self):
        """Refresh token every 45 minutes (before 1-hour expiry)."""
        while True:
            await asyncio.sleep(45 * 60)
            try:
                if self._pool:
                    await self._pool.close()
                await self._create_pool()
            except Exception as e:
                print(f"Token refresh failed: {e}")

db = LakebasePool()
```

## app.yaml Resource Configuration

### Single Lakebase Database

```yaml
resources:
  - name: main_db
    database:
      project: "apps-lakebase-prod"
      database: "xray_db"
      permission: READ_WRITE
```

This auto-injects: `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGSSLMODE`, `PGAPPNAME`

### Multiple Databases

Use `valueFrom` -- don't rely on default `PG*` vars:

```yaml
resources:
  - name: app_db
    database:
      project: "apps-lakebase-prod"
      database: "xray_db"
      permission: READ_WRITE
  - name: shared_db
    database:
      project: "apps-lakebase-prod"
      database: "shared_db"
      permission: READ_WRITE

env:
  - name: APP_DB_HOST
    valueFrom: app_db
  - name: SHARED_DB_HOST
    valueFrom: shared_db
```

## Synced Tables (Lakehouse → Lakebase)

Use synced tables to push Delta gold tables into Lakebase for low-latency serving.

### When to Use Synced Tables

- Point lookups that need sub-10ms latency (e.g., OHIF image path resolution)
- Data that originates in the Lakehouse but needs to be served to an app
- Read-heavy patterns where the app queries a Lakebase projection of Delta data

### When NOT to Use Synced Tables

- Data the app creates and manages itself (user input, app state, session data) -- write directly to Lakebase
- Data that changes in real-time from the app side -- synced tables are one-directional (Delta → Lakebase)

### Sync Modes

| Mode | Behavior | Best For |
|---|---|---|
| Snapshot | Periodic full refresh | Small-to-medium tables, infrequent changes |
| Continuous | Near-real-time incremental sync | Large tables with frequent updates |

### Sync Configuration Per Environment

Sync tables must be configured separately in each environment. The sync in dev points to dev Delta tables; prod sync points to prod Delta tables. There is no automatic promotion.

## UC Registration

Register Lakebase databases in Unity Catalog for governance:
- Lineage tracking between Delta tables and Lakebase projections
- Audit logging of Lakebase queries via `system.access.audit`
- Permission management through UC grants

## Autoscaling Configuration

| Environment | Min CU | Max CU | Scale to Zero |
|---|---|---|---|
| Dev | 0.5 | 2 | Yes (save cost) |
| Test | 0.5 | 4 | Yes |
| Prod | 1 | 8+ (based on load) | Depends on latency requirements |

For apps that need consistent sub-10ms latency (OHIF Viewer, EMA Scheduling), don't enable scale-to-zero in prod -- cold start adds seconds.
