# Architecture

## Execution and repair

```mermaid
sequenceDiagram
  actor QA
  participant UI as Dashboard
  participant API as FastAPI
  participant DB as Database
  participant Run as Chromium runner
  participant AI as Model
  QA->>UI: URL and stage instructions
  UI->>API: Generate suite with session
  API->>DB: Reserve monthly usage for customer
  API->>Run: Open permitted staging page
  loop Each stage
    Run->>Run: Capture actionable DOM and fingerprints
    Run->>AI: Request structured actions
    AI-->>Run: Validated action plan
    Run->>Run: Execute and assert
  end
  Run-->>API: Steps, logs, repairs and screenshot
  API->>DB: Save owned run
  API-->>UI: Run ID
  QA->>UI: Approve repair after replay
  UI->>API: Update review state
  API->>DB: Save owned review
```

The offline fixtures supply deterministic plans. Custom planning uses LangChain and OpenAI structured outputs. Each stage observes the page after the previous stage executes. A final assertion is required. Incomplete failed generations are regenerated before replay.

## Matching

The original selector runs first. A missing selector triggers comparison of live candidates with the stored fingerprint. The matcher requires a score of at least 0.75 and a margin over the second candidate. With an API key, model verification must agree. Redis stores results using the customer/project, URL, selector, fingerprint and current candidate set. A cache outage falls back to matching.

Scores are heuristic similarity values, not calibrated probabilities. Approval updates exports and subsequent replays of the reviewed run. Historical logs remain unchanged. The Java SDK uses the same healing endpoint but keeps lookup logs and Excel output locally.

## Data and ownership

`customers` stores password hashes, Stripe customer references and monthly usage. `sessions` stores hashed session tokens and expiry times. `customer_runs` stores owned execution data as JSON. Authenticated endpoints scope access to the session owner. Model credentials and staging hosts are operator configuration shared by accounts. There is no shared team workspace.

The signed-in dashboard calls `POST /api/billing/refresh` after a successful Stripe Checkout return or a manual plan refresh. FastAPI resolves the customer from the session and asks Stripe for the subscription status. Webhooks use the same price and status checks. Only active or trialing subscriptions on the configured price unlock Pro. A failed lookup leaves the previous status intact.

The browser and API run synchronously in this MVP. A production worker queue, enforced network egress, retention policies and migration tooling are future work. Reports may include test inputs and screenshots, so use synthetic staging data.

## Hosting

The server application uses Next.js as a same-origin API proxy to FastAPI. This keeps the existing cookie flow intact. PostgreSQL and Redis are private services. Chromium runs in the API container for the Compose configuration.

GitHub Pages serves a static export of the dashboard with illustrative data. It performs no API calls and does not authenticate customers or execute tests. Real execution requires the server application on separate hosting.
