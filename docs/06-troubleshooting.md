# Troubleshooting

## "App Not Available" in Browser

**Cause:** App not listening on `0.0.0.0:8000`.

**Fix:** Ensure your app.yaml command binds to the correct host and port:
```yaml
command:
  - python
  - -m
  - uvicorn
  - app:app
  - --host
  - "0.0.0.0"
  - --port
  - "8000"
```

Flask apps: `app.run(host="0.0.0.0", port=8000)`

## OAuth Handshake Fails (302 Redirect Loop)

**Cause:** The app is running but the browser-side OAuth flow fails. Common on CSP-enabled workspaces.

**Check:**
1. Do other apps on this workspace work? If yes, it's app-specific (host/port issue).
2. Is OBO auth enabled for this workspace? Check Settings → Previews.
3. Are pop-ups blocked? OAuth requires a pop-up for the consent flow.

## Environment Variables Not Injected

**Cause:** App was deployed manually (code uploaded + deploy via UI) instead of via DABs.

**Fix:** Always use `databricks bundle deploy` + `databricks bundle run`. The bundle process handles resource binding and env var injection. Manual deploys skip this.

**Verification:** Add this to your app startup:
```python
import os
print("=== ENV VARS ===")
for k, v in sorted(os.environ.items()):
    if any(x in k for x in ['PG', 'DATABRICKS', 'DB_']):
        print(f"{k}={v[:20]}...")
```

Check via `/logz` on the app URL.

## Lakebase Connection Fails

### "Public access is not allowed for workspace"

**Cause:** Workspace has public access disabled and the Lakebase PostgREST call is routing through a public network path.

**Fix:** Configure the front-end Private Link for performance-intensive services. Lakebase autoscaling uses a regional ingress that requires its own Private Link endpoint.

### Token Expired (asyncpg connection error)

**Cause:** OAuth tokens expire after ~1 hour. The connection pool holds stale tokens.

**Fix:** Implement the token refresh pattern (see [02-lakebase-standards.md](02-lakebase-standards.md)).

### SP Role Not Found in Lakebase

**Cause:** The Lakebase resource was removed and re-added, creating a new SP role. The old role's tables aren't accessible by the new role.

**Fix:** Manually grant the new SP role access to existing tables:
```sql
GRANT ALL ON ALL TABLES IN SCHEMA <schema> TO "<new-sp-client-id>";
```

## Deployment Succeeds But App Serves Old Code

**Cause:** `databricks bundle deploy` does NOT restart the app. Old code continues running.

**Fix:** Always run `databricks bundle run <app-name>` after deploy.

## Lakebase Works in Test But Fails in Prod

**Common causes:**
1. Different Lakebase project in prod (connection strings differ)
2. Synced tables not configured in prod (only exist in test)
3. Lakebase schema doesn't exist in prod (tables created in test only)
4. SP role not granted access in prod Lakebase
5. Network configuration differs (prod may have Private Link, test doesn't)

**Prevention:** Use the [pre-prod checklist](07-pre-prod-checklist.md).

## "Insufficient Scope" Error

**Cause:** App requests a scope that isn't declared in `user_api_scopes` in app.yaml.

**Fix:** Add the required scope:
```yaml
user_api_scopes:
  - sql
  - files.files
```

Note: Workspace admins can restrict available scopes under Settings → Development → Apps.

## DATABRICKS_HOST Missing https://

**Cause:** In Databricks Apps, `DATABRICKS_HOST` is just the hostname (no scheme). SDK calls fail.

**Fix:**
```python
host = os.environ.get("DATABRICKS_HOST", "")
if host and not host.startswith("http"):
    host = f"https://{host}"
```
