# HealTest AI

Generate browser regression tests, recover changed locators and review the evidence in one workspace.

[Interactive demo](https://iasvenu07.github.io/Healtest-ai/) · [Architecture](docs/ARCHITECTURE.md) · [Setup and operations](docs/OPERATIONS.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [Verification](VERIFICATION.md)

## The problem and the solution

Frontend changes often break selectors in otherwise valid UI tests. QA teams spend time repairing locators and assembling reports. HealTest captures element fingerprints, ranks replacement controls and requires review before a repair becomes part of future replays.

| Need | Implemented behavior |
| --- | --- |
| Author regression tests | Convert a staging URL and instructions into typed browser actions and Python page objects |
| Navigate multiple pages | Plan up to 12 stages in the same browser context |
| Recover changed selectors | Compare semantic attributes, reject ambiguous matches and optionally ask the model to verify |
| Review a repair | Approve or reject a locator diff in the dashboard |
| Explain a result | Export Excel step logs with failure screenshots |
| Separate customer data | Authenticate customers and scope runs, reports and reviews to the owner |
| Manage subscriptions | Integrate Stripe Checkout, customer portal and signed webhooks |

## Try the demo

Open the [interactive preview](https://iasvenu07.github.io/Healtest-ai/) without signing in. Select **Checkout flow** to inspect [five steps and their timings](docs/run-details.png), **Cart management** to see a failed assertion, or **User authentication** to review a proposed repair. Use **Download Excel** in any run or visit **Reports** for all eight workbooks.

GitHub Pages serves sample data. Review decisions reset on refresh, and reports preserve the original sample results. Accounts, billing, AI generation and real test execution require the full application below.

![HealTest AI dashboard showing illustrative run trends and the repair queue](docs/dashboard.png)

## Quick start

Requires Python 3.12, Node.js 24 and Chromium. The default browser path is `/usr/bin/chromium`. Set `CHROMIUM` to use another executable.

```sh
git clone https://github.com/iasvenu07/Healtest-ai.git
cd Healtest-ai
python3 -m venv .venv
.venv/bin/pip install -r backend-ai/requirements.txt
npm --prefix frontend-dashboard ci
cp .env.example .env
npm --prefix frontend-dashboard run build
./start.sh
```

Open http://localhost:3000 and create an account. Choose **New test suite**, run the login example and select **Run again**. The fixture changes a button ID. Approve its replacement in **Healing queue**, then replay that run and download its report. The built-in examples need no AI key.

The local API reference is at http://127.0.0.1:8100/docs. SQLite is the local default. For the PostgreSQL and Redis configuration, run `docker compose up --build`. Full container deployment remains a validation item in [VERIFICATION.md](VERIFICATION.md).

## Architecture

```mermaid
flowchart LR
  Browser[Customer browser] --> Web[Next.js dashboard]
  Web --> API[FastAPI]
  API --> Accounts[Customer sessions and usage]
  API --> Runner[Playwright and Chromium]
  Runner --> Stage[Allowed staging hosts]
  Runner --> Model[OpenAI structured planning]
  API --> DB[(PostgreSQL or SQLite)]
  API --> Cache[(Redis locator cache)]
  Java[Java Selenium SDK] --> API
  API --> Reports[Excel and Python exports]
  API --> Stripe[Stripe Checkout and portal]
  Stripe --> Hooks[Verified webhook]
  Hooks --> DB
```

See [the detailed architecture](docs/ARCHITECTURE.md) for execution, review, data boundaries and deployment choices.

## Repository map

| Path | Responsibility |
| --- | --- |
| `backend-ai/engine.py` | DOM capture, planning, matching and browser execution |
| `backend-ai/main.py` | Test APIs, review actions and report exports |
| `backend-ai/accounts.py` | Account sessions, ownership, usage and Stripe |
| `frontend-dashboard/` | Next.js application and static preview mode |
| `runner-sdk-java/` | Selenium recovery SDK and workbook smoke test |
| `tests/` | Browser integration tests |
| `.github/workflows/` | Verification and GitHub Pages publication |
| `docs/` | Architecture, operations, deployment and troubleshooting |

## Configuration and verification

Custom scenarios need `OPENAI_API_KEY` and an explicit `STAGING_HOSTS` allowlist. Subscription billing additionally needs the Stripe variables in `.env.example`. Keep those values on the application server. GitHub Pages needs no secrets.

[Operations](docs/OPERATIONS.md) covers configuration, SDK use, account isolation and billing. [Troubleshooting](docs/TROUBLESHOOTING.md) maps symptoms to checks and fixes. [Deployment](docs/DEPLOYMENT.md) explains Pages and the full server application.

```sh
cd backend-ai
../.venv/bin/python -m unittest -v
```

Use a disposable test database. Set `TEST_DATABASE_URL` to run against PostgreSQL and `REDIS_URL` for the real cache test. Run `.venv/bin/python tests/browser.py` from the root against the running local application. The browser test creates synthetic records.

The backend suite covers customer isolation, billing synchronization, interrupted navigation and replay. The browser checks exercise the server application and the Pages preview separately. Automated tests simulate OpenAI and Stripe responses. See [verification evidence and limits](VERIFICATION.md) for the precise scope.

## Current boundaries

This is an MVP. Live model behavior, real staging workflows, Stripe test-mode purchases and a full container deployment still need environment-specific validation. Dynamic URLs, pop-ups, frames, CAPTCHA and MFA may need custom automation. Team sharing, password recovery, scheduled CI execution and automatic GitHub repair PRs are not implemented.

See [CONTRIBUTING.md](CONTRIBUTING.md) for changes and [SECURITY.md](SECURITY.md) for handling sensitive reports. No open-source license has been selected for this repository.
