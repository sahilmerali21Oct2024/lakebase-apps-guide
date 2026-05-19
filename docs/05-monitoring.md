# Monitoring & Logging

## The Problem

Databricks Apps logs to stdout/stderr are **not persisted when app compute shuts down**. If you only log to stdout, your logs disappear.

## Three Logging Layers

### 1. Quick Debugging: /logz

Append `/logz` to your app URL for live logs:
```
https://my-app-1234567890.cloud.databricksapps.com/logz
```

Good for real-time debugging. Not persistent.

### 2. Persistent Logs: Write to Delta

```python
from datetime import datetime
import json

def log_event(spark, app_name: str, user: str, action: str, details: dict):
    row = {
        "timestamp": datetime.utcnow().isoformat(),
        "app_name": app_name,
        "user": user,
        "action": action,
        "details": json.dumps(details),
        "level": "INFO",
    }
    spark.createDataFrame([row]).write.mode("append") \
        .saveAsTable("platform.app_logs.events")
```

### 3. Security Audit: system.access.audit

```sql
-- Who accessed which apps
SELECT event_date, user_identity.email, action_name
FROM system.access.audit
WHERE service_name = 'apps'
  AND event_date >= CURRENT_DATE() - 7

-- Permission changes
SELECT event_time, user_identity.email, request_params
FROM system.access.audit
WHERE action_name = 'changeAppsAcl'

-- Actions performed on behalf of users (OBO)
SELECT event_date,
  identity_metadata.acting_resource AS app_id,
  user_identity.email AS user_email,
  service_name, action_name
FROM system.access.audit
WHERE identity_metadata.acting_resource IS NOT NULL
  AND event_date >= CURRENT_DATE() - 7
```

## Cost Tracking

Tag apps and query `system.billing.usage`:

```sql
SELECT
  usage_date,
  custom_tags['app'] as app_name,
  SUM(usage_quantity * list_price) as dollars
FROM system.billing.usage
WHERE custom_tags['app'] IS NOT NULL
  AND usage_date >= DATE_TRUNC('month', CURRENT_DATE())
GROUP BY 1, 2
ORDER BY 1
```

## App Viewers

The Insights tab in the App UI shows unique user access events. One record per user per app (overwrites on subsequent visits). Not queryable via SQL -- UI only.

## Recommended Monitoring Setup

1. **Delta log table** for application events (created by the app itself)
2. **SQL Alert** on `system.access.audit` for permission changes on apps
3. **SQL Alert** on `system.billing.usage` for cost threshold per app
4. **Genie Space** (meta) over the Delta log table for natural language log queries
