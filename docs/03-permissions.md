# Permissions

## App Permission Levels

| Level | Can Do | Give To |
|---|---|---|
| **CAN MANAGE** | Edit app, manage permissions, deploy, delete | App owner + 1 backup developer |
| **CAN USE** | Open and interact with the app | End users, Entra groups |

## App SP Grants

When you add a Lakebase resource, Databricks auto-creates a Postgres role for the SP with CONNECT and CREATE. For UC access:

```sql
-- UC grants for the app SP (background operations)
GRANT USE CATALOG ON CATALOG <catalog> TO `<app-sp-client-id>`;
GRANT USE SCHEMA ON SCHEMA <catalog>.<schema> TO `<app-sp-client-id>`;
GRANT SELECT ON TABLE <catalog>.<schema>.<table> TO `<app-sp-client-id>`;

-- If the app writes (audit logs, state)
GRANT MODIFY ON TABLE <catalog>.<schema>.<app_state_table> TO `<app-sp-client-id>`;

-- UC Volumes (file serving)
GRANT READ VOLUME ON VOLUME <catalog>.<schema>.<volume> TO `<app-sp-client-id>`;
```

For Lakebase:
```sql
-- Inside Lakebase (Postgres)
GRANT SELECT, INSERT, UPDATE ON <schema>.<table> TO "<app-sp-client-id>";
GRANT USAGE ON SCHEMA <schema> TO "<app-sp-client-id>";
```

**Rule:** SP gets minimum grants for app infrastructure. User data reads go through OBO.

## User Access Patterns

### Restricted App (default)
Only explicitly approved users can access. Use for sensitive apps (financial reporting, PHI data).

### Organization-Wide App
All account users get CAN USE. Use for broad tools (Hospital Control Tower, internal dashboards).

### Entra Group Sharing
Share with Entra groups for role-based access. With AIM enabled, you can share with any Entra group -- users get JIT-provisioned on first access.

## Lakebase Role Cleanup

When removing a Lakebase resource from an app:
- If you have CAN MANAGE on the Lakebase project: Databricks auto-cleans the Postgres role
- If you don't: the role persists and requires manual cleanup

Always ensure the app owner has CAN MANAGE on the Lakebase project.
