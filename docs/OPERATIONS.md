# HealTest AI operations

A regression testing MVP with separate customer workspaces. FastAPI drives Chromium through Playwright. The separate Java 17 SDK adds CSS locator recovery to Selenium projects. The Next.js dashboard uses the API through a same-origin proxy.

## Run locally

With Python 3.12, Node 24 and Chromium installed at /usr/bin/chromium, run these commands from the project root. Set CHROMIUM to override the executable path.

```sh
python3 -m venv .venv
.venv/bin/pip install -r backend-ai/requirements.txt
npm --prefix frontend-dashboard ci
npm --prefix frontend-dashboard run build
./start.sh
```

Visit http://localhost:3000 and http://127.0.0.1:8100/docs. Local storage defaults to healtest.db in the working directory. Alternatively run `docker compose up --build` for PostgreSQL 16, Redis 7, the dashboard and a Chromium-equipped API container.

## First run

Create an account with an email and a password of at least ten characters. If the operator set WORKSPACE_TOKEN, enter it as the invitation code.

1. The demo workspace displays illustrative metrics and sample rows. Choose **New test suite**, leave the login demo selected and click **Generate and run**. This creates a real Chromium run in My workspace.
2. Select **Run again**. The fixture changes the button ID from #sign-in to #login-submit. The browser first tries the original selector. The matcher requires semantic evidence, a score of at least 0.75 and a clear lead over other candidates. A successful retry appears as Healed.
3. Open **Healing queue** and approve the change. Open the healed run in **Test runs** and run it again. Approval applies to exports and future replays of that run. Rejection leaves the original selector intact. Future executions may propose the same repair again.
4. Download a workbook from **Reports**. The details view also offers Python page objects for successful runs. To run these independently install pytest-playwright and its browser, then run pytest on the exported file.

## Configuration

Copy .env.example to .env or export environment variables before starting the API. Docker Compose also reads a root .env file.

| Variable | Purpose |
| --- | --- |
| WORKSPACE_TOKEN | Optional signup invitation. Set before granting access. This does not grant access to existing accounts. |
| STAGING_HOSTS | Exact comma-separated HTTPS hosts, including any permitted asset hosts. Only use controlled staging environments. |
| OPENAI_API_KEY | Enables custom story planning and model verification of suggested repairs. The built-in demo always runs offline. |
| MODEL | Defaults to gpt-4o-mini. |
| DATABASE_URL | SQLAlchemy connection URL. Compose configures PostgreSQL automatically. |
| REDIS_URL | Enables one-hour caching keyed by project, URL, selector, baseline and current candidate set. |
| DB_PASSWORD | Set a URL-safe database password for Compose before first startup. |

The model receives user stories and selected page metadata. Generated steps are typed actions against controls captured separately at each stage. Use synthetic data and disposable accounts. Story text, test inputs, page fingerprints and screenshots can be persisted. Browser actions can change staging data. The host filter is a convenience guard, not a network sandbox. Run only against trusted sites on a restricted network. Keep the app private. Production deployment needs isolated workers with enforced egress controls, login throttling, email verification, password recovery, secret management and retention rules.

## Java SDK

For authenticated SDK calls, sign in through POST /auth/login with email and password as JSON. Store the resulting ht_session cookie value in HEALTEST_SESSION for the Java process. It expires after eight hours. Keep it private.

Run `mvn -f runner-sdk-java/pom.xml package` with Maven and JDK 17. Add the resulting library and its dependencies to a Selenium project. Capture a fingerprint while the element still exists, store it and reuse it after a frontend update.

```java
var smart = new com.healtest.SmartDriver(driver,
    java.net.URI.create("http://127.0.0.1:8100/heal-locator"), "checkout");
var baseline = smart.snapshot().stream()
    .filter(f -> "#sign-in".equals(f.get("selector"))).findFirst().orElseThrow();
// On the updated page
smart.find("#sign-in", baseline).click();
try (var stream = new java.io.FileOutputStream("results.xlsx")) {
    smart.export(stream);
}
```

SDK workbooks track lookups locally. The dashboard lists runs executed by the Python service. The SDK uses the shared healing endpoint without uploading its run history.

## Checks and scope

Run `cd backend-ai && ../.venv/bin/python -m unittest -v` with the workspace token unset. Tests use a separate test.db and local Chromium. They exercise the baseline, healing, workbook, review, replay, exported code and ambiguous-match rejection.

