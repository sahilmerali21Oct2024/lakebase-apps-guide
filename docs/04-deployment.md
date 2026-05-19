# Deployment

## Golden Rule: Deploy from Git, Never Manually

Manual deploys (upload files via UI → deploy) skip env var injection and cause the app to run with stale or missing environment variables. Always use DABs + GitHub Actions.

### The Env Var Injection Problem

`databricks bundle deploy` uploads code and updates resources **but does NOT restart the app**. You must also run `databricks bundle run` to restart with new code and fresh env vars. Skipping this step is the #1 cause of "my app works in dev but breaks in prod."

## One Repo Per App

```
my-app/
├── databricks.yml              # Bundle configuration
├── app.yaml                    # App config (command, env, resources)
├── app.py                      # Entry point
├── requirements.txt            # Dependencies
├── server/                     # Backend code
├── frontend/                   # React app (if applicable)
│   └── dist/                   # Built frontend
├── .gitignore
└── .github/
    └── workflows/
        └── deploy.yml
```

## databricks.yml (Multi-Environment)

```yaml
bundle:
  name: my-app

targets:
  dev:
    workspace:
      host: https://workspace-dev.cloud.databricks.com
    resources:
      apps:
        my-app:
          source_code_path: .
          config:
            command:
              - python
              - -m
              - uvicorn
              - app:app
              - --host
              - "0.0.0.0"
              - --port
              - "8000"

  prod:
    workspace:
      host: https://workspace-prod.cloud.databricks.com
    resources:
      apps:
        my-app:
          source_code_path: .
          config:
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

## GitHub Actions

```yaml
name: Deploy App
on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: prod
    steps:
      - uses: actions/checkout@v4
      - uses: databricks/setup-cli@main

      - name: Build frontend
        run: cd frontend && npm ci && npm run build

      - name: Validate
        run: databricks bundle validate -t prod

      - name: Deploy
        run: databricks bundle deploy -t prod

      - name: Restart app
        run: databricks bundle run -t prod my-app

      - name: Wait for app
        run: |
          for i in $(seq 1 30); do
            STATUS=$(databricks apps get my-app -o json | jq -r '.app_status.state')
            if [ "$STATUS" = "RUNNING" ]; then echo "App running"; exit 0; fi
            sleep 10
          done
          echo "App did not reach RUNNING state" && exit 1

    env:
      DATABRICKS_HOST: ${{ vars.DATABRICKS_HOST }}
      DATABRICKS_CLIENT_ID: ${{ vars.DATABRICKS_CLIENT_ID }}
```

## Promotion Flow

```
Feature branch → PR → Review → Merge to main
    ↓
GitHub Actions auto-deploys to dev
    ↓
Team validates in dev
    ↓
Manual workflow_dispatch deploys to prod
    ↓
GitHub deployment protection requires approver
    ↓
App deployed + restarted in prod
```

## Binding Existing Apps

If an app already exists (created via UI), bind it to your bundle:

```bash
databricks bundle deployment bind my-app --target prod
```

Sync server-side config into `databricks.yml` to avoid conflicts.

## .gitignore (Critical)

```gitignore
__pycache__/
*.py[cod]
.venv/
.env
node_modules/
.databricks/
.DS_Store
# DO NOT exclude frontend/dist -- it's needed for deployment
```
