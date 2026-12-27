# Deployment

## GitHub Pages

The `Pages` workflow exports Next.js with `NEXT_PUBLIC_PAGES_DEMO=true` and a base path derived from the repository name. It uploads only the static `out` directory. The default publishing source is **Deploy from a branch → gh-pages → / (root)** in Settings → Pages. The branch contains only the static export and a `.nojekyll` marker. GitHub serves the site at [the project URL](https://iasvenu07.github.io/Healtest-ai/).

Pushes to `main` build an artifact for review. To update the branch after verifying the preview, publish the export from a clean working tree with your own GitHub credentials. The following command uses the existing origin, updates only `gh-pages` and preserves its history.

```sh
npx --yes gh-pages@6.3.0 --dist frontend-dashboard/out --branch gh-pages --nojekyll
```

For automatic deployment instead, change the Pages source to **GitHub Actions**, create the repository variable `PAGES_USE_ACTIONS` with the value `true`, and run **Actions → Pages → Run workflow**. Subsequent pushes to `main` then deploy through Actions.

No backend secrets belong in Pages settings or JavaScript. The preview remains independent of customer databases. Its sample repair decisions reset on reload. The eight Excel downloads are static files under `frontend-dashboard/public/samples/`. After changing `frontend-dashboard/app/samples.json`, run `.venv/bin/python scripts/sample_reports.py` and commit the updated workbooks before rebuilding.

## Check the preview locally

From the project root with the dependencies installed, run the commands below. The browser check serves the export on a temporary loopback port under the repository path.

```sh
NEXT_PUBLIC_PAGES_DEMO=true PAGES_BASE_PATH=/Healtest-ai npm --prefix frontend-dashboard run build
.venv/bin/python tests/pages.py
```

To check the deployed site with the same browser test, set `PAGES_URL=https://iasvenu07.github.io/Healtest-ai/` when running `.venv/bin/python tests/pages.py`.

To start the server dashboard after exporting the preview, run the ordinary dashboard build again without these two variables. A fork with a different repository name should also update the project links and test path.

## Full application

Use a Linux server with Docker and sufficient storage for Chromium, the build images, PostgreSQL and application data. Copy `.env.example` to `.env`, configure synthetic staging access and set `DB_PASSWORD` before the first database initialization. Run `docker compose up --build -d`.

The Compose ports bind to localhost. Put an HTTPS reverse proxy in front of the dashboard on port 3000, preserving its `/api` path. Set `APP_URL` to that public origin. Keep the database and Redis private and retain their volumes. Do not point the static Pages site directly at this API; its cookie and proxy configuration is designed for the server dashboard.

Back up PostgreSQL before upgrades. Verify account isolation, the built-in checkout fixture, a real staging scenario, report downloads and signed Stripe test events after deployment. Public signup, email verification, password recovery, worker isolation and retention need further production engineering.

## Maintenance

Pull reviewed changes, install dependencies from the lockfile, run verification and rebuild the application. Review CI failures before merging. Verify the published URL after updating the Pages branch. Secrets and database backups stay outside Git history. The current dependency versions reflect the verified workspace and must resolve in the deployment package registries.
