"""
Standard Lakebase connection pattern with OAuth token refresh.
Copy this into your app's server/ directory and import the `db` singleton.

Usage:
    from server.db import db

    async def get_data():
        pool = await db.get_pool()
        if pool is None:
            return []  # Demo mode or Lakebase not configured
        async with pool.acquire() as conn:
            return await conn.fetch("SELECT * FROM my_table LIMIT 10")
"""

import os
import asyncio
import asyncpg
from typing import Optional
from databricks.sdk import WorkspaceClient


def get_oauth_token() -> str:
    """Get OAuth token from the app's Service Principal."""
    is_deployed = bool(os.environ.get("DATABRICKS_APP_NAME"))
    if is_deployed:
        w = WorkspaceClient()
    else:
        profile = os.environ.get("DATABRICKS_PROFILE", "DEFAULT")
        w = WorkspaceClient(profile=profile)
    auth = w.config.authenticate()
    if auth and "Authorization" in auth:
        return auth["Authorization"].replace("Bearer ", "")
    raise ValueError("Failed to get OAuth token for Lakebase")


class LakebasePool:
    """Async connection pool with automatic OAuth token refresh."""

    def __init__(self):
        self._pool: Optional[asyncpg.Pool] = None
        self._refresh_task: Optional[asyncio.Task] = None
        self._demo_mode = False

    async def get_pool(self) -> Optional[asyncpg.Pool]:
        """Get or create the connection pool."""
        if not os.environ.get("PGHOST"):
            self._demo_mode = True
            return None

        if self._pool is None:
            await self._create_pool()
            # Start background token refresh (every 45 min)
            self._refresh_task = asyncio.create_task(self._refresh_loop())

        return self._pool

    async def _create_pool(self):
        """Create a new connection pool with a fresh token."""
        try:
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
        except Exception as e:
            print(f"Lakebase connection failed: {e}")
            self._demo_mode = True

    async def _refresh_loop(self):
        """Refresh the OAuth token every 45 minutes (before 1-hour expiry)."""
        while True:
            await asyncio.sleep(45 * 60)
            try:
                if self._pool:
                    await self._pool.close()
                    self._pool = None
                await self._create_pool()
                print("Lakebase token refreshed successfully")
            except Exception as e:
                print(f"Lakebase token refresh failed: {e}")

    @property
    def is_demo_mode(self) -> bool:
        return self._demo_mode

    async def close(self):
        """Cleanup on app shutdown."""
        if self._refresh_task:
            self._refresh_task.cancel()
        if self._pool:
            await self._pool.close()


# Singleton -- import this in your routes
db = LakebasePool()
```
