# HealTest AI verification

The local dashboard and FastAPI documentation endpoint returned HTTP 200 after restart. The running application uses SQLite. The test PostgreSQL and Redis instances were stopped.

## Passed

- Next.js production build, TypeScript, Python dependency checks, shell syntax and Docker Compose configuration.
- Chromium dashboard registration, sign-out and sign-in, four-page checkout fixture, replay, repair approval, saved run history, search, a 390-pixel overview width check and a downloaded workbook reopened with openpyxl.
- Backend tests against SQLite and the full nine-test suite against PostgreSQL 16.2 with Redis 7. Coverage includes cross-account access denial, invitation enforcement, session revocation, ambiguous matches, cache hits and outages, interrupted execution, screenshots embedded in reports, replay through the final assertion and execution of exported Python.
- Java 17 compilation, retry against a simulated WebDriver and HTTP healing response, and Apache POI workbook readback. The isolated Java harness logged a missing Log4j provider warning. The smoke harness used downloaded jars directly.

## Pages preview

The static Next.js build passed locally with the project path `/Healtest-ai/`. Signed-out Chromium approved and rejected example changes and reset the queue. At 842 × 732 it displayed the five checkout steps, the cart assertion failure and the login repair. The test reopened all eight Excel downloads with openpyxl and checked suite names, results and durations. The overview fit ten viewport widths between 320 and 1280 pixels. The run dialog fit a 390-pixel viewport and retained focus when pressing Tab and Shift+Tab. The browser stayed on the dashboard with no third-party or backend requests. See [the browser check](tests/pages.py) and [deployment steps](docs/DEPLOYMENT.md).

The [published site](https://iasvenu07.github.io/Healtest-ai/) returned HTTP 200. GitHub Pages serves the root of the `gh-pages` branch.

## GitHub checks

The [first Verify run](https://github.com/iasvenu07/Healtest-ai/actions/runs/52059685090) passed the backend suite with Redis, the production dashboard build and the Java package and smoke harness.

## Corrections

Failed generated baselines regenerate before retry so a partial scenario cannot silently pass. A stalled transition records the expected stage in the dashboard and workbook. A regression test stops the checkout before the catalog loads and verifies recovery through the fourth stage. Billing tests cover a direct plan refresh, a lost connection to Stripe and customer isolation using simulated provider responses. Redis connection failures fall back to matching. The dashboard API proxy timeout is five minutes to accommodate longer workflows. Direct Python dependency versions match the verified environment.

## Boundaries

OpenAI structured responses and Stripe provider calls were simulated. Stripe signature validation used a locally signed event. No live model calls, real staging site, payment, renewal, or actual Java Selenium browser session was verified. The GitHub Verify workflow subsequently passed Maven packaging and the simulated Java smoke test. The complete Docker stack was not started because the PostgreSQL image exceeded available storage during extraction. A separate PostgreSQL runtime and a real Redis container were used instead.

Before deployment, verify with approved staging data, Stripe test mode and a real WebDriver, build the full Compose stack on a larger host, and address the operational safeguards in README.md. The browser tests create synthetic local QA accounts. The source archive excludes databases, tokens and local configuration.
