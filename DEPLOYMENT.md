# TalentIQ Deployment Runbook

Architecture: Vercel (React/Vite) → HTTPS → Render (Flask/Gunicorn) → managed MySQL (TLS) and private S3-compatible storage. Source: GitHub.

## 0. Repository layout

    frontend/    Vercel project root
    backend/     Render service root (rootDir)
    render.yaml  Render Blueprint (at repo root)

## 1. Before you start

- Create a **private** GitHub repository and push this folder.
- Confirm `git status` shows no `.env` files. The root `.gitignore` covers them.
- Rotate any secret that was ever pasted into chat, a ticket, or a commit.

## 2. Managed MySQL

Render does not offer managed MySQL, so use a provider such as Aiven, TiDB Cloud, or PlanetScale.

1. Create a MySQL 8 instance, in the same region as the Render service where possible.
2. Create a dedicated user with rights only on the TalentIQ database. Do not use the admin user.
3. Require TLS and download the provider's CA certificate.
4. Build `DATABASE_URL` as `mysql+pymysql://USER:PASSWORD@HOST:PORT/DBNAME?charset=utf8mb4`. URL-encode special characters in the password.
5. Keep the CA certificate text for `MYSQL_SSL_CA_PEM`.

## 3. Object storage (private resume files)

1. Create a **private** bucket (AWS S3, Cloudflare R2, or Backblaze B2). Block public access and public ACLs.
2. Create an API key scoped to that one bucket with read, write, and delete permissions.
3. Enable default encryption at rest if the provider offers it.
4. Set `S3_ENDPOINT_URL` only for non-AWS providers.

## 4. Backend on Render

1. In Render, choose **New > Blueprint** and select the GitHub repository. Render reads `render.yaml`.
2. Enter each `sync: false` value in the dashboard. Never put them in a file.
3. Set `CORS_ORIGINS` to the exact Vercel URL, for example `https://talentiq.vercel.app`, with no trailing slash.
4. Deploy. The health check is `/api/health`.
5. Check the **Logs** tab for Gunicorn startup and `Running upgrade` lines.

**Before the first deploy**, generate the database migration once against your MySQL instance, from a machine with the production settings:

    cd backend
    flask db migrate -m "initial schema"

Review the generated file in `migrations/versions/`, then commit it. Do not run `flask db upgrade` against production data without a backup.

## 5. Frontend on Vercel

1. In Vercel, choose **Add New > Project** and import the GitHub repository.
2. Set **Root Directory** to `frontend`. Framework preset: Vite.
3. Add `VITE_API_BASE_URL=https://YOUR-RENDER-SERVICE.onrender.com/api` for Production and Preview.
4. Deploy. `vercel.json` handles SPA routing and security headers.

## 6. Environment variables

| Variable | Set in | Secret? | Purpose |
|---|---|---|---|
| `FLASK_CONFIG` | Render | no | `production` |
| `SECRET_KEY` | Render | **yes** | Flask signing (32+ chars) |
| `JWT_SECRET_KEY` | Render | **yes** | JWT signing (32+ chars, different from SECRET_KEY) |
| `DATABASE_URL` | Render | **yes** | MySQL connection string |
| `MYSQL_SSL_CA_PEM` | Render | no | MySQL TLS CA certificate (public) |
| `CORS_ORIGINS` | Render | no | Exact frontend origin, https only |
| `S3_BUCKET`, `S3_ENDPOINT_URL`, `S3_REGION` | Render | no | Storage location |
| `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` | Render | **yes** | Storage credentials |
| `ANTHROPIC_API_KEY` | Render | **yes** | Claude API, server side only |
| `VITE_API_BASE_URL` | Vercel | no (public) | Backend URL baked into the build |

**Never** prefix a secret with `VITE_`. Vite bundles those values into public JavaScript.

## 7. Post-deploy checks

    curl -i https://YOUR-RENDER-SERVICE.onrender.com/api/health
    # expect 200 and {"status":"ok"}

    curl -i -X OPTIONS https://YOUR-RENDER-SERVICE.onrender.com/api/auth/login \
      -H "Origin: https://talentiq.vercel.app" -H "Access-Control-Request-Method: POST"
    # expect Access-Control-Allow-Origin: https://talentiq.vercel.app

    curl -i -X OPTIONS https://YOUR-RENDER-SERVICE.onrender.com/api/auth/login \
      -H "Origin: https://evil.example" -H "Access-Control-Request-Method: POST"
    # expect NO Access-Control-Allow-Origin header

Then test register, login, and `/api/auth/me` from the browser, and confirm one user cannot read another user's records.

## 8. Troubleshooting

| Symptom | Likely cause |
|---|---|
| Deploy fails with "Invalid production configuration" | A required variable is missing or too short. The message lists which ones. |
| Browser shows a CORS error | `CORS_ORIGINS` doesn't exactly match the Vercel URL (protocol or trailing slash). |
| 500 errors on DB calls, SSL in logs | `MYSQL_SSL_CA_PEM` is missing or belongs to a different provider. |
| Frontend throws "VITE_API_BASE_URL is not set" | Variable missing in Vercel. Add it and redeploy. |
| Uploads fail | Bucket name, key pair, or endpoint URL is wrong. |
| Service restarts under load | Out of memory on Starter. Lower `WEB_CONCURRENCY` or move to a paid plan (costs money, needs your approval). |

Logs: Render dashboard → service → **Logs**. Access logs record method, path, status, and duration. Request bodies, passwords, and tokens are not logged.

## 9. Rollback

Render: **Deploys**, pick the last good deploy, then **Rollback**. Vercel: **Deployments**, then **Promote to Production** on an earlier build. Database migrations are not reversed automatically, so test each migration on a copy first.
