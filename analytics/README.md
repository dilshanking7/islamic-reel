# Reel analytics foundation

This is an additive, read-only analytics subsystem. It does not import or modify `ig_bot.py`, does not call any publishing endpoint, and does not edit the daily Reel workflow.

## What it records

- Per-Reel metrics that the connected Meta Graph API exposes (for example views/reach, likes, comments, shares, saves, and supported watch-time metrics).
- A timestamped metric snapshot history in `analytics/history.json`.
- A dashboard-ready summary in `analytics/report.json`.
- Optional Gemini recommendations based on aggregated Reel-level metrics.

The collector intentionally does **not** collect commenter identities or DM message contents. Individual viewer identities, exact viewer-level skip timestamps, and precise viewer locations are not exposed by the standard Instagram Insights API.

## Workflow

The separate `.github/workflows/analytics.yml` workflow runs approximately every five days or manually. It uses the existing `IG_ACCESS_TOKEN` and `GEMINI_API_KEY` repository secrets. If Meta permissions or a metric are unavailable, that metric is omitted; publishing is not affected.

Email is optional. Configure repository Actions secrets:
- `REPORT_SMTP_HOST`
- `REPORT_SMTP_PORT` (usually 465 for SSL)
- `REPORT_SMTP_USER`
- `REPORT_SMTP_PASSWORD`
- `REPORT_TO_EMAIL`

For Gmail, use a Google App Password only if the account has 2-Step Verification and App Passwords enabled. Never commit credentials.

## Dashboard

Open `dashboard/index.html` with a local static server after the first successful analytics run. It reads `../analytics/report.json`. The dashboard is a PWA shell, but it is **not deployed or access-protected yet**. Do not publish it publicly: report data is private. Before remote deployment, add authenticated access (for example a private app login or protected hosting) and verify the hosting plan's access controls.

## Self-improvement safety

AI produces recommendations and experiments only. It does not rewrite code, alter the existing Reel workflow, change account settings, or publish a new topic without an explicit creator decision. This protects the currently working upload pipeline and keeps the channel owner in control.
