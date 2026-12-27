# Deployment

## GitHub Pages

The `Pages` workflow exports Next.js with `NEXT_PUBLIC_PAGES_DEMO=true` and a base path derived from the repository name. It uploads only the static `out` directory. Set repository Settings → Pages → Source to GitHub Actions. Pushes to main and manual workflow dispatches publish the preview.

No backend secrets belong in Pages settings or JavaScript. The preview remains independent of customer databases. Its sample repair decisions reset on reload.

## Check the preview locally

From the project root with the dependencies installed, run the commands below. The browser check serves the export on a temporary loopback port under the repository path.

```sh
NEXT_PUBLIC_PAGES_DEMO=true PAGES_BASE_PATH=/Healtest-ai npm --prefix frontend-dashboard run build
.venv/bin/python tests/pages.py
```

To start the server dashboard after exporting the preview, run the ordinary dashboard build again without these two variables. A fork with a different repository name should also update the project links and test path.

## Full application

Use a Linux server with Docker and sufficient storage for Chromium, the build images, PostgreSQL and application data. Copy `.env.example` to `.env`, configure synthetic staging access and set `DB_PASSWORD` before the first database initialization. Run `docker compose up --build -d`.

The Compose ports bind to localhost. Put an HTTPS reverse proxy in front of the dashboard on port 3000, preserving its `/api` path. Set `APP_URL` to that public origin. Keep the database and Redis private and retain their volumes. Do not point the static Pages site directly at this API; its cookie and proxy configuration is designed for the server dashboard.

Back up PostgreSQL before upgrades. Verify account isolation, the built-in checkout fixture, a real staging scenario, report downloads and signed Stripe test events after deployment. Public signup, email verification, password recovery, worker isolation and retention need further production engineering.

## Maintenance

Pull reviewed changes, install dependencies from the lockfile, run verification and rebuild the application. Review CI failures before merging. Pages publishes from main. Secrets and database backups stay outside Git history. The current dependency versions reflect the verified workspace and must resolve in the deployment package registries.
