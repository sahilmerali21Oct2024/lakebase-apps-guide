# Authentication Patterns

## Two Identities Per App

Every Databricks App has two authentication models available. Use both -- they serve different purposes.

### App Service Principal (SP)

Auto-created per app. Credentials injected via environment variables:
- `DATABRICKS_CLIENT_ID`
- `DATABRICKS_CLIENT_SECRET`

**Use for:**
- Lakebase reads and writes (connection uses SP OAuth token)
- Background tasks, scheduled refreshes
- Writing audit logs and app state
- External API calls (dbt, Epic, etc.)

**Limitation:** All users share the same permissions. No per-user access control.

### On-Behalf-Of (OBO) User Auth

User's OAuth token forwarded via HTTP header on every request:
```python
user_token = request.headers.get('x-forwarded-access-token')
```

**Use for:**
- Querying UC tables (row filters, column masks apply automatically)
- Any action that should respect per-user permissions
- Audit trail of who did what

**Important:** Requires explicit OAuth scope declarations in `app.yaml`:
```yaml
user_api_scopes:
  - sql              # Query SQL Warehouses
  - files.files      # Read/write UC Volumes
  - dashboards.genie # Genie API access
```

If no scopes are declared, the app gets only `iam.access-control:read` and `iam.current-user:read` -- which cannot access data or compute.

## Decision Matrix

| Operation | Auth | Why |
|---|---|---|
| Read UC tables for display | OBO | UC permissions apply per user |
| Write to Lakebase (user input, state) | SP | Lakebase connection uses SP credentials |
| Query SQL Warehouse for reports | OBO | Results respect user's data access |
| Background job / refresh | SP | No user context available |
| External API call | SP | App-level credential |
| Log user actions | OBO (read who) + SP (write log) | Know who, persist with SP |

## Standard Code Pattern

```python
import os
from databricks.sdk import WorkspaceClient

# Detect environment
IS_DEPLOYED = bool(os.environ.get("DATABRICKS_APP_NAME"))

def get_sp_client() -> WorkspaceClient:
    """Service Principal client -- always available."""
    if IS_DEPLOYED:
        return WorkspaceClient()  # Auto-injected SP credentials
    else:
        profile = os.environ.get("DATABRICKS_PROFILE", "DEFAULT")
        return WorkspaceClient(profile=profile)

def get_obo_client(request) -> WorkspaceClient:
    """On-Behalf-Of client -- from user's forwarded token."""
    token = request.headers.get('x-forwarded-access-token')
    if not token:
        raise ValueError("No user token -- is this running in Databricks Apps?")
    host = os.environ.get("DATABRICKS_HOST", "")
    if host and not host.startswith("http"):
        host = f"https://{host}"
    return WorkspaceClient(token=token, host=host)

def get_oauth_token() -> str:
    """Get SP OAuth token for Lakebase connection."""
    client = get_sp_client()
    auth = client.config.authenticate()
    if auth and "Authorization" in auth:
        return auth["Authorization"].replace("Bearer ", "")
    raise ValueError("Failed to get OAuth token")
```

## Security Best Practices

1. Never log, print, or write tokens to files
2. Request only minimum required scopes
3. Grant `CAN MANAGE` only to trusted developers (1-2 people)
4. Grant `CAN USE` to end users via Entra groups
5. Implement structured audit logs for every action performed on behalf of users
6. Enforce peer review before production deployment