Tests also cover four pages, account isolation, session revocation and a locally signed Stripe webhook with mocked provider APIs. They do not contact Stripe.

## Multi-page workflows

Select the checkout story in the built-in demo to navigate through login, catalog, checkout and order confirmation. Replay changes the sign-in locator. Stage numbers appear in run details and page URLs in the Excel workbook.

For custom staging sites configure OPENAI_API_KEY and STAGING_HOSTS. Write up to 12 instructions, one per line. Each nonfinal instruction should finish with a navigation or a visible page transition. For example, using disposable test data only:

    Enter the test login details and click Sign in.
    Select the sample product and click Buy now.
    Fill in London as the city and submit the sandbox order.
    Verify the heading contains Order confirmed.

Each instruction is planned after the previous one executes in the same tab and browser context. If a transition times out, open the failed run or its Excel report and look for **wait for page**. Inspect the previous action, correct the scenario if needed and retry. Retrying a failed generation plans the scenario again from the start. The final stage must include a visible or text assertion. Replays expect the same stage URLs. Dynamic order IDs, redirects, pop-ups, cross-origin frames, CAPTCHAs and MFA may require a custom runner. Never use production checkout or real login details.

## Customer workspaces

Each account owns its runs, review queue, exports and usage. The shared sample workspace is illustrative. Earlier unowned records remain in the original runs table, inaccessible through customer endpoints. No customer automatically inherits earlier data. New records use customer_runs. There is no team sharing. The host allowlist and model credentials belong to the server operator and apply across accounts. Keep registration restricted to trusted testers. Signing in or out reloads other dashboard tabs in browsers with BroadcastChannel support. Each browser profile shares its session cookie across tabs. Use separate profiles for simultaneous customers.

## Stripe subscriptions

Billing is opt-in. When unconfigured, no payments or monthly limits apply. Configure a test environment first.

1. Create a recurring price in Stripe. Enable the Stripe customer portal with your desired cancellation and payment settings.
2. Set APP_URL to the dashboard origin, STRIPE_SECRET_KEY to the server key and STRIPE_PRICE_ID to the recurring price ID. Use HTTPS in hosted environments.
3. Send checkout.session.completed and customer.subscription.created, updated and deleted events to the public dashboard path /api/billing/webhook. For local testing use `stripe listen --forward-to http://localhost:3000/api/billing/webhook`. Set STRIPE_WEBHOOK_SECRET to that endpoint's signing secret.
4. Restart the app. Use Settings to upgrade through hosted Checkout and manage subscriptions through the portal. After a successful Checkout return the dashboard requests an updated plan from Stripe through the server. Use **Settings → Refresh plan** if a webhook is delayed. The server looks up the signed-in account’s stored customer ID and checks the configured price. A return URL alone cannot grant Pro. If Stripe is unavailable, the last confirmed plan stays in effect. Keep webhooks enabled for renewals and cancellations.
5. FREE_MONTHLY_RUNS defaults to 30 attempts per UTC calendar month. Generation and replay attempts count, including failures. Standalone SDK lookups are separate. Active and trialing subscriptions for the configured price remove the cap. Cancellation at period end retains access while Stripe reports active.

Before accepting real payments, validate checkout, renewals, payment failures, cancellation and webhook delivery in Stripe test mode. GitHub PR automation and scheduled CI remain outside this version.

## Repeating the verification

- Start the dashboard as described above. Run `.venv/bin/python tests/browser.py` on a disposable local instance without a signup invitation. It creates a synthetic account and two runs, exercises the four-page demo, tests sign-out across tabs and opens the downloaded workbook. To test a different local port, set `DASHBOARD_URL` to the local app origin.
- From backend-ai run `../.venv/bin/python -m unittest -v`. Set TEST_DATABASE_URL to an isolated PostgreSQL SQLAlchemy URL to exercise PostgreSQL instead of test.db. Set REDIS_URL to enable the real cache test. These tests create records. Never target a production database.
- The Java smoke harness is in runner-sdk-java/src/test/java/com/healtest/Smoke.java. Run its main method with the SDK and its Maven dependencies on the test classpath. It supplies a simulated WebDriver and a local HTTP endpoint. A real Selenium project should provide its own logging implementation.
- See [verification](../VERIFICATION.md) for coverage, external dependencies and remaining deployment checks.
